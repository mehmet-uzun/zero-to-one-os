#!/usr/bin/env python3
"""Funnel drop-off analysis for signup, checkout or onboarding flows (stdlib only).

Input JSON: [{"step": "Landing visit", "count": 10000}, {"step": "Clicked sign up", "count": 4200}, ...]
(an object {"steps": [{"name":..., "users":...}]} is also accepted).

  python3 funnel_analyzer.py steps.json [--json]
  cat steps.json | python3 funnel_analyzer.py - --json

Reports step conversion, lost units, the worst step by rate and by absolute loss, and the
overall gain if the worst step's drop were halved (propagated through later steps).
Every finding is a fix-or-test decision for the human; the script gives numbers only.
"""
import argparse
import json
import sys


def load(path):
    raw = json.load(sys.stdin if path == "-" else open(path))
    steps = raw["steps"] if isinstance(raw, dict) else raw
    out = []
    for s in steps:
        name = s.get("step", s.get("name"))
        n = s.get("count", s.get("users"))
        if name is None or n is None or n < 0:
            raise SystemExit("each step needs a name and a non-negative count")
        out.append((name, n))
    if len(out) < 2 or out[0][1] <= 0:
        raise SystemExit("need at least 2 steps and a positive first count")
    return out


def analyze(steps):
    top = steps[0][1]
    rows = []
    for i, (name, n) in enumerate(steps):
        prev = steps[i - 1][1] if i else n
        conv = n / prev if prev else 0.0
        rows.append({"step": name, "count": n, "step_conversion": round(conv, 4),
                     "drop_rate": round(1 - conv, 4) if i else 0.0,
                     "lost": (prev - n) if i else 0,
                     "cumulative": round(n / top, 4)})
    body = rows[1:]
    worst_rate = max(body, key=lambda r: r["drop_rate"])
    worst_loss = max(body, key=lambda r: r["lost"])
    # halve the worst-by-rate drop, propagate through later steps
    idx = rows.index(worst_rate)
    prev = rows[idx - 1]["count"]
    gained = prev * worst_rate["drop_rate"] / 2
    cascade = 1.0
    for j in range(idx + 1, len(rows)):
        cascade *= rows[j]["step_conversion"]
    extra_end = gained * cascade
    return {"overall_conversion": round(steps[-1][1] / top, 4), "steps": rows,
            "worst_by_rate": worst_rate["step"], "worst_by_loss": worst_loss["step"],
            "halve_worst_drop": {"step": worst_rate["step"], "extra_units_at_end": round(extra_end, 1),
                                 "overall_after": round((steps[-1][1] + extra_end) / top, 4)},
            "note": "measure with a test before claiming the gain; 'fix' bugs, 'test' hypotheses"}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file", help="steps JSON path or - for stdin")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    r = analyze(load(a.file))
    if a.json:
        print(json.dumps(r, indent=2))
        return 0
    print("%-28s %8s %9s %9s %9s" % ("step", "count", "step conv", "lost", "cumul."))
    for x in r["steps"]:
        print("%-28s %8d %8.1f%% %9d %8.1f%%" % (x["step"][:28], x["count"], 100 * x["step_conversion"], x["lost"], 100 * x["cumulative"]))
    print("overall: %.2f%%   worst by rate: %s   worst by loss: %s" % (100 * r["overall_conversion"], r["worst_by_rate"], r["worst_by_loss"]))
    h = r["halve_worst_drop"]
    print("halving the drop at '%s' adds about %s units at the end (overall %.2f%%)" % (h["step"], h["extra_units_at_end"], 100 * h["overall_after"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
