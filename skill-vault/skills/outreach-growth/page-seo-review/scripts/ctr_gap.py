#!/usr/bin/env python3
"""Compare an observed click-through rate with the fixed expected-CTR table.

The table is a rough benchmark, not search engine data. Positions outside 1-20
are reported as not applicable instead of guessing. When the query shows a
featured snippet, expected values are discounted by 30 percent.

Usage:
  ctr_gap.py --position 7 --ctr 0.021 --intent informational [--snippet]
             [--impressions 1200] [--target-position 3] [--json]
  ctr_gap.py --sample

--ctr accepts a fraction (0.021) or a percentage (2.1); values above 1 are
treated as percentages. Standard library only.
"""

import argparse
import json
import sys

# (low, high) as fractions, per bucket and intent.
TABLE = {
    "1": {"informational": (0.25, 0.30), "transactional": (0.20, 0.25), "branded": (0.40, 0.50)},
    "2": {"informational": (0.13, 0.17), "transactional": (0.12, 0.15), "branded": (0.15, 0.20)},
    "3": {"informational": (0.09, 0.12), "transactional": (0.08, 0.11), "branded": (0.08, 0.12)},
    "4-5": {"informational": (0.05, 0.08), "transactional": (0.05, 0.07), "branded": (0.04, 0.06)},
    "6-7": {"informational": (0.03, 0.05), "transactional": (0.03, 0.04), "branded": (0.02, 0.04)},
    "8-10": {"informational": (0.015, 0.03), "transactional": (0.015, 0.03), "branded": (0.01, 0.02)},
    "11-20": {"informational": (0.005, 0.015), "transactional": (0.005, 0.01), "branded": (0.0, 0.01)},
}
SNIPPET_FACTOR = 0.70


def bucket(position):
    p = int(round(position))
    if p < 1 or p > 20:
        return None
    if p <= 3:
        return str(p)
    if p <= 5:
        return "4-5"
    if p <= 7:
        return "6-7"
    if p <= 10:
        return "8-10"
    return "11-20"


def expected(position, intent, snippet):
    b = bucket(position)
    if b is None:
        return None
    lo, hi = TABLE[b][intent]
    f = SNIPPET_FACTOR if snippet else 1.0
    return {"bucket": b, "low": lo * f, "high": hi * f, "mid": (lo + hi) / 2 * f}


def analyse(position, ctr, intent, snippet=False, impressions=None, target_position=None):
    if ctr > 1:
        ctr = ctr / 100.0
    exp = expected(position, intent, snippet)
    result = {"position": position, "observed_ctr": ctr, "intent": intent,
              "snippet_discount_applied": snippet, "method": "fixed benchmark table, rough"}
    if exp is None:
        result.update({"verdict": "not applicable", "reason": "position outside 1-20"})
        return result
    if ctr < exp["low"]:
        verdict = "below expected range"
    elif ctr > exp["high"]:
        verdict = "above expected range"
    else:
        verdict = "within expected range"
    result.update({"bucket": exp["bucket"],
                   "expected_range": [round(exp["low"], 4), round(exp["high"], 4)],
                   "gap_vs_midpoint": round(ctr - exp["mid"], 4),
                   "verdict": verdict})
    if impressions is not None:
        result["estimated_clicks_gap_vs_midpoint"] = round((exp["mid"] - ctr) * impressions)
    if target_position is not None:
        tgt = expected(target_position, intent, snippet)
        if tgt is None:
            result["target_estimate"] = "not applicable (target position outside 1-20)"
        elif impressions is not None:
            result["target_estimate"] = {
                "target_position": target_position,
                "estimated_clicks_range": [round(tgt["low"] * impressions), round(tgt["high"] * impressions)],
                "note": "estimate from the benchmark table, not a promise",
            }
    return result


def render(r):
    if r["verdict"] == "not applicable":
        return f"Position {r['position']}: not applicable ({r['reason']})."
    lo, hi = r["expected_range"]
    lines = [f"Position {r['position']} ({r['intent']}{', snippet discount' if r['snippet_discount_applied'] else ''}): "
             f"observed {r['observed_ctr'] * 100:.2f}%, expected {lo * 100:.2f}% to {hi * 100:.2f}%  ->  {r['verdict']}"]
    if "estimated_clicks_gap_vs_midpoint" in r:
        lines.append(f"  estimated clicks gap vs midpoint: {r['estimated_clicks_gap_vs_midpoint']}")
    te = r.get("target_estimate")
    if isinstance(te, dict):
        a, b = te["estimated_clicks_range"]
        lines.append(f"  at position {te['target_position']}: about {a} to {b} clicks ({te['note']})")
    elif te:
        lines.append(f"  {te}")
    return "\n".join(lines)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--position", type=float)
    p.add_argument("--ctr", type=float)
    p.add_argument("--intent", choices=["informational", "transactional", "branded"], default="informational")
    p.add_argument("--snippet", action="store_true", help="the query shows a featured snippet")
    p.add_argument("--impressions", type=int)
    p.add_argument("--target-position", type=float)
    p.add_argument("--json", action="store_true")
    p.add_argument("--sample", action="store_true")
    a = p.parse_args(argv)
    if a.sample:
        for kw in ({"position": 7, "ctr": 0.021, "intent": "informational", "snippet": True, "impressions": 1200, "target_position": 3},
                   {"position": 2, "ctr": 20.0, "intent": "branded"},
                   {"position": 34, "ctr": 0.001, "intent": "informational"}):
            print(render(analyse(**kw)))
        return 0
    if a.position is None or a.ctr is None:
        p.error("--position and --ctr are required (or use --sample)")
    if a.ctr < 0 or a.position <= 0:
        p.error("position must be positive and ctr must not be negative")
    r = analyse(a.position, a.ctr, a.intent, a.snippet, a.impressions, a.target_position)
    print(json.dumps(r, indent=2) if a.json else render(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
