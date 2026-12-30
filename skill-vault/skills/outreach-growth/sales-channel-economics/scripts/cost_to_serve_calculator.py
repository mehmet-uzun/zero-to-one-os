#!/usr/bin/env python3
"""cost_to_serve_calculator.py

Fully loaded cost-to-serve per deal AND per dollar of ARR for each sales or
distribution channel. Direct cost lines are reported separately from
allocated overhead. Partner-specific costs teams usually forget (channel
manager, partner enablement time, certification, channel-conflict overhead)
are flagged when left at $0 on a partner-type channel.

Accepts one channel ({"channel_name": ..., "costs": {...}}) or several
({"channels": [...]}). With several channels it also validates that overhead
is allocated consistently: same basis everywhere, and a partner channel's
overhead % not below half of the direct channel's.

Stdlib only. Deterministic.

Usage:
    python3 cost_to_serve_calculator.py --sample
    python3 cost_to_serve_calculator.py --input channels.json --output markdown
    python3 cost_to_serve_calculator.py --input channels.json --output json
"""
from __future__ import annotations

import argparse
import json
import sys
from typing import Any

HIDDEN_COST_KEYS = {
    "channel_manager_attribution": "Channel manager headcount attribution",
    "partner_enablement_time": "Partner enablement time (your AE/SE hours co-selling and training partners)",
    "certification_investment": "Partner certification and training investment",
    "channel_conflict_overhead": "Channel-conflict resolution overhead",
}

DIRECT_COST_KEYS = [
    "sdr_attribution",
    "ae_attribution",
    "sales_engineer_attribution",
    "channel_manager_attribution",
    "customer_success_attribution",
    "support_attribution",
    "marketing_attribution",
    "partner_discount",
    "partner_MDF",
    "partner_enablement_time",
    "certification_investment",
    "channel_conflict_overhead",
    "tooling_attribution",
]

PARTNER_TAGS = ("partner", "reseller", "oem", "marketplace", "distributor", "alliance")


def _num(v: Any, default: float = 0.0) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def is_partner_type(name: str, costs: dict) -> bool:
    n = name.lower()
    return (any(t in n for t in PARTNER_TAGS)
            or _num(costs.get("partner_discount")) > 0
            or _num(costs.get("partner_MDF")) > 0)


def compute_cost_to_serve(payload: dict) -> dict:
    channel_name = payload.get("channel_name", "unnamed-channel")
    deal_volume = _num(payload.get("deal_volume"), 0)
    gross_revenue = _num(payload.get("gross_revenue"), 0)
    costs = payload.get("costs", {}) or {}

    if deal_volume <= 0 or gross_revenue <= 0:
        return {"error": "deal_volume and gross_revenue must both be > 0", "channel_name": channel_name}

    direct_breakdown = {k: _num(costs.get(k), 0) for k in DIRECT_COST_KEYS}
    direct_total = sum(direct_breakdown.values())

    overhead_pct = _num(costs.get("overhead_allocation_pct"), 0)
    if overhead_pct < 0 or overhead_pct > 100:
        return {"error": f"overhead_allocation_pct must be 0..100, got {overhead_pct}", "channel_name": channel_name}
    overhead_total = gross_revenue * (overhead_pct / 100.0)
    total_loaded_cost = direct_total + overhead_total

    cost_per_deal = total_loaded_cost / deal_volume
    cost_per_arr_dollar = total_loaded_cost / gross_revenue
    margin_after_cts_pct = (1.0 - cost_per_arr_dollar) * 100.0

    partner_type = is_partner_type(channel_name, costs)
    hidden_flags = []
    if partner_type:
        for k, label in HIDDEN_COST_KEYS.items():
            if direct_breakdown.get(k, 0) == 0:
                hidden_flags.append(f"'{k}' is $0, likely understated. {label} is one of the most often "
                                    "forgotten partner-channel costs.")

    warnings = []
    disc, mdf = direct_breakdown["partner_discount"], direct_breakdown["partner_MDF"]
    if disc > 0 and mdf > disc:
        warnings.append("MDF exceeds partner discount; check that MDF is not double-counted as discount.")
    if overhead_pct > 50:
        warnings.append(f"Overhead allocation of {overhead_pct:.1f}% is unusually high. Check the denominator "
                        "(revenue vs gross profit) is the same for every channel.")
    if overhead_pct < 5 and partner_type:
        warnings.append(f"Partner channel overhead allocation of {overhead_pct:.1f}% is unusually low. Channel "
                        "manager, partner program, certification and MDF all sit in your own P&L; inconsistent "
                        "allocation is the most common source of false partner-margin lift.")

    result = {
        "channel_name": channel_name,
        "partner_type": partner_type,
        "deal_volume": deal_volume,
        "gross_revenue": gross_revenue,
        "direct_breakdown": direct_breakdown,
        "direct_total": round(direct_total, 2),
        "overhead_allocation_pct": overhead_pct,
        "overhead_allocation_basis": costs.get("overhead_allocation_basis"),
        "overhead_total": round(overhead_total, 2),
        "total_loaded_cost": round(total_loaded_cost, 2),
        "cost_per_deal": round(cost_per_deal, 2),
        "cost_per_arr_dollar": round(cost_per_arr_dollar, 4),
        "cost_to_serve_pct_of_revenue": round(cost_per_arr_dollar * 100.0, 2),
        "margin_after_cost_to_serve_pct": round(margin_after_cts_pct, 2),
        "hidden_cost_flags": hidden_flags,
        "warnings": warnings,
    }
    gm = payload.get("gross_margin_pct")
    if gm is not None:
        gm = _num(gm)
        gm = gm * 100.0 if gm <= 1 else gm
        result["product_gross_margin_pct"] = gm
        result["loaded_contribution_margin_pct"] = round(gm - cost_per_arr_dollar * 100.0, 2)
    return result


