#!/usr/bin/env python3
"""Find stale feature flags: old and referenced in few places.

Discovers flag identifiers from code (see _flags.py), dates each by the oldest
commit whose diff added or removed the identifier (`git log -S`), and marks a
flag as debt when it is older than --max-age-days and referenced in at most
--min-uses files. Operational (kill switch) and permission flags are long-lived
by design; list them with --keep so they are not reported.

Usage:
  python3 flag_debt_scanner.py --repo . --max-age-days 90
  python3 flag_debt_scanner.py --repo . --keep disable-recommendations --format json
Exit: 1 if any debt found, else 0.
"""
import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _flags import discover  # noqa: E402


def first_commit_date(repo, flag):
    try:
        out = subprocess.run(
            ["git", "-C", repo, "log", "--format=%cI", "-S", flag, "--", "."],
            capture_output=True, text=True, timeout=30, check=False,
        )
    except (subprocess.SubprocessError, OSError):
        return None
    lines = [ln for ln in out.stdout.splitlines() if ln.strip()]
    if not lines:
        return None
    try:
        return datetime.fromisoformat(lines[-1].strip())
    except ValueError:
        return None


def assess(repo, flags, max_age, min_uses, keep):
    now = datetime.now(timezone.utc)
    rows = []
    for name in sorted(flags):
        if name in keep:
            continue
        when = first_commit_date(repo, name)
        age = (now - when).days if when else None
        rows.append({
            "flag": name,
            "uses": len(flags[name]),
            "age_days": age,
            "first_seen": when.date().isoformat() if when else None,
            "files": flags[name][:5],
            "is_debt": age is not None and age > max_age and len(flags[name]) <= min_uses,
        })
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", default=".")
    ap.add_argument("--max-age-days", type=int, default=90)
    ap.add_argument("--min-uses", type=int, default=2, help="flags referenced in <= this many files qualify (default 2)")
    ap.add_argument("--keep", action="append", default=[], help="long-lived flag to ignore (repeatable)")
    ap.add_argument("--func", action="append", default=[], help="extra flag-evaluation function name")
    ap.add_argument("--format", choices=["text", "json"], default="text")
    args = ap.parse_args()
    repo = os.path.abspath(args.repo)
    if not os.path.isdir(os.path.join(repo, ".git")):
        print(f"WARN: {repo} is not a git repository; ages unknown, nothing will be marked as debt", file=sys.stderr)
    rows = assess(repo, discover(repo, args.func), args.max_age_days, args.min_uses, set(args.keep))
    debt = [r for r in rows if r["is_debt"]]
    if args.format == "json":
        print(json.dumps(rows, indent=2))
    else:
        print(f"Flag debt: {len(rows)} flag(s), {len(debt)} stale (> {args.max_age_days}d, <= {args.min_uses} file(s))")
        for r in debt:
            print(f"  {r['flag']:40} {r['age_days']:>5}d  {r['uses']} file(s)  {', '.join(r['files'][:2])}")
        if debt:
            print("Action: confirm the flag is at 100% (or killed), delete the dead branch, remove the flag config and archive its registry entry.")
    return 1 if debt else 0


if __name__ == "__main__":
    sys.exit(main())
