#!/usr/bin/env python3
"""
build_case_study_data.py — merges data/raw/*.json + verification corrections
into data/verified.json, and emits the compact JS literal blocks that get
spliced into case_study/case_study.html in place of the /*__APPS__*/ etc.
placeholders.

Usage: python3 pipeline/build_case_study_data.py
"""
import glob
import json
import re
from pathlib import Path

RAW_DIR = Path("data/raw")
CORRECTIONS_PATH = Path("data/corrections.json")  # {name: {field: new_value}}
VERIFICATION_LOG_PATH = Path("data/verification_log_display.json")
MISSES_PATH = Path("data/misses.json")


def load_apps():
    apps = []
    for f in sorted(glob.glob(str(RAW_DIR / "*.json"))):
        apps.extend(json.loads(Path(f).read_text()))
    return apps


def apply_corrections(apps, corrections):
    changed = set()
    by_name = {a["name"]: a for a in apps}
    for name, fields in corrections.items():
        if name not in by_name:
            print(f"WARNING: correction for unknown app {name!r}")
            continue
        by_name[name].update(fields)
        changed.add(name)
    return changed


def normalize_blocker(bl):
    """Some pass-1 records wrote the literal string 'none' instead of null —
    normalize those (and empty strings) to None so they don't get counted as
    a real blocker downstream."""
    if not bl:
        return None
    if bl.strip().lower() in ("none", "none.", "n/a", "na"):
        return None
    return bl


def to_compact(a, changed_names):
    return {
        "n": a["name"],
        "c": a["category"],
        "auth": a.get("auth_methods", []),
        "ss": a.get("self_serve", "unclear"),
        "ssn": a.get("self_serve_notes", ""),
        "api": a.get("api_surface", ""),
        "mcp": a.get("mcp_status", "none_found"),
        "v": a.get("buildability_verdict", "unclear"),
        "bl": normalize_blocker(a.get("blocker")),
        "ev": a.get("evidence_urls", []),
        "cf": a.get("confidence", "medium"),
        "chg": a["name"] in changed_names,
    }


def main():
    apps = load_apps()
    corrections = json.loads(CORRECTIONS_PATH.read_text()) if CORRECTIONS_PATH.exists() else {}
    changed = apply_corrections(apps, corrections)

    Path("data/verified.json").write_text(json.dumps(apps, indent=2))

    compact = [to_compact(a, changed) for a in apps]
    verification_log = json.loads(VERIFICATION_LOG_PATH.read_text()) if VERIFICATION_LOG_PATH.exists() else []
    misses = json.loads(MISSES_PATH.read_text()) if MISSES_PATH.exists() else []

    html_path = Path("case_study/case_study.html")
    html = html_path.read_text()
    # idempotent: regex-replace the whole `const NAME = ...;` line each run,
    # regardless of what's currently injected there (not just the first-run placeholder)
    html = re.sub(r"^const APPS = .*;$", lambda m: "const APPS = /*__APPS__*/" + json.dumps(compact) + ";", html, flags=re.MULTILINE)
    html = re.sub(r"^const VERIFICATION_LOG = .*;$", lambda m: "const VERIFICATION_LOG = /*__VERIFICATION_LOG__*/" + json.dumps(verification_log) + ";", html, flags=re.MULTILINE)
    html = re.sub(r"^const MISSES = .*;$", lambda m: "const MISSES = /*__MISSES__*/" + json.dumps(misses) + ";", html, flags=re.MULTILINE)
    html_path.write_text(html)
    print(f"merged {len(apps)} apps, {len(changed)} corrected, {len(verification_log)} verification rows, {len(misses)} misses")
    print("wrote data/verified.json and spliced case_study/case_study.html")


if __name__ == "__main__":
    main()