def consistency_checks(results: list) -> list:
    ok = [r for r in results if "error" not in r]
    issues = []
    bases = {r["overhead_allocation_basis"] for r in ok if r.get("overhead_allocation_basis")}
    if len(bases) > 1:
        issues.append(f"Overhead allocated on different bases ({', '.join(sorted(bases))}). Use one basis for "
                      "every channel or the margin comparison is contaminated.")
    if ok and not bases:
        issues.append("overhead_allocation_basis not stated; confirm the same basis (revenue, deal count or "
                      "activity driver) is used for every channel.")
    direct = [r for r in ok if not r["partner_type"]]
    partner = [r for r in ok if r["partner_type"]]
    if direct and partner:
        d_pct = max(r["overhead_allocation_pct"] for r in direct)
        for r in partner:
            if d_pct > 0 and r["overhead_allocation_pct"] < 0.5 * d_pct:
                issues.append(f"'{r['channel_name']}' overhead {r['overhead_allocation_pct']:.1f}% is under half of "
                              f"the direct channel's {d_pct:.1f}%. Justify with an activity driver or equalize.")
    return issues


def render_one(r: dict) -> list:
    if "error" in r:
        return [f"## {r.get('channel_name', '?')}", "", f"**ERROR**: {r['error']}", ""]
    lines = [
        f"## Cost-to-serve: {r['channel_name']}",
        "",
        f"- Deal volume (TTM): **{r['deal_volume']:,.0f}**",
        f"- Gross revenue / ARR (TTM): **${r['gross_revenue']:,.0f}**",
        f"- Overhead allocation: **{r['overhead_allocation_pct']:.1f}%**"
        + (f" (basis: {r['overhead_allocation_basis']})" if r.get("overhead_allocation_basis") else ""),
        "",
        "| Line item | $ |",
        "|---|---:|",
    ]
    for k, v in r["direct_breakdown"].items():
        lines.append(f"| {k} | {v:,.0f} |")
    lines += [
        f"| **Direct total** | **{r['direct_total']:,.0f}** |",
        f"| Allocated overhead | {r['overhead_total']:,.0f} |",
        f"| **Total loaded cost** | **{r['total_loaded_cost']:,.0f}** |",
        "",
        f"- Cost-to-serve **per deal**: **${r['cost_per_deal']:,.2f}**",
        f"- Cost-to-serve **per $ ARR**: **${r['cost_per_arr_dollar']:.4f}** ({r['cost_to_serve_pct_of_revenue']:.1f}% of revenue)",
        f"- Margin after cost-to-serve (before COGS): **{r['margin_after_cost_to_serve_pct']:.2f}%**",
    ]
    if "loaded_contribution_margin_pct" in r:
        lines.append(f"- Loaded contribution margin (product gross margin {r['product_gross_margin_pct']:.1f}% "
                     f"minus cost-to-serve): **{r['loaded_contribution_margin_pct']:.2f}%**")
    lines.append("")
    if r["hidden_cost_flags"]:
        lines += ["### Hidden-cost flags"] + [f"- {f}" for f in r["hidden_cost_flags"]] + [""]
    if r["warnings"]:
        lines += ["### Warnings"] + [f"- {w}" for w in r["warnings"]] + [""]
    return lines


