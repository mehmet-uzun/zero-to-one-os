#!/usr/bin/env python3
"""Per-URL measurement history so re-audits show deltas (stdlib only).

  python3 landing_history.py add --file landing-history.json --url https://x.test/p --json '{"date":"010125","h1_match":"drift","lcp_s":4.2,"form_fields":9}'
  python3 landing_history.py diff --file landing-history.json --url https://x.test/p

Store raw measurements (seconds, counts, verdict words), not composite grades.
"""
import argparse
import json
import os
import sys


def load(p):
    return json.load(open(p)) if os.path.exists(p) else {"pages": {}}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for n in ("add", "diff"):
        s = sub.add_parser(n)
        s.add_argument("--file", required=True)
        s.add_argument("--url", required=True)
        if n == "add":
            s.add_argument("--json", required=True)
    a = ap.parse_args()
    d = load(a.file)
    hist = d["pages"].setdefault(a.url, {"history": []})["history"]
    if a.cmd == "add":
        hist.append(json.loads(a.json))
        os.makedirs(os.path.dirname(os.path.abspath(a.file)), exist_ok=True)
        json.dump(d, open(a.file, "w"), indent=2, ensure_ascii=False)
        print("recorded entry %d for %s" % (len(hist), a.url))
        return 0
    if len(hist) < 2:
        print("need at least two entries to diff")
        return 1
    old, new = hist[-2], hist[-1]
    for k in sorted(set(old) | set(new)):
        if old.get(k) != new.get(k):
            print("%-20s %s -> %s" % (k, old.get(k), new.get(k)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
