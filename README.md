# PS Enablement MCP

A small MCP server that lets an AI assistant (Claude Desktop) answer Professional Services questions from a governed library: templates, playbooks, release notes and practice quizzes. All content in `library/` is fictional sample data. Replace it with your own.

It runs entirely on your own laptop. It makes no network calls and sends nothing anywhere except to Claude Desktop on the same machine.

## What it can do

| Tool | What it does |
|---|---|
| `list_docs` | Lists every document in the library |
| `search_library` | Keyword search across the documents |
| `get_doc` | Returns one document in full |
| `find_stale_docs` | Flags documents whose "Last reviewed" date is older than a limit (default 180 days) |
| `release_enablement_kit` | Builds a kit (what changed, what to demo, what to watch out for, what to update in delivery) for one feature, the two latest features, or every feature released in a quarter |
| `quiz_me` | Gives a practice scenario, then grades the answer against a rubric |
| `list_quiz_topics` | Lists quiz topics and reports any broken quiz files |

If the answer is not in the library, the tools say so instead of guessing.

## What you need

- A Windows 10 or 11 laptop
- Claude Desktop, installed and signed in
- Python 3.10 or newer from python.org. During install, tick "Add python.exe to PATH"

## Install and run on Windows

### 1. Put the project in a simple folder

Unzip so that `server.py` sits directly inside `C:\ps-enablement-mcp`. Avoid Desktop, Downloads and OneDrive folders, and avoid spaces in the path. A common mistake is a doubled folder, `C:\ps-enablement-mcp\ps-enablement-mcp`.

### 2. Create the environment and run the test (PowerShell)

Open PowerShell from the Start menu and run these one at a time:

```
cd C:\ps-enablement-mcp
python -m venv v
v\Scripts\python.exe -m pip install "mcp<2"
v\Scripts\python.exe test_client.py
```

Why `mcp<2`: the newest major version renamed the part of the library this server uses, and the code would fail to import.

Why no "activate" step: calling the environment's Python directly avoids the PowerShell execution policy error that blocks activation scripts.

Expected result: a `TOOLS:` line listing seven tools, then results for the release kits, the stale document check and the quiz. If you see that, the server works on its own. Do not continue until you do.

### 3. Connect it to Claude Desktop

1. In Claude Desktop open Settings, then Developer, then Edit Config. This opens or reveals `claude_desktop_config.json`. Open it in Notepad.
2. Make a backup copy of the file first.
3. Add an `mcpServers` block as its own top-level entry, next to the entries already in the file. Use forward slashes in the paths:

```
{
  "mcpServers": {
    "ps-enablement": {
      "command": "C:/ps-enablement-mcp/v/Scripts/python.exe",
      "args": ["C:/ps-enablement-mcp/server.py"]
    }
  }
}
```

If the file already has other settings, do not paste a second set of outer braces. Add a comma after the last existing entry and put `"mcpServers": { ... }` before the final closing brace.

4. Save the file.

### 4. Restart Claude Desktop fully

Closing the window is not enough. Right-click the Claude icon in the system tray (bottom right), choose Quit, then open Claude Desktop again.

### 5. Check it is running

Go to Settings, then Developer. `ps-enablement` should show as running. Then start a new chat and try:

- "What tools do you have from ps-enablement?"
- "Build an enablement kit for our two latest features."
- "Which of our PS documents are out of date?"

## Changing content (no code needed)

The server reads the library folder on every request, so content changes do not need a restart. Only edits to `server.py` need a full restart of Claude Desktop.

- **Documents:** add a `.md` file to `library/`. Keep a header line such as `Owner: ... | Version: 1.1 | Last reviewed: 2026-12-10` so stale detection works.
- **Release notes:** add a file named `release_notes_<something>.md`. It needs a `Released: YYYY-MM-DD` line, then one `## Feature: <name>` block per feature, each with `### What changed`, `### What to demo`, `### What to watch out for` and `### What to update in delivery`. Quarters are calendar quarters, and "last quarter" is worked out from the laptop's date.
- **Quizzes:** copy `library/quizzes/_template.md`, rename it, fill it in and save. Every rubric line needs points like `(2 pts)`. Run `list_quiz_topics` to see whether the file loaded or what is wrong with it.
- **One version of each document:** edit the existing file, raise the version number, update the review date and add a line to its change log. Do not keep two copies.

## Folder layout

```
ps-enablement-mcp/
  server.py             the MCP server (all tools)
  test_client.py        smoke test that does not need Claude Desktop
  README.md
  library/
    kickoff_checklist.md, status_report_template.md, qbr_outline.md,
    escalation_playbook.md, integration_setup_guide.md
    release_notes_2026_06.md, release_notes_2026_09.md, release_notes_2026_12.md
    quizzes/  escalation.md, kick-off.md, risk_flags.md, status_reporting.md, _template.md
```

## Troubleshooting

| What you see | Likely cause and fix |
|---|---|
| "ps-enablement couldn't start. Its command wasn't found" and `spawn ... ENOENT` in the log | The path in the config does not exist. In PowerShell run `(Resolve-Path .\v\Scripts\python.exe).Path` and `(Resolve-Path .\server.py).Path`, then paste both into the config with forward slashes |
| Claude Desktop reports a config error on launch | A missing comma or an extra closing brace in the JSON. Compare with your backup |
| Tool does not appear after editing the config | Claude Desktop was closed but not quit. Quit it from the system tray and reopen |
| `ModuleNotFoundError: mcp.server.fastmcp` | The wrong version of `mcp` is installed. Run `v\Scripts\python.exe -m pip install "mcp<2"` |
| `python` is not recognized | Python is not on PATH. Reinstall it with "Add python.exe to PATH" ticked, then open a new PowerShell window |
| A new quiz does not show up | Run `list_quiz_topics`. Broken files are listed under `problems`, for example a rubric line missing its points |
| `release_enablement_kit` returns nothing for a feature | The release note needs a `Released:` date and `## Feature:` headings. The error lists the known features |

The server log is at `%APPDATA%\Claude\logs\mcp-server-ps-enablement.log`.

## Before you share this project

Share `server.py`, `test_client.py`, `README.md` and the `library` folder. Do not share `claude_desktop_config.json`, the `v` folder, or any `__pycache__` folders. The config file contains account identifiers.
