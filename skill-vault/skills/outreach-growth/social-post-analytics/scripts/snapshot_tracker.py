#!/usr/bin/env python3
"""snapshot_tracker.py: per-account JSONL snapshots and trend (informational only).

  record: append {date, account, followers, posts, median_er, note} to a JSONL file
  trend : print follower and engagement deltas between the first and last snapshot
          and a linear projection. The projection is informational; follower count is
          not a success metric (track conversations and references instead).
Exit codes: 0 ok, 2 fewer than 2 snapshots, 4 bad input. Stdlib only. No network.
"""
import argparse
import datetime
import json
import sys


def load(path, account):
    rows = []
    try:
        for line in open(path, encoding="utf-8"):
            if line.strip():
                r = json.loads(line)
                if not account or r.get("account") == account:
                    rows.append(r)
    except FileNotFoundError:
        pass
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(4)
    return sorted(rows, key=lambda r: r.get("date", ""))


def main():
    ap = argparse.ArgumentParser(description="Snapshot and trend tracker.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("record")
    r.add_argument("--file", required=True)
    r.add_argument("--account", required=True)
    r.add_argument("--followers", type=int, required=True)
    r.add_argument("--posts", type=int, default=0)
    r.add_argument("--median-er", type=float, default=0.0)
    r.add_argument("--date", default=datetime.date.today().isoformat())
    r.add_argument("--note", default="")
    t = sub.add_parser("trend")
    t.add_argument("--file", required=True)
    t.add_argument("--account")
    t.add_argument("--project-days", type=int, default=30)
    a = ap.parse_args()
    if a.cmd == "record":
        rec = {"date": a.date, "account": a.account, "followers": a.followers, "posts": a.posts, "median_er": a.median_er, "note": a.note}
        with open(a.file, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec) + "\n")
        print("recorded", json.dumps(rec))
        return 0
    rows = load(a.file, a.account)
    if len(rows) < 2:
        print("Need at least 2 snapshots for a trend.")
        return 2
    f, l = rows[0], rows[-1]
    days = max(1, (datetime.date.fromisoformat(l["date"]) - datetime.date.fromisoformat(f["date"])).days)
    rate = (l["followers"] - f["followers"]) / days
    print(f"{l.get('account', '')}: {f['followers']} -> {l['followers']} followers over {days} days ({rate:+.1f}/day)")
    print(f"median engagement rate: {f.get('median_er', 0):.2%} -> {l.get('median_er', 0):.2%}")
    print(f"projection in {a.project_days} days: {round(l['followers'] + rate * a.project_days)} (informational only; not a success metric)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
