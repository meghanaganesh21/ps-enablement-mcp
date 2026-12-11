"""Smoke test: starts server.py the same way Claude Desktop does and calls the tools."""
import asyncio, sys, json
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

CALLS = [
    ("release_enablement_kit", {}),
    ("release_enablement_kit", {"period": "last quarter"}),
    ("release_enablement_kit", {"period": "Q2 2026"}),
    ("release_enablement_kit", {"feature": "approval workflows"}),
    ("release_enablement_kit", {"feature": "billing portal"}),
    ("find_stale_docs", {"max_age_days": 180}),
    ("list_quiz_topics", {}),
    ("quiz_me", {"topic": "kickoff checklist"}),
]

async def main():
    params = StdioServerParameters(command=sys.executable, args=["server.py"])
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            print("TOOLS:", [t.name for t in (await s.list_tools()).tools])
            for name, args in CALLS:
                res = await s.call_tool(name, args)
                d = json.loads(res.content[0].text) if res.content[0].text.startswith(("{", "[")) else res.content[0].text
                print("\n==", name, args)
                if isinstance(d, dict) and "kits" in d:
                    print("scope:", d["scope"], "| count:", d["count"])
                    print("features:", [k["feature"] for k in d["kits"]])
                else:
                    print(json.dumps(d)[:400])
asyncio.run(main())
