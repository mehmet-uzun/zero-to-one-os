#!/usr/bin/env python3
"""Append one standardized entry to wiki/log.md.

Header format `## [YYYY-MM-DD] <op> | <title>` keeps the log greppable:
    grep "^## \\[" wiki/log.md | tail -20
    grep "^## \\[.*\\] ingest |" wiki/log.md | wc -l

Usage:
    python3 append_log.py --vault . --op ingest --title "Pricing power essay" \
        --detail "1 source, 2 concepts (1 new), 9 links"
    python3 append_log.py --vault . --list --last 10 [--op lint]

Ops: init ingest query lint create update rename merge split archive delete note
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vaultlib  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description="Append to or list wiki/log.md")
    ap.add_argument("--vault", required=True)
    ap.add_argument("--op", choices=vaultlib.LOG_OPS)
    ap.add_argument("--title")
    ap.add_argument("--detail")
    ap.add_argument("--date", help="override today's date (YYYY-MM-DD)")
    ap.add_argument("--list", action="store_true", help="print entries instead of appending")
    ap.add_argument("--last", type=int, default=10)
    ap.add_argument("--since", help="with --list: only entries on or after YYYY-MM-DD")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    vault = vaultlib.require_vault(args.vault)
    if args.list:
        rows = vaultlib.log_entries(vault)
        if args.op:
            rows = [r for r in rows if r[1] == args.op]
        if args.since:
            rows = [r for r in rows if r[0] >= args.since]
        rows = rows[-args.last:]
        if args.json:
            print(json.dumps([{"date": d, "op": o, "title": t} for d, o, t in rows], indent=2))
        else:
            for d, o, t in rows:
                print(f"## [{d}] {o} | {t}")
        return 0
    if not args.op or not args.title:
        ap.error("--op and --title are required unless --list is given")
    header = vaultlib.append_log(vault, args.op, args.title, args.detail, args.date)
    if args.json:
        print(json.dumps({"status": "ok", "header": header}))
    else:
        print(f"[ok] {header}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
