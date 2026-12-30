#!/usr/bin/env python3
"""review_history.py - Append-only weekly review history, regression check, next-action ranking.

Stdlib only, deterministic, no network.

Subcommands:
  append   add one JSON line (date, score, verdict, gate, counts) to the history file
  compare  compare a new record with the last stored one; regressions become priority 0
  rank     rank candidate next actions by impact x ease and print the top 3

History file: JSON Lines, one record per review, oldest first. A malformed line is
skipped with a one-line warning on stderr. Nothing is ever rewritten or deleted.

Usage:
  python review_history.py append --history H.jsonl --score 72 --verdict DRIFTING \
      --gate COMPLETE --loops 14 --stalled 2 --no-next 1 [--date 2026-01-05]
  python review_history.py compare --history H.jsonl --score 60 --gate INCOMPLETE \
      --loops 20 --stalled 4 --no-next 3
  python review_history.py rank --input actions.json
      actions.json: [{"action": "...", "impact": 1-5, "ease": 1-5}, ...]

Exit codes: 0 ok (also when there is no history), 1 regression found (compare), 2 bad input.
"""
import argparse
import json
import sys
from datetime import date

SCORE_DROP = 5.0


def load(path):
    rows = []
    try:
        with open(path, "r", encoding="utf-8") as f:
            for n, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    obj = json.loads(line)
                    if not isinstance(obj, dict):
                        raise ValueError("not an object")
                    rows.append(obj)
                except ValueError:
                    print(f"warning: skipped malformed history line {n}", file=sys.stderr)
    except FileNotFoundError:
        pass
    return rows


def record_from(a):
    return {"date": a.date or date.today().isoformat(), "score": a.score, "verdict": a.verdict,
            "gate": a.gate, "loops": a.loops, "stalled": a.stalled, "no_next": a.no_next}


def cmd_append(a):
    rec = record_from(a)
    with open(a.history, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, sort_keys=True) + "\n")
    print(f"appended review {rec['date']} to {a.history}")
    return 0


def cmd_compare(a):
    rows = load(a.history)
    if not rows:
        print("No history yet: nothing to compare. Run weekly_review_gate.py and "
              "commitment_auditor.py, then `review_history.py append` to start the record.")
        return 0
    prev, cur = rows[-1], record_from(a)
    flags = []
    if prev.get("score") is not None and cur["score"] is not None and prev["score"] - cur["score"] >= SCORE_DROP:
        flags.append(f"health score fell {prev['score']} -> {cur['score']}")
    if prev.get("gate") == "COMPLETE" and cur["gate"] == "INCOMPLETE":
        flags.append("gate went COMPLETE -> INCOMPLETE")
    for k, label in (("stalled", "stalled commitments"), ("no_next", "commitments without next action")):
        if isinstance(prev.get(k), int) and isinstance(cur[k], int) and cur[k] > prev[k]:
            flags.append(f"{label} rose {prev[k]} -> {cur[k]}")
    print(f"Last review: {prev.get('date')}  score {prev.get('score')}  gate {prev.get('gate')}")
    if flags:
        print("PRIORITY 0 (regressions vs last review):")
        for f in flags:
            print(f"  - {f}")
        return 1
    print("No regression vs last review.")
    return 0


def cmd_rank(a):
    try:
        with open(a.input, "r", encoding="utf-8") as f:
            items = json.load(f)
        for i in items:
            if not (1 <= i["impact"] <= 5 and 1 <= i["ease"] <= 5):
                raise ValueError("impact and ease must be 1-5")
            i["action"]
    except (OSError, ValueError, KeyError, TypeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    items.sort(key=lambda i: (-i["impact"] * i["ease"], -i["impact"]))
    for n, i in enumerate(items[:3], 1):
        print(f"{n}. {i['action']}  (impact {i['impact']} x ease {i['ease']} = {i['impact'] * i['ease']})")
    if not items:
        print("No candidate actions. Produce them from the scanner and auditor output first.")
    return 0


def main(argv):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="cmd")
    for name in ("append", "compare"):
        s = sub.add_parser(name)
        s.add_argument("--history", required=True)
        s.add_argument("--score", type=float)
        s.add_argument("--verdict", default="")
        s.add_argument("--gate", default="")
        s.add_argument("--loops", type=int)
        s.add_argument("--stalled", type=int)
        s.add_argument("--no-next", dest="no_next", type=int)
        s.add_argument("--date")
    r = sub.add_parser("rank")
    r.add_argument("--input", required=True)
    a = p.parse_args(argv)
    if a.cmd == "append":
        return cmd_append(a)
    if a.cmd == "compare":
        return cmd_compare(a)
    if a.cmd == "rank":
        return cmd_rank(a)
    p.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
