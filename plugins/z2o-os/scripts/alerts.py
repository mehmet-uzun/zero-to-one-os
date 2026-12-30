#!/usr/bin/env python3
"""Ops alert writer: one line per alert in queues.alerts_file (profile), in the form the file already uses.

Line: "- [ ] <stamp> | <source> | <LEVEL: text>". The stamp copies the user's form (ISO 8601 UTC, YYYY-MM-DD,
DDMMYY-HHMMSS or YYMMDD-HHMMSS, decided from the stamps and headers already in the file, then locale.date_format);
an empty or missing file gets ISO 8601 UTC. The logic lives in profile.py (append_alert, ALERT_LINE) so plugins
without z2o-os write the same line through their vendored _am_profile.py.

Usage: alerts.py append --source NAME --text TEXT [--level LEVEL] [--file PATH] [--dry-run]
Exit codes: 0 written (or printed with --dry-run), 1 write error, 2 usage.
"""
import argparse, importlib.util, os, sys


def reader():
    spec = importlib.util.spec_from_file_location("am_profile", os.path.join(os.path.dirname(os.path.abspath(__file__)), "profile.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def main(argv=None):
    ap = argparse.ArgumentParser(prog="alerts.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("append")
    a.add_argument("--source", required=True)
    a.add_argument("--text", required=True)
    a.add_argument("--level")
    a.add_argument("--file")
    a.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    try:
        line = reader().append_alert(args.text, args.source, level=args.level, path=args.file, dry_run=args.dry_run)
    except OSError as e:
        print("alerts: write failed: %s" % e, file=sys.stderr)
        return 1
    print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
