#!/usr/bin/env python3
"""Blast radius and error-budget cost of a chaos experiment, with a go/no-go.

  affected users        = traffic_share x user_population
  budget consumed (min) = duration x traffic_share x (baseline_availability - availability_under_fault)
  share of budget       = consumed / window error budget (minutes)

  GREEN  < 1% of the budget    -> PROCEED
  YELLOW 1-10%                 -> REDUCE traffic share or duration, or PROCEED with explicit owner sign-off
  RED    > 10%                 -> ABORT (do not run)

The window budget comes from the SLO: pass --budget-json with the JSON output of
error_budget_calculator.py (budget_minutes), or --budget-minutes directly.

Usage:
  python3 error_budget_calculator.py --target 99.9 --window-days 28 --format json > budget.json
  python3 blast_radius_calculator.py --traffic-share 0.05 --user-pop 100000 --duration-min 15 --budget-json budget.json
  python3 blast_radius_calculator.py --traffic-share 0.01 --user-pop 50000 --duration-min 10 --budget-minutes 43.2 --format json
Exit: 0 GREEN or YELLOW, 1 RED, 2 bad input.
"""
import argparse
import json
import sys


def calculate(share, users, minutes, baseline, impacted, budget_min):
    if not 0 < share <= 1:
        raise ValueError("traffic-share must be in (0, 1]")
    if not (0 < impacted <= 1 and 0 < baseline <= 1):
        raise ValueError("availabilities must be in (0, 1]")
    if budget_min <= 0 or minutes <= 0 or users < 0:
        raise ValueError("budget-minutes and duration-min must be > 0, user-pop >= 0")
    consumed = minutes * share * max(baseline - impacted, 0.0)
    pct = 100 * consumed / budget_min
    if pct < 1:
        risk, rec = "GREEN", "PROCEED"
    elif pct <= 10:
        risk, rec = "YELLOW", "REDUCE traffic share or duration, or PROCEED with explicit owner sign-off"
    else:
        risk, rec = "RED", "ABORT: exceeds 10% of the error budget; shrink the blast radius"
    return {
        "inputs": {"traffic_share": share, "user_pop": users, "duration_min": minutes,
                   "baseline_availability": baseline, "availability_under_fault": impacted, "budget_minutes": budget_min},
        "affected_users": int(users * share),
        "budget_consumed_min": round(consumed, 4),
        "budget_consumed_pct": round(pct, 2),
        "risk": risk,
        "recommendation": rec,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--traffic-share", type=float, required=True, help="fraction of traffic exposed, 0-1")
    ap.add_argument("--user-pop", type=int, default=0)
    ap.add_argument("--duration-min", type=float, required=True)
    ap.add_argument("--baseline-availability", type=float, default=0.999)
    ap.add_argument("--availability-under-fault", type=float, default=0.95, help="expected availability for exposed traffic")
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--budget-json", help="JSON from error_budget_calculator.py --format json ('-' for stdin)")
    src.add_argument("--budget-minutes", type=float)
    ap.add_argument("--format", choices=["text", "json"], default="text")
    a = ap.parse_args()
    try:
        if a.budget_json:
            fh = sys.stdin if a.budget_json == "-" else open(a.budget_json, encoding="utf-8")
            budget = float(json.load(fh)["budget_minutes"])
        else:
            budget = a.budget_minutes
        r = calculate(a.traffic_share, a.user_pop, a.duration_min, a.baseline_availability, a.availability_under_fault, budget)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    if a.format == "json":
        print(json.dumps(r, indent=2))
    else:
        i = r["inputs"]
        print(f"Blast radius: {i['traffic_share']:.2%} of traffic for {i['duration_min']} min, ~{r['affected_users']:,} users")
        print(f"Error budget: {r['budget_consumed_min']} of {i['budget_minutes']} min ({r['budget_consumed_pct']}%)")
        print(f"{r['risk']}: {r['recommendation']}")
    return 1 if r["risk"] == "RED" else 0


if __name__ == "__main__":
    sys.exit(main())
