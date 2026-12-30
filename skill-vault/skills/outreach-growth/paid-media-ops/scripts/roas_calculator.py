#!/usr/bin/env python3
"""Margin-aware paid-media calculator (stdlib only).

Platform-reported ROAS ignores margin. This tool reports ROAS, break-even ROAS,
margin-adjusted return, CPA, CPL, CVR, CTR, CPC and CPM, and states every
undefined ratio instead of hiding a division by zero.

Usage:
  python3 roas_calculator.py --spend 5000 --revenue 18000 --conversions 120 --clicks 2400 --margin-pct 40
  python3 roas_calculator.py --file campaign.json --json
  python3 roas_calculator.py --demo

--margin-pct is gross (or contribution) margin in percent, 0-100.
Revenue must be the figure you want to judge (platform-attributed or blended);
say which one in your report, this tool does not know.
Exit code 0 on success, 2 on invalid input.
"""
import argparse
import json
import sys

FIELDS = ("spend", "revenue", "conversions", "leads", "margin_pct", "impressions", "clicks")
SCENARIOS = (("downside", 0.8), ("base", 1.0), ("upside", 1.2))


def _num(data, key):
    value = data.get(key, 0) or 0
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("%s must be a number" % key)
    if value != value or value in (float("inf"), float("-inf")):
        raise ValueError("%s must be finite" % key)
    if value < 0:
        raise ValueError("%s must not be negative" % key)
    return float(value)


def _ratio(numerator, denominator, denominator_name, digits=2):
    if denominator <= 0:
        return {"value": None, "reason": "undefined: %s is 0" % denominator_name}
    return {"value": round(numerator / denominator, digits)}


def calculate(data, revenue_multipliers=SCENARIOS):
    v = {k: _num(data, k) for k in FIELDS}
    if v["margin_pct"] > 100:
        raise ValueError("margin_pct must be between 0 and 100")
    spend, revenue, margin = v["spend"], v["revenue"], v["margin_pct"]
    out = {"inputs": v, "metrics": {}, "scenarios": [], "notes": []}
    m = out["metrics"]

    m["roas"] = _ratio(revenue, spend, "spend", 2)
    m["cpa"] = _ratio(spend, v["conversions"], "conversions", 2)
    m["cpl"] = _ratio(spend, v["leads"], "leads", 2)
    m["cvr_pct"] = _ratio(v["conversions"] * 100, v["clicks"], "clicks", 2)
    m["ctr_pct"] = _ratio(v["clicks"] * 100, v["impressions"], "impressions", 2)
    m["cpc"] = _ratio(spend, v["clicks"], "clicks", 2)
    m["cpm"] = _ratio(spend * 1000, v["impressions"], "impressions", 2)
    m["lead_to_conversion_pct"] = _ratio(v["conversions"] * 100, v["leads"], "leads", 1)
    m["revenue_per_conversion"] = _ratio(revenue, v["conversions"], "conversions", 2)

    if margin > 0:
        rate = margin / 100.0
        m["break_even_roas"] = {"value": round(1.0 / rate, 2), "formula": "1 / margin_rate"}
        if m["cpa"]["value"] is not None and m["revenue_per_conversion"]["value"] is not None:
            m["break_even_cpa"] = {
                "value": round(m["revenue_per_conversion"]["value"] * rate, 2),
                "formula": "revenue_per_conversion * margin_rate",
            }
        m["margin_adjusted_return"] = _ratio(revenue * rate, spend, "spend", 2)
        profit = revenue * rate - spend
        m["contribution_after_ads"] = {"value": round(profit, 2), "formula": "revenue * margin_rate - spend"}
        if spend > 0:
            be = 1.0 / rate
            roas = revenue / spend
            m["profitability"] = {
                "above_break_even": roas >= be,
                "roas_gap": round(roas - be, 2),
            }
            for name, mult in revenue_multipliers:
                scen_profit = revenue * mult * rate - spend
                out["scenarios"].append({
                    "case": name,
                    "revenue_multiplier": mult,
                    "contribution_after_ads": round(scen_profit, 2),
                    "above_break_even": (revenue * mult / spend) >= be,
                })
    else:
        out["notes"].append("No margin given: break-even and profit are not calculated. Pass --margin-pct.")

    out["notes"].extend(_notes(m, v))
    return out


def _notes(m, v):
    notes = []
    prof = m.get("profitability")
    if prof is not None:
        if not prof["above_break_even"]:
            notes.append(
                "Below break-even in this window. Before acting, check conversion lag, tracking health and "
                "attribution window; a short window can understate return."
            )
        else:
            notes.append(
                "Above break-even in this window. Scaling decisions need marginal evidence (see budget mode), "
                "not this average alone."
            )
    if v["conversions"] and v["conversions"] < 30:
        notes.append("Fewer than 30 conversions: treat ratios as directional, not decision-grade.")
    if v["revenue"] == 0 and v["spend"] > 0:
        notes.append("Revenue is 0 with spend: this can mean broken tracking or immature data, not only a bad campaign.")
    return notes


DEMO = {"spend": 8500, "revenue": 34200, "conversions": 142, "leads": 680,
        "margin_pct": 35, "impressions": 185000, "clicks": 3700}


def _render(result):
    inp, m = result["inputs"], result["metrics"]
    lines = ["PAID MEDIA CALCULATION", "-" * 54]
    for k in FIELDS:
        if inp[k]:
            lines.append("  %-14s %s" % (k, inp[k]))
    lines.append("")
    for name, item in m.items():
        if item.get("value") is None and "reason" in item:
            lines.append("  %-26s n/a  (%s)" % (name, item["reason"]))
        elif "value" in item:
            lines.append("  %-26s %s" % (name, item["value"]))
        elif "above_break_even" in item:
            lines.append("  %-26s above_break_even=%s gap=%s" % (name, item["above_break_even"], item["roas_gap"]))
    if result["scenarios"]:
        lines.append("")
        lines.append("  Scenarios (revenue multiplier, contribution after ads):")
        for s in result["scenarios"]:
            lines.append("    %-9s x%-4s %10s  above_break_even=%s" % (
                s["case"], s["revenue_multiplier"], s["contribution_after_ads"], s["above_break_even"]))
    if result["notes"]:
        lines.append("")
        lines.extend("  - " + n for n in result["notes"])
    return "\n".join(lines)


def main(argv=None):
    p = argparse.ArgumentParser(description="Margin-aware paid-media calculator.")
    p.add_argument("--spend", type=float)
    p.add_argument("--revenue", type=float, default=0)
    p.add_argument("--conversions", type=float, default=0)
    p.add_argument("--leads", type=float, default=0)
    p.add_argument("--margin-pct", type=float, default=0, help="gross margin in percent, 0-100")
    p.add_argument("--impressions", type=float, default=0)
    p.add_argument("--clicks", type=float, default=0)
    p.add_argument("--file", help="JSON file with the same fields (margin_pct instead of margin-pct)")
    p.add_argument("--json", action="store_true")
    p.add_argument("--demo", action="store_true")
    a = p.parse_args(argv)
    try:
        if a.file:
            with open(a.file, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            if not isinstance(data, dict):
                raise ValueError("file must contain a JSON object")
        elif a.demo:
            data = DEMO
        elif a.spend is not None:
            data = {"spend": a.spend, "revenue": a.revenue, "conversions": a.conversions, "leads": a.leads,
                    "margin_pct": a.margin_pct, "impressions": a.impressions, "clicks": a.clicks}
        else:
            p.error("give --spend, --file or --demo")
        result = calculate(data)
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2) if a.json else _render(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
