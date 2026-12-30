#!/usr/bin/env python3
"""Deterministic consumer subscription funnel, net LTV (after store/MoR fees), and LTV:CAC simulator."""

from __future__ import annotations

import argparse
import json
import sys


def simulate(installs: int, trial_rate: float, paid_conv: float, price_usd: float, monthly_churn: float, fee_pct: float, cpi_usd: float) -> dict:
    if installs <= 0 or monthly_churn <= 0 or price_usd <= 0:
        raise ValueError("installs, monthly_churn, and price_usd must be positive")
    trials = installs * trial_rate
    paid_users = trials * paid_conv
    avg_lifetime_months = 1.0 / monthly_churn
    net_arpu = price_usd * (1.0 - fee_pct / 100.0)
    ltv_per_paid = net_arpu * avg_lifetime_months
    cac_per_paid = (installs * cpi_usd) / paid_users if paid_users > 0 else float("inf")
    ltv_cac = round(ltv_per_paid / cac_per_paid, 2) if cac_per_paid > 0 and cac_per_paid != float("inf") else 0.0
    payback_months = round(cac_per_paid / net_arpu, 2) if net_arpu > 0 and cac_per_paid != float("inf") else 999.0
    verdict = "SCALE_READY" if ltv_cac >= 3.0 else ("OPTIMIZE_PAYWALL" if ltv_cac >= 1.5 else "UNPROFITABLE")
    return {
        "installs": installs,
        "trials": round(trials, 1),
        "paid_users": round(paid_users, 1),
        "avg_lifetime_months": round(avg_lifetime_months, 2),
        "net_ltv_per_paid_usd": round(ltv_per_paid, 2),
        "cac_per_paid_usd": round(cac_per_paid, 2),
        "ltv_to_cac": ltv_cac,
        "payback_months": payback_months,
        "verdict": verdict,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Consumer subscription paywall & LTV:CAC simulator")
    ap.add_argument("--installs", type=int, default=5000)
    ap.add_argument("--trial-rate", type=float, default=0.12)
    ap.add_argument("--paid-conv", type=float, default=0.40)
    ap.add_argument("--price", type=float, default=9.99)
    ap.add_argument("--monthly-churn", type=float, default=0.14)
    ap.add_argument("--fee-pct", type=float, default=15.0)
    ap.add_argument("--cpi", type=float, default=0.90)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()

    if args.self_test:
        good = simulate(5000, 0.14, 0.42, 9.99, 0.12, 15.0, 0.90)
        bad = simulate(5000, 0.04, 0.20, 4.99, 0.30, 30.0, 2.50)
        assert good["verdict"] == "SCALE_READY" and bad["verdict"] == "UNPROFITABLE", (good, bad)
        print(json.dumps({"status": "SELF_TEST_PASS", "sample_good": good, "sample_bad": bad}, indent=2))
        return

    res = simulate(args.installs, args.trial_rate, args.paid_conv, args.price, args.monthly_churn, args.fee_pct, args.cpi)
    print(json.dumps(res, indent=2))
    if res["verdict"] == "UNPROFITABLE":
        sys.exit(2)


if __name__ == "__main__":
    main()
