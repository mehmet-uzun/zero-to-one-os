#!/usr/bin/env python3
"""Read-only scan of a decision archive for stale decisions.

A record is stale when:
  - revisit date is today or earlier and status is not REVIEWED or SUPERSEDED,
  - kill_triggered is true and status is not REVIEWED or SUPERSEDED,
  - status is FROZEN and frozen_until has passed.

Usage:
    python3 stale_decisions.py [--dir ARCHIVE] [--today YYYY-MM-DD] [--json]
    python3 stale_decisions.py --hook      # SessionStart additionalContext JSON; silent if nothing stale

Archive: --dir, else $DECISION_JOURNAL_DIR, else ${XDG_CONFIG_HOME:-~/.config}/decision-journal.
Reads records/*.md front matter only. Writes nothing, no network. In --hook mode any error
exits 0 silently (fail-open). Standard library only.
"""
import argparse
import datetime
import json
import os
import sys

CLOSED = {"REVIEWED", "SUPERSEDED"}


def archive_dir(arg):
    if arg:
        return arg
    env = os.environ.get("DECISION_JOURNAL_DIR")
    if env:
        return env
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(base, "decision-journal")


def front_matter(path):
    """Return the flat key: value pairs of the leading --- block, or None."""
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    meta = {}
    for line in lines[1:]:
        if line.strip() == "---":
            return meta
        if ":" in line and not line.startswith((" ", "\t", "#")):
            k, v = line.split(":", 1)
            v = v.split(" #", 1)[0].strip()
            meta[k.strip()] = v
    return None


def parse_date(s):
    try:
        return datetime.date.fromisoformat(s)
    except (ValueError, TypeError):
        return None


def scan(directory, today):
    stale, warnings = [], []
    rec_dir = os.path.join(directory, "records")
    if not os.path.isdir(rec_dir):
        return stale, ["no records directory at %s" % rec_dir]
    for name in sorted(os.listdir(rec_dir)):
        if not name.endswith(".md"):
            continue
        path = os.path.join(rec_dir, name)
        try:
            meta = front_matter(path)
        except OSError as e:
            warnings.append("%s: %s" % (name, e))
            continue
        if meta is None:
            warnings.append("%s: missing front matter" % name)
            continue
        status = meta.get("status", "ACTIVE").upper()
        if status in CLOSED:
            continue
        reasons = []
        revisit = parse_date(meta.get("revisit", ""))
        if meta.get("revisit") and revisit is None:
            warnings.append("%s: bad revisit date '%s'" % (name, meta.get("revisit")))
        if revisit and revisit <= today:
            reasons.append("revisit date %s passed (%d days)" % (revisit, (today - revisit).days))
        if meta.get("kill_triggered", "").lower() == "true":
            reasons.append("kill criterion triggered")
        frozen = parse_date(meta.get("frozen_until", ""))
        if status == "FROZEN" and frozen and frozen <= today:
            reasons.append("lock expired %s" % frozen)
        if reasons:
            stale.append({"id": meta.get("id", name[:-3]), "file": name, "status": status, "reasons": reasons})
    return stale, warnings


def text_report(stale, warnings):
    lines = []
    if stale:
        lines.append("Stale decisions (%d):" % len(stale))
        for s in stale:
            lines.append("- %s [%s]: %s" % (s["id"], s["status"], "; ".join(s["reasons"])))
        lines.append("Next: run a review, write a fresh decision, or move the revisit date with a reason.")
    else:
        lines.append("No stale decisions.")
    for w in warnings:
        lines.append("warning: " + w)
    return "\n".join(lines)


def main():
    p = argparse.ArgumentParser(description="List stale decisions (read-only)")
    p.add_argument("--dir")
    p.add_argument("--today", help="override today's date, YYYY-MM-DD")
    p.add_argument("--json", action="store_true")
    p.add_argument("--hook", action="store_true")
    a = p.parse_args()
    try:
        today = parse_date(a.today) if a.today else datetime.date.today()
        if today is None:
            raise ValueError("bad --today")
        stale, warnings = scan(archive_dir(a.dir), today)
    except Exception as e:  # noqa: BLE001
        if a.hook:
            return 0
        print("error: %s" % e, file=sys.stderr)
        return 2
    if a.hook:
        if stale:
            ctx = "Decision journal: " + text_report(stale, [])
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": ctx}}))
        return 0
    print(json.dumps({"stale": stale, "warnings": warnings}, indent=2) if a.json else text_report(stale, warnings))
    return 0


if __name__ == "__main__":
    sys.exit(main())
