#!/usr/bin/env python3
"""Deterministic usage-based AI commerce & vertical SaaS gross margin and ROI calculator."""

from __future__ import annotations

import argparse
import json
import sys


def compute(price_per_interaction: float, inference_cost: float, monthly_interactions: int, platform_fee: float, fixed_infra_per_tenant: float) -> dict:
    if monthly_interactions < 0 or price_per_interaction < 0 or inference_cost < 0:
        raise ValueError("inputs must be non-negative")
    usage_rev = price_per_interaction * monthly_interactions
    total_rev = usage_rev + platform_fee
    cogs = (inference_cost * monthly_interactions) + fixed_infra_per_tenant
    gross_profit = total_rev - cogs
    gross_margin_pct = round((gross_profit / total_rev) * 100.0, 2) if total_rev > 0 else 0.0
    verdict = "HEALTHY" if gross_margin_pct >= 75.0 else ("WATCH" if gross_margin_pct >= 60.0 else "LOW_MARGIN")
    return {
        "monthly_interactions": monthly_interactions,
        "usage_revenue_usd": round(usage_rev, 2),
        "platform_fee_usd": round(platform_fee, 2),
        "total_revenue_usd": round(total_rev, 2),
        "total_cogs_usd": round(cogs, 2),
        "gross_profit_usd": round(gross_profit, 2),
        "gross_margin_pct": gross_margin_pct,
        "verdict": verdict,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Usage-based AI assistant & vertical SaaS gross margin calculator")
    ap.add_argument("--price-per-interaction", type=float, default=0.10)
    ap.add_argument("--inference-cost", type=float, default=0.015)
    ap.add_argument("--monthly-interactions", type=int, default=10000)
    ap.add_argument("--platform-fee", type=float, default=199.0)
    ap.add_argument("--fixed-infra", type=float, default=35.0)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()

    if args.self_test:
        ok = compute(0.10, 0.015, 10000, 199.0, 35.0)
        low = compute(0.02, 0.015, 10000, 0.0, 50.0)
        assert ok["verdict"] == "HEALTHY" and low["verdict"] == "LOW_MARGIN", (ok, low)
        print(json.dumps({"status": "SELF_TEST_PASS", "sample_healthy": ok, "sample_low": low}, indent=2))
        return

    res = compute(args.price_per_interaction, args.inference_cost, args.monthly_interactions, args.platform_fee, args.fixed_infra)
    print(json.dumps(res, indent=2))
    if res["verdict"] == "LOW_MARGIN":
        sys.exit(2)


if __name__ == "__main__":
    main()
