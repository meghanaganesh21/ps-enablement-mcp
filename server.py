"""PS Enablement MCP server: lets an AI assistant search a PS library,
read release notes, and flag stale content. Sample data only."""
from datetime import date
from pathlib import Path
import re
from mcp.server.fastmcp import FastMCP

LIB = Path(__file__).parent / "library"
mcp = FastMCP("ps-enablement")

def _docs():
    return {p.stem: p.read_text() for p in sorted(LIB.glob("*.md"))}

@mcp.tool()
def list_docs() -> list[str]:
    """List every document in the PS library."""
    return list(_docs())

@mcp.tool()
def search_library(query: str) -> list[dict]:
    """Keyword search across the PS library. Returns doc name and matching lines."""
    words = query.lower().split()
    hits = []
    for name, text in _docs().items():
        lines = [l for l in text.splitlines() if any(w in l.lower() for w in words)]
        if lines:
            hits.append({"doc": name, "matches": lines[:5]})
    return hits

@mcp.tool()
def get_doc(name: str) -> str:
    """Return the full text of one document by name (see list_docs)."""
    docs = _docs()
    if name not in docs:
        return f"No document named '{name}'. Available: {list(docs)}"
    return docs[name]

@mcp.tool()
def find_stale_docs(max_age_days: int = 180) -> list[dict]:
    """Flag docs whose 'Last reviewed' date is older than max_age_days."""
    stale = []
    for name, text in _docs().items():
        m = re.search(r"Last reviewed:\s*(\d{4}-\d{2}-\d{2})", text)
        if not m:
            continue
        age = (date.today() - date.fromisoformat(m.group(1))).days
        if age > max_age_days:
            stale.append({"doc": name, "age_days": age})
    return stale


def _sections(text):
    """Split a markdown doc into {heading: body} using '## ' headings."""
    out, current = {}, None
    for line in text.splitlines():
        if line.startswith("## "):
            current = line[3:].strip().lower()
            out[current] = []
        elif current is not None:
            out[current].append(line)
    return {k: "\n".join(v).strip() for k, v in out.items()}

STOPWORDS = {"the", "a", "an", "for", "of", "to", "and", "in", "on", "feature", "features", "release", "kit", "enablement"}
KIT_FIELDS = [("what_changed", "what changed"), ("what_to_demo", "what to demo"),
              ("what_to_watch_out_for", "what to watch out for"),
              ("what_to_update_in_delivery", "what to update in delivery")]

def _stem_words(text):
    """Word set for matching feature names: drops filler words and a trailing 's'."""
    return {w[:-1] if len(w) > 3 and w.endswith("s") else w
            for w in _norm_words(text) - STOPWORDS}

def _parse_release(name, text):
    """Parse one release note file into feature dicts. Returns (features, problem_or_None).
    Expected format: a 'Released: YYYY-MM-DD' line, then '## Feature: <name>' blocks,
    each with '### What changed', '### What to demo', and so on."""
    m = re.search(r"^Released:\s*(\d{4}-\d{2}-\d{2})", text, re.M)
    if not m:
        return [], f"{name}: missing a 'Released: YYYY-MM-DD' line"
    try:
        released = date.fromisoformat(m.group(1))
    except ValueError:
        return [], f"{name}: 'Released' date {m.group(1)} is not a real date"
    features, current, sub = [], None, None
    for line in text.splitlines():
        f = re.match(r"^##\s+Feature:\s*(.+)$", line)
        if f:
            current = {"release": name, "released": released, "feature": f.group(1).strip(),
                       "order": len(features), "sections": {}}
            features.append(current)
            sub = None
            continue
        s = re.match(r"^###\s+(.+)$", line)
        if s and current is not None:
            sub = s.group(1).strip().lower()
            current["sections"][sub] = []
            continue
        if current is not None and sub is not None:
            current["sections"][sub].append(line)
    for f in features:
        f["sections"] = {k: "\n".join(v).strip() for k, v in f["sections"].items()}
    if not features:
        return [], f"{name}: no '## Feature: ...' blocks found"
    return features, None

def _load_features():
    """All features from every release_notes*.md file, newest first, plus any problems."""
    feats, problems = [], []
    for name, text in _docs().items():
        if not name.startswith("release_notes"):
            continue
        found, problem = _parse_release(name, text)
        feats.extend(found)
        if problem:
            problems.append(problem)
    feats.sort(key=lambda f: (f["released"], f["order"]), reverse=True)
    return feats, problems

