#!/usr/bin/env python3
"""
research_agent.py — the standalone, API-driven version of the research agent.

For each app in data/apps_master.json:
  1. Ask Claude (with the native `web_search` server tool) to research the
     app's real developer docs.
  2. Force a second, tool-only turn where Claude must call `submit_result`
     with a JSON object matching pipeline/schema.py's APP_RECORD_SCHEMA.
  3. Optionally cross-check against Composio's own toolkit catalog
     (v3 API) to see if a toolkit/MCP already exists for that app — this
     is the "spirit of the role" bit: use Composio's own SDK/API as one
     more evidence source, not the only one.

This script needs:
  - ANTHROPIC_API_KEY  (required — this is what actually does the research)
  - COMPOSIO_API_KEY   (optional — enables the toolkit cross-check; the
                         v3 "list toolkits" endpoint returns 401 without one,
                         confirmed while building this: no anonymous listing)

Usage:
  pip install anthropic requests
  export ANTHROPIC_API_KEY=sk-ant-...
  export COMPOSIO_API_KEY=...          # optional
  python3 pipeline/research_agent.py --category "CRM and Sales" --out data/raw/crm.json
  python3 pipeline/research_agent.py --all --out-dir data/raw/    # all 100

NOTE ON THIS SUBMISSION: the actual first-pass data behind the case study
was produced by running the *equivalent* prompt/schema contract defined
here through Claude Code's own subagents (which already have WebSearch/
WebFetch tools wired up, running inside the same session used to build
this repo) rather than by burning a separate Anthropic API key. The
prompt text, JSON schema, and per-category batching are identical either
way — this script is what you'd run to reproduce or extend the dataset
outside of Claude Code. See README.md "How this was actually run".
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from schema import APP_RECORD_SCHEMA, RESEARCH_PROMPT_TEMPLATE  # noqa: E402

SUBMIT_TOOL = {
    "name": "submit_result",
    "description": "Submit the final structured research result for one app.",
    "input_schema": APP_RECORD_SCHEMA,
}

WEB_SEARCH_TOOL = {
    "type": "web_search_20250305",
    "name": "web_search",
    "max_uses": 6,
}

MODEL = "claude-sonnet-5"


def research_one(client, app_name, hint, category):
    prompt = RESEARCH_PROMPT_TEMPLATE.format(
        app_name=app_name, hint=hint, category=category
    )
    messages = [{"role": "user", "content": prompt}]

    # Turn 1: free to use web_search (server-executed; API loops internally).
    resp = client.messages.create(
        model=MODEL,
        max_tokens=2000,
        tools=[WEB_SEARCH_TOOL],
        messages=messages,
    )
    messages.append({"role": "assistant", "content": resp.content})

    # Turn 2: force the structured submit_result call.
    messages.append({
        "role": "user",
        "content": "Now call submit_result with your final findings as JSON matching the schema.",
    })
    resp2 = client.messages.create(
        model=MODEL,
        max_tokens=1500,
        tools=[SUBMIT_TOOL],
        tool_choice={"type": "tool", "name": "submit_result"},
        messages=messages,
    )
    for block in resp2.content:
        if block.type == "tool_use" and block.name == "submit_result":
            return block.input
    raise RuntimeError(f"No submit_result tool call for {app_name}")


def composio_cross_check(app_name):
    """Best-effort: does Composio already list a toolkit for this app?
    Requires COMPOSIO_API_KEY. Returns None if not configured / not found.
    """
    api_key = os.environ.get("COMPOSIO_API_KEY")
    if not api_key:
        return None
    import requests
    try:
        r = requests.get(
            "https://backend.composio.dev/api/v3/toolkits",
            params={"search": app_name},
            headers={"x-api-key": api_key},
            timeout=10,
        )
        if r.status_code == 200:
            items = r.json().get("items", [])
            return items[0]["slug"] if items else None
    except Exception:
        pass
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--category", help="run one category by exact name")
    ap.add_argument("--all", action="store_true", help="run all 10 categories / 100 apps")
    ap.add_argument("--out", help="output JSON file (single category mode)")
    ap.add_argument("--out-dir", help="output directory (--all mode)")
    ap.add_argument(
        "--apps-file",
        default=str(Path(__file__).parent.parent / "data" / "apps_master.json"),
    )
    args = ap.parse_args()

    if not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("ANTHROPIC_API_KEY is required. See --help.")

    import anthropic
    client = anthropic.Anthropic()

    data = json.loads(Path(args.apps_file).read_text())
    categories = data["categories"]
    if args.category:
        categories = [c for c in categories if c["name"] == args.category]
        if not categories:
            sys.exit(f"Category not found: {args.category}")

    for cat in categories:
        results = []
        for app in cat["apps"]:
            print(f"[{cat['name']}] researching {app['name']}...", file=sys.stderr)
            try:
                record = research_one(client, app["name"], app["hint"], cat["name"])
            except Exception as e:
                record = {
                    "name": app["name"], "category": cat["name"],
                    "one_liner": "", "auth_methods": [], "self_serve": "unclear",
                    "self_serve_notes": f"pipeline error: {e}", "api_surface": "",
                    "mcp_status": "none_found", "buildability_verdict": "blocked",
                    "blocker": f"research_agent.py error: {e}",
                    "evidence_urls": [], "confidence": "low",
                }
            toolkit_slug = composio_cross_check(app["name"])
            if toolkit_slug:
                record["composio_toolkit_exists"] = toolkit_slug
            results.append(record)
            time.sleep(0.5)

        if args.all:
            out_dir = Path(args.out_dir or "data/raw")
            out_dir.mkdir(parents=True, exist_ok=True)
            slug = cat["name"].lower().replace(" ", "_").replace(",", "")
            out_path = out_dir / f"{slug}.json"
        else:
            out_path = Path(args.out or f"{cat['name']}.json")
        out_path.write_text(json.dumps(results, indent=2))
        print(f"wrote {out_path}", file=sys.stderr)


if __name__ == "__main__":
    main()
