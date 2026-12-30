#!/usr/bin/env python3
"""Revenue impact of better save rate and payment recovery (stdlib only).

Input JSON keys: mrr, monthly_churn_rate_pct, voluntary_churn_pct, current_save_rate_pct,
target_save_rate_pct, current_recovery_rate_pct, target_recovery_rate_pct, avg_customer_mrr.

  python3 churn_impact.py inputs.json [--json]
  python3 churn_impact.py --example     # print an example input

Red flags it raises: save rate under 5%, recovery under 20%. Targets are scenarios, not forecasts.
"""
import argparse
import json
import sys

EXAMPLE = {"mrr": 50000, "monthly_churn_rate_pct": 4.5, "voluntary_churn_pct": 65,
           "current_save_rate_pct": 8, "target_save_rate_pct": 20,
           "current_recovery_rate_pct": 15, "target_recovery_rate_pct": 35, "avg_customer_mrr": 150}
KEYS = list(EXAMPLE)


def calc(i):
    miss = [k for k in KEYS if k not in i]
    if miss:
        raise SystemExit("missing keys: %s" % ", ".join(miss))
    if i["monthly_churn_rate_pct"] <= 0 or i["avg_customer_mrr"] <= 0:
        raise SystemExit("churn rate and avg_customer_mrr must be positive")
    churned = i["mrr"] * i["monthly_churn_rate_pct"] / 100
    vol = churned * i["voluntary_churn_pct"] / 100
    inv = churned - vol
    cur = vol * i["current_save_rate_pct"] / 100 + inv * i["current_recovery_rate_pct"] / 100
    tgt = vol * i["target_save_rate_pct"] / 100 + inv * i["target_recovery_rate_pct"] / 100
    save_gain = vol * (i["target_save_rate_pct"] - i["current_save_rate_pct"]) / 100
    rec_gain = inv * (i["target_recovery_rate_pct"] - i["current_recovery_rate_pct"]) / 100
    extra_customers = (save_gain + rec_gain) / i["avg_customer_mrr"]
    ltv = i["avg_customer_mrr"] / (i["monthly_churn_rate_pct"] / 100)
    flags = []
    if i["current_save_rate_pct"] < 5:
        flags.append("save rate under 5%: offers are not matched to cancel reasons")
    if i["current_recovery_rate_pct"] < 20:
        flags.append("payment recovery under 20%: check retry logic and dunning emails")
    focus = ("cancel flow" if save_gain > 1.5 * rec_gain else
             "dunning and payment recovery" if rec_gain > 1.5 * save_gain else
             "dunning first (usually quicker to ship), then cancel flow")
    return {"churned_mrr_month": round(churned), "voluntary_mrr": round(vol), "involuntary_mrr": round(inv),
            "saved_mrr_now": round(cur), "saved_mrr_target": round(tgt),
            "extra_mrr_month": round(tgt - cur), "extra_mrr_year": round((tgt - cur) * 12),
            "extra_customers_month": round(extra_customers, 1), "implied_ltv_per_customer": round(ltv),
            "focus": focus, "red_flags": flags}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file", nargs="?")
    ap.add_argument("--example", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if a.example or not a.file:
        print(json.dumps(EXAMPLE, indent=2))
        return 0
    r = calc(json.load(open(a.file)))
    if a.json:
        print(json.dumps(r, indent=2))
    else:
        for k, v in r.items():
            print("%-24s %s" % (k, v))
    return 0


if __name__ == "__main__":
    sys.exit(main())