def _resolve_quarter(period, today=None):
    """Turn 'last quarter', 'this quarter' or 'Q2 2026' into (year, quarter). None if unknown."""
    today = today or date.today()
    p = period.lower().strip()
    year, q = today.year, (today.month - 1) // 3 + 1
    if p in ("last quarter", "previous quarter", "last qtr"):
        q -= 1
        if q == 0:
            year, q = year - 1, 4
        return year, q
    if p in ("this quarter", "current quarter"):
        return year, q
    m = re.search(r"q([1-4])\D{0,3}(\d{4})", p)
    if m:
        return int(m.group(2)), int(m.group(1))
    m = re.search(r"(\d{4})\D{0,3}q([1-4])", p)
    if m:
        return int(m.group(1)), int(m.group(2))
    return None

def _in_quarter(d, year, q):
    return d.year == year and (d.month - 1) // 3 + 1 == q

def _pack(f):
    out = {"feature": f["feature"], "release": f["release"], "released": str(f["released"])}
    for key, heading in KIT_FIELDS:
        out[key] = f["sections"].get(heading, "not documented")
    return out

@mcp.tool()
def release_enablement_kit(feature: str = "", period: str = "") -> dict:
    """Build enablement kits from the release notes in the library. Each kit has: what changed,
    what to demo, what to watch out for, what to update in delivery.
    Use ONE of these inputs:
    - feature: the name of one feature, for example 'risk flags'.
    - period: 'last quarter', 'this quarter', 'Q2 2026' (calendar quarters), or 'all'.
    With no input it returns the two most recent features. Only uses release note docs.
    If nothing matches it says so. Never fill gaps from general knowledge."""
    feats, problems = _load_features()
    extra = {"release_note_problems": problems} if problems else {}
    known = [f"{f['feature']} ({f['released']})" for f in feats]
    if not feats:
        return {"error": "No usable release notes found.", **extra}
    if feature.strip():
        want = _stem_words(feature)
        # A feature matches only if every word of the request is in its name, or every word
        # of its name is in the request. Sharing a single word like 'portal' is not enough.
        chosen = [f for f in feats if want and (want <= _stem_words(f["feature"]) or _stem_words(f["feature"]) <= want)]
        if not chosen:
            return {"error": f"No release note mentions '{feature}'. Do not guess. Ask Product for the notes.",
                    "known_features": known, **extra}
        scope = f"feature matching '{feature}'"
    elif period.strip().lower() == "all":
        chosen, scope = feats, "all features"
    elif period.strip():
        quarter = _resolve_quarter(period)
        if quarter is None:
            return {"error": f"Could not read period '{period}'. Use 'last quarter', 'this quarter', 'Q2 2026' or 'all'.", **extra}
        year, q = quarter
        chosen = [f for f in feats if _in_quarter(f["released"], year, q)]
        scope = f"features released in Q{q} {year} (calendar quarter, today is {date.today()})"
        if not chosen:
            return {"error": f"No features released in Q{q} {year}.", "known_features": known, **extra}
    else:
        chosen, scope = feats[:2], "the two most recent features"
    return {"scope": scope, "count": len(chosen), "kits": [_pack(f) for f in chosen],
            "instruction": "Present only what is in these fields. If a field says 'not documented', say so.", **extra}

QUIZ_DIR = LIB / "quizzes"
HEADING = re.compile(r"^\s*(?:#{1,6}\s*)?(scenario|question|rubric)\s*:?\s*$", re.I)

def _norm_words(text):
    """Lowercase, drop hyphens and punctuation so 'kick-off' and 'kickoff' match."""
    text = text.lower().replace("-", "").replace("_", " ")
    return set(re.findall(r"[a-z0-9]+", text))

def _parse_quiz(text):
    """Tolerant parser: headings may or may not have '#', rubric lines may or may not have '- '."""
    parts, current = {}, None
    for line in text.splitlines():
        m = HEADING.match(line)
        if m:
            current = m.group(1).lower()
            parts[current] = []
        elif current is not None:
            parts[current].append(line)
    scenario = "\n".join(parts.get("scenario", [])).strip()
    question = "\n".join(parts.get("question", [])).strip()
    rubric = []
    for l in parts.get("rubric", []):
        l = re.sub(r"^\s*(?:[-*\u2022]|\d+[.)])\s*", "", l).strip()
        if l and not l.startswith("<"):
            rubric.append(l)
    return scenario, question, rubric

