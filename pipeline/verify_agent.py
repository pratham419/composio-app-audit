#!/usr/bin/env python3
"""
verify_agent.py — the standalone verification loop.

Takes a sample of pass-1 records (data/raw/*.json), re-derives an answer for
each *independently* (fresh prompt, no view of the pass-1 answer) using the
same web_search-backed Claude call as research_agent.py, then diffs the two
on the fields that matter (self_serve, buildability_verdict, mcp_status,
auth_methods) and flags disagreements for human review.

This is what turns "an agent said so" into "we checked." Run it after
research_agent.py / the Claude Code research pass, before publishing.

Usage:
  python3 pipeline/verify_agent.py --sample 20 --raw-dir data/raw/ --out data/verification_log.json
"""
import argparse
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from research_agent import research_one  # noqa: E402

DIFF_FIELDS = ["self_serve", "buildability_verdict", "mcp_status"]


def load_all_raw(raw_dir):
    apps = []
    for f in sorted(Path(raw_dir).glob("*.json")):
        apps.extend(json.loads(f.read_text()))
    return apps


def diff_record(pass1, pass2):
    diffs = {}
    for field in DIFF_FIELDS:
        if pass1.get(field) != pass2.get(field):
            diffs[field] = {"pass1": pass1.get(field), "pass2": pass2.get(field)}
    p1_auth = set(m.split(" (")[0] for m in pass1.get("auth_methods", []))
    p2_auth = set(m.split(" (")[0] for m in pass2.get("auth_methods", []))
    if p1_auth != p2_auth:
        diffs["auth_methods"] = {"pass1": sorted(p1_auth), "pass2": sorted(p2_auth)}
    return diffs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", type=int, default=20)
    ap.add_argument("--raw-dir", default="data/raw/")
    ap.add_argument("--out", default="data/verification_log.json")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    import os
    if not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("ANTHROPIC_API_KEY is required.")
    import anthropic
    client = anthropic.Anthropic()

    all_apps = load_all_raw(args.raw_dir)
    random.seed(args.seed)
    sample = random.sample(all_apps, min(args.sample, len(all_apps)))

    log = []
    for pass1 in sample:
        print(f"verifying {pass1['name']}...", file=sys.stderr)
        try:
            pass2 = research_one(client, pass1["name"], pass1["name"], pass1["category"])
        except Exception as e:
            pass2 = {"error": str(e)}
        diffs = diff_record(pass1, pass2) if "error" not in pass2 else {"error": pass2["error"]}
        log.append({
            "name": pass1["name"],
            "category": pass1["category"],
            "pass1": pass1,
            "pass2_independent": pass2,
            "diffs": diffs,
            "agreement": len(diffs) == 0,
        })

    Path(args.out).write_text(json.dumps(log, indent=2))
    agree = sum(1 for r in log if r["agreement"])
    print(f"\n{agree}/{len(log)} agreed on first re-check ({100*agree/len(log):.0f}%)", file=sys.stderr)
    print(f"wrote {args.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
