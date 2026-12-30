#!/usr/bin/env python3
"""Experiment ledger (experiments/ledger.jsonl) and ICE-ranked backlog. stdlib only.

  python3 ledger.py add --file experiments/ledger.jsonl --json '{"id":"EXP-001",...}'
  python3 ledger.py search --file experiments/ledger.jsonl pricing page headline
  python3 ledger.py backlog --file experiments/backlog.json          # ranked by ICE
  python3 ledger.py velocity --file experiments/ledger.jsonl

Ledger fields: id, date, hypothesis, surface, variants, primary_metric, result
(winner|loser|inconclusive), lift, ci, p, guardrails, lesson, pattern, apply_to, status
(implemented|parked|needs-follow-up|rolled-back|unproven).
Backlog items: {"id","idea","impact","confidence","ease"} each 1-10.
"""
import argparse
import json
import os
import sys

REQUIRED = ["id", "date", "hypothesis", "primary_metric", "result", "status"]


def load(path):
    if not os.path.exists(path):
        return []
    rows = []
    with open(path) as f:
        for i, line in enumerate(f, 1):
            line = line.strip()
            if line:
                try:
                    rows.append(json.loads(line))
                except ValueError:
                    print("warning: skipping bad line %d" % i, file=sys.stderr)
    return rows


def cmd_add(a):
    row = json.loads(a.json)
    miss = [k for k in REQUIRED if not row.get(k)]
    if miss:
        print("error: missing fields: %s" % ", ".join(miss), file=sys.stderr)
        return 2
    if any(r.get("id") == row["id"] for r in load(a.file)):
        print("error: id %s already exists" % row["id"], file=sys.stderr)
        return 2
    os.makedirs(os.path.dirname(os.path.abspath(a.file)), exist_ok=True)
    with open(a.file, "a") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print("added %s" % row["id"])
    return 0


def cmd_search(a):
    terms = [t.lower() for t in a.terms]
    scored = []
    for r in load(a.file):
        blob = json.dumps(r, ensure_ascii=False).lower()
        s = sum(blob.count(t) for t in terms)
        if s:
            scored.append((s, r))
    for s, r in sorted(scored, key=lambda x: -x[0])[: a.limit]:
        print("%s | %s | %s | lesson: %s" % (r["id"], r.get("result"), r.get("hypothesis", "")[:90], r.get("lesson", "")))
    return 0


def cmd_backlog(a):
    with open(a.file) as f:
        items = json.load(f)
    for it in items:
        it["ice"] = round((it["impact"] + it["confidence"] + it["ease"]) / 3, 2)
    for it in sorted(items, key=lambda x: -x["ice"]):
        print("%.2f  %s  %s" % (it["ice"], it.get("id", "-"), it["idea"]))
    return 0


def cmd_velocity(a):
    rows = load(a.file)
    done = [r for r in rows if r.get("result")]
    wins = [r for r in done if r["result"] == "winner"]
    print("experiments: %d  winners: %d  win rate: %.0f%%" % (len(done), len(wins), 100.0 * len(wins) / len(done) if done else 0))
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("add", "search", "backlog", "velocity"):
        p = sub.add_parser(name)
        p.add_argument("--file", required=True)
        if name == "add":
            p.add_argument("--json", required=True)
        if name == "search":
            p.add_argument("terms", nargs="+")
            p.add_argument("--limit", type=int, default=5)
    a = ap.parse_args()
    return {"add": cmd_add, "search": cmd_search, "backlog": cmd_backlog, "velocity": cmd_velocity}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