def _load_quizzes():
    """Read every quiz file in library/quizzes (skipping names starting with _).
    Returns (quizzes, problems). A broken file is reported, never silently skipped."""
    quizzes, problems = {}, []
    for p in sorted(QUIZ_DIR.glob("*.md")):
        if p.name.startswith("_"):
            continue
        text = p.read_text()
        scenario, question, rubric = _parse_quiz(text)
        topic = re.search(r"^Topic:\s*(.+)$", text, re.M)
        source = re.search(r"^Source doc:\s*(.+)$", text, re.M)
        pass_mark = re.search(r"^Pass mark:\s*(\d+)", text, re.M)
        missing = [n for n, v in [("Topic", topic), ("Scenario", scenario),
                                  ("Question", question), ("Rubric", rubric),
                                  ("Pass mark", pass_mark)] if not v]
        if missing:
            problems.append(f"{p.name}: missing {', '.join(missing)}")
            continue
        no_pts = [r for r in rubric if not re.search(r"\(\d+\s*pts?\)", r)]
        if no_pts:
            problems.append(f"{p.name}: rubric line has no points like (2 pts): {no_pts[0][:50]}")
            continue
        total = sum(int(n) for r in rubric for n in re.findall(r"\((\d+)\s*pts?\)", r))
        if int(pass_mark.group(1)) > total:
            problems.append(f"{p.name}: pass mark {pass_mark.group(1)} is higher than total points {total}")
            continue
        quizzes[topic.group(1).strip().lower()] = {
            "file": p.name,
            "source_doc": source.group(1).strip() if source else "unspecified",
            "scenario": scenario, "question": question,
            "rubric": rubric, "pass_mark": int(pass_mark.group(1)), "total_points": total,
        }
    return quizzes, problems

def _best_quiz(quizzes, topic):
    """Pick the quiz whose topic or source doc shares the most words with the request."""
    want = _norm_words(topic)
    best, best_score = None, None
    for key, q in quizzes.items():
        topic_words = _norm_words(key)
        overlap = len(want & (topic_words | _norm_words(q["source_doc"])))
        if overlap == 0:
            continue
        score = (want == topic_words, overlap, -len(topic_words))
        if best_score is None or score > best_score:
            best, best_score = key, score
    return best

@mcp.tool()
def quiz_me(topic: str, reveal_rubric: bool = False) -> dict:
    """Give a practice scenario and question for a topic, read from library/quizzes.
    Pass the learner's topic in their own full wording, for example 'escalation after kick-off',
    never a shortened version. Tell the learner which topic was picked.
    Call with reveal_rubric=False first and show ONLY the scenario and question.
    After the learner answers, call again with reveal_rubric=True and grade the answer
    against the rubric. If the topic is unknown, the result lists available topics."""
    quizzes, problems = _load_quizzes()
    key = _best_quiz(quizzes, topic)
    if key is None:
        out = {"error": f"No quiz for '{topic}'.", "available_topics": list(quizzes)}
        if problems:
            out["quiz_file_problems"] = problems
        return out
    q = quizzes[key]
    if not reveal_rubric:
        want = _norm_words(topic)
        related = [k for k, other in quizzes.items()
                   if k != key and want & (_norm_words(k) | _norm_words(other["source_doc"]))]
        return {"topic": key, "other_related_topics": related,
                "scenario": q["scenario"], "question": q["question"],
                "instruction": "Say which topic was picked. If other_related_topics is not empty, mention them in one line. Then show the learner only the scenario and question and wait for their answer."}
    return {"topic": key, "source_doc": q["source_doc"], "rubric": q["rubric"],
            "total_points": q["total_points"], "pass_mark": q["pass_mark"],
            "instruction": "Score the learner's answer point by point, quote what earned or lost points, then give one improvement."}

@mcp.tool()
def list_quiz_topics() -> dict:
    """List available quiz topics and report any quiz files that are broken."""
    quizzes, problems = _load_quizzes()
    return {"topics": list(quizzes), "problems": problems}

if __name__ == "__main__":
    mcp.run()
