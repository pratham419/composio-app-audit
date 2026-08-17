#!/usr/bin/env python3
"""
patterns.py — computes the cluster/pattern stats behind the case study.

Usage: python3 analysis/patterns.py data/verified.json
Prints a JSON blob of aggregate stats the case study's charts/tables are
built from — auth-method distribution, self-serve rate by category,
buildability verdict distribution, blocker frequency, MCP coverage.
"""
import json
import sys
from collections import Counter, defaultdict


def load(path):
    with open(path) as f:
        data = json.load(f)
    # accept either a flat list or {"apps": [...]}
    return data["apps"] if isinstance(data, dict) and "apps" in data else data


def main():
    apps = load(sys.argv[1] if len(sys.argv) > 1 else "data/verified.json")
    n = len(apps)

    auth_counter = Counter()
    for a in apps:
        for m in a.get("auth_methods", []):
            # normalize "OAuth2 (primary — ...)" -> "OAuth2"
            key = m.split(" (")[0].split(",")[0].strip()
            auth_counter[key] += 1

    self_serve_counter = Counter(a.get("self_serve", "unclear") for a in apps)
    verdict_counter = Counter(a.get("buildability_verdict", "unclear") for a in apps)
    mcp_counter = Counter(a.get("mcp_status", "none_found") for a in apps)

    by_category = defaultdict(lambda: Counter())
    for a in apps:
        by_category[a.get("category", "?")][a.get("self_serve", "unclear")] += 1

    verdict_by_category = defaultdict(lambda: Counter())
    for a in apps:
        verdict_by_category[a.get("category", "?")][a.get("buildability_verdict", "unclear")] += 1

    blockers = [a.get("blocker") for a in apps if a.get("blocker")]
    blocker_keywords = Counter()
    for b in blockers:
        bl = b.lower()
        if any(k in bl for k in ("review", "approval", "verification", "verified", "vetting")):
            blocker_keywords["manual review / approval process"] += 1
        elif any(k in bl for k in ("paid", "plan", "tier", "upgrad")):
            blocker_keywords["paid-tier gate"] += 1
        elif any(k in bl for k in ("sales", "demo", "contact", "enterprise-onboard")):
            blocker_keywords["sales-led / contact-gated"] += 1
        elif any(k in bl for k in ("no public api", "no public", "docs found", "no discoverable")):
            blocker_keywords["no public API"] += 1
        elif "cli" in bl:
            blocker_keywords["CLI-only, not a hosted API"] += 1
        elif any(k in bl for k in ("no self-serve", "no free", "no trial", "admin", "contracted")):
            blocker_keywords["no self-serve path at all"] += 1
        else:
            blocker_keywords["other"] += 1

    out = {
        "total_apps": n,
        "auth_method_distribution": dict(auth_counter.most_common()),
        "self_serve_distribution": dict(self_serve_counter.most_common()),
        "buildability_verdict_distribution": dict(verdict_counter.most_common()),
        "mcp_status_distribution": dict(mcp_counter.most_common()),
        "self_serve_by_category": {k: dict(v) for k, v in by_category.items()},
        "verdict_by_category": {k: dict(v) for k, v in verdict_by_category.items()},
        "blocker_pattern_counts": dict(blocker_keywords.most_common()),
    }
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