def render_markdown(results: list, checks: list) -> str:
    lines = ["# Cost-to-serve", ""]
    if len(results) > 1:
        lines += ["| Channel | Deals | Revenue | Loaded cost | Per deal | Per $ ARR | Margin after CTS |",
                  "|---|---:|---:|---:|---:|---:|---:|"]
        for r in results:
            if "error" in r:
                lines.append(f"| {r.get('channel_name', '?')} | ERROR: {r['error']} ||||||")
                continue
            lines.append(f"| {r['channel_name']} | {r['deal_volume']:,.0f} | ${r['gross_revenue']:,.0f} | "
                         f"${r['total_loaded_cost']:,.0f} | ${r['cost_per_deal']:,.0f} | ${r['cost_per_arr_dollar']:.3f} | "
                         f"{r['margin_after_cost_to_serve_pct']:.1f}% |")
        lines.append("")
        lines += ["## Allocation consistency"]
        lines += [f"- {c}" for c in checks] if checks else ["- Consistent across channels."]
        lines.append("")
    for r in results:
        lines += render_one(r)
    return "\n".join(lines)


SAMPLE = {
    "channels": [
        {
            "channel_name": "direct",
            "deal_volume": 120,
            "gross_revenue": 6_000_000,
            "gross_margin_pct": 78,
            "costs": {
                "sdr_attribution": 300_000, "ae_attribution": 1_100_000, "sales_engineer_attribution": 250_000,
                "channel_manager_attribution": 0, "customer_success_attribution": 180_000,
                "support_attribution": 90_000, "marketing_attribution": 400_000, "partner_discount": 0,
                "partner_MDF": 0, "partner_enablement_time": 0, "certification_investment": 0,
                "channel_conflict_overhead": 0, "tooling_attribution": 60_000,
                "overhead_allocation_pct": 15.0, "overhead_allocation_basis": "revenue",
            },
        },
        {
            "channel_name": "partner-led",
            "deal_volume": 80,
            "gross_revenue": 4_000_000,
            "gross_margin_pct": 78,
            "costs": {
                "sdr_attribution": 60_000, "ae_attribution": 240_000, "sales_engineer_attribution": 90_000,
                "channel_manager_attribution": 180_000, "customer_success_attribution": 120_000,
                "support_attribution": 70_000, "marketing_attribution": 50_000, "partner_discount": 600_000,
                "partner_MDF": 80_000, "partner_enablement_time": 0, "certification_investment": 20_000,
                "channel_conflict_overhead": 15_000, "tooling_attribution": 25_000,
                "overhead_allocation_pct": 5.0, "overhead_allocation_basis": "revenue",
            },
        },
    ]
}


def main() -> int:
    ap = argparse.ArgumentParser(description="Fully loaded cost-to-serve per channel")
    ap.add_argument("--input", help="Path to JSON input (one channel or {'channels': [...]})")
    ap.add_argument("--output", choices=["json", "markdown"], default="markdown")
    ap.add_argument("--sample", action="store_true", help="Run with the embedded two-channel sample")
    args = ap.parse_args()

    if args.sample:
        payload = SAMPLE
    elif args.input:
        with open(args.input, encoding="utf-8") as f:
            payload = json.load(f)
    else:
        ap.print_help()
        return 0

    channels = payload.get("channels") if isinstance(payload.get("channels"), list) else [payload]
    results = [compute_cost_to_serve(c) for c in channels]
    checks = consistency_checks(results) if len(results) > 1 else []
    if args.output == "json":
        print(json.dumps({"channels": results, "allocation_consistency": checks}, indent=2))
    else:
        print(render_markdown(results, checks))
    return 0


if __name__ == "__main__":
    sys.exit(main())
