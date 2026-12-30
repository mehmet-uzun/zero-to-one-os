#!/usr/bin/env python3
"""Price-increase scenario model and break-even check (stdlib only).

  python3 price_increase.py --customers 300 --arpu 150 --increase 0.15 [--wave 0.10] [--churn-pct 3.5] [--trial-to-paid 0.18] [--json]

For an increase of p on the affected base, MRR stays level if retention r satisfies r*(1+p)=1,
so break-even retention is 1/(1+p). Scenarios show MRR at 100%, 80% and 70% of the affected
customers retained (the last two are stress cases, not forecasts). --wave limits the share of
the base moved in the first wave (default 0.10: move 5-10% first, watch churn and support, expand).

Flags raised without being asked: trial-to-paid above 40% (likely underpriced), monthly churn
above 5% (fix churn before raising price), see the skill for the 2+ years unchanged trigger.
"""
import argparse
import json
import sys


def model(customers, arpu, inc, wave=0.10, churn_pct=None, trial_to_paid=None):
    if customers <= 0 or arpu <= 0 or inc <= -1:
        raise ValueError("customers and arpu must be positive, increase above -100%")
    base = customers * arpu
    out = {"base_mrr": round(base, 2), "break_even_retention": round(1 / (1 + inc), 4), "scenarios": [], "flags": []}
    for share, label in ((1.0, "full base"), (wave, "first wave")):
        affected = customers * share
        for r in (1.0, 0.8, 0.7):
            kept = affected * r
            mrr = (customers - affected) * arpu + kept * arpu * (1 + inc)
            out["scenarios"].append({"rollout": label, "affected_share": share, "retention": r,
                                     "mrr": round(mrr, 2), "delta_mrr": round(mrr - base, 2)})
    if trial_to_paid is not None and trial_to_paid > 0.40:
        out["flags"].append("trial-to-paid above 40%: likely underpriced; test a 20-30% increase on new customers first")
    if churn_pct is not None and churn_pct > 5:
        out["flags"].append("monthly churn above 5%: fix churn first; price increases accelerate churners")
    if inc > 0:
        out["flags"].append("price increases on a justified basis typically cost 5-15%% of affected customers (usually the least profitable); judge against break-even retention %.1f%%" % (100 / (1 + inc)))
    out["note"] = "test on new customers first, then waves of 5-10% of the base, announce months ahead with a reason and a soft landing"
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--customers", type=float, required=True)
    ap.add_argument("--arpu", type=float, required=True)
    ap.add_argument("--increase", type=float, required=True, help="0.15 for +15%")
    ap.add_argument("--wave", type=float, default=0.10)
    ap.add_argument("--churn-pct", type=float)
    ap.add_argument("--trial-to-paid", type=float, help="0.18 for 18%")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    try:
        r = model(a.customers, a.arpu, a.increase, a.wave, a.churn_pct, a.trial_to_paid)
    except ValueError as e:
        print("error: %s" % e, file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps(r, indent=2))
    else:
        print("base MRR %.0f   break-even retention %.1f%%" % (r["base_mrr"], 100 * r["break_even_retention"]))
        for s in r["scenarios"]:
            print("%-11s retained %3d%%  MRR %10.0f  delta %+10.0f" % (s["rollout"], 100 * s["retention"], s["mrr"], s["delta_mrr"]))
        for f in r["flags"]:
            print("flag: " + f)
    return 0


if __name__ == "__main__":
    sys.exit(main())
