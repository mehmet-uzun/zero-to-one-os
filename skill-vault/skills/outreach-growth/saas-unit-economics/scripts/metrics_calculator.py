#!/usr/bin/env python3
"""SaaS metrics calculator. Python 3 standard library only.

Computes ARR, ARPA, MoM growth, logo and revenue churn, CAC, LTV, LTV:CAC,
CAC payback, NRR and GRR (monthly and annualized), Rule of 40 and burn
multiple from one month of actuals. Labels each metric HEALTHY / WATCH /
CRITICAL against segment and stage thresholds (references/benchmarks.md) and
returns the LTV:CAC x payback decision (STOP / CAUTION / OPTIMIZE / SCALE /
AGGRESSIVE-SCALE).

Usage:
  python3 metrics_calculator.py --mrr 48000 --mrr-last 42000 --customers 160 \
      --churned 4 --new-customers 22 --sm-spend 18000 --gross-margin 72 \
      --segment smb
  python3 metrics_calculator.py --sample --json
  python3 metrics_calculator.py                # interactive prompts

Percent inputs accept 72 or 0.72. Missing inputs are listed, never invented;
every default that is applied is listed under "assumptions".
"""

import argparse
import json
import sys

DEFAULT_GROSS_MARGIN = 0.70
LIFETIME_WARN_MONTHS = 60

CHURN_THRESHOLDS = {  # monthly %, (healthy_below, critical_above)
    "enterprise": (1.0, 3.0),
    "mid-market": (2.0, 5.0),
    "smb": (4.0, 8.0),
    "consumer": (5.0, 10.0),
}
GRR_TARGET = {"enterprise": 95.0, "mid-market": 90.0, "smb": 85.0, "consumer": 85.0}
GROWTH_THRESHOLDS = {  # MoM %, (critical_below, healthy_from)
    "early": (5.0, 10.0),
    "growth": (3.0, 7.0),
    "scale": (1.0, 3.0),
}
DECISIONS = ["STOP", "CAUTION", "OPTIMIZE", "SCALE", "AGGRESSIVE-SCALE"]


def _pct(v):
    if v is None:
        return None
    return v / 100.0 if v > 1 else v


def stage_from_arr(arr):
    if arr is None:
        return None
    if arr < 1_000_000:
        return "early"
    if arr < 10_000_000:
        return "growth"
    return "scale"


def calculate(mrr=None, mrr_last=None, customers=None, churned=None, new_customers=None,
              sm_spend=None, gross_margin=None, expansion_mrr=None, churned_mrr=None,
              contraction_mrr=None, profit_margin=None, yoy_growth=None, net_burn=None,
              segment=None, stage=None):
    r, missing, assumptions, warnings = {}, [], [], []

    gm = _pct(gross_margin)
    if gm is None:
        gm = DEFAULT_GROSS_MARGIN
        assumptions.append(f"Gross margin not provided; assumed {DEFAULT_GROSS_MARGIN:.0%}.")
    r["Gross_Margin_Pct"] = round(gm * 100, 2)

    # Revenue
    if mrr is not None:
        r["MRR"] = round(mrr, 2)
        r["ARR"] = round(mrr * 12, 2)
    else:
        missing.append("MRR/ARR: need current MRR")

    arpa = None
    if mrr is not None and customers:
        arpa = mrr / customers
        r["ARPA"] = round(arpa, 2)
    else:
        missing.append("ARPA: need MRR and active customer count")

    if mrr is not None and mrr_last:
        r["MoM_Growth_Pct"] = round((mrr - mrr_last) / mrr_last * 100, 2)
    else:
        missing.append("MoM growth: need last month MRR")

    # Logo churn on start-of-month customers
    churn_dec = None
    if churned is not None and customers:
        if new_customers is not None:
            start = customers - new_customers + churned
        else:
            start = customers
            assumptions.append("New-customer count missing; churn uses end-of-month customers as denominator.")
        if start > 0:
            churn_dec = churned / start
            r["Customers_Start"] = start
            r["Logo_Churn_Pct"] = round(churn_dec * 100, 2)
    else:
        missing.append("Logo churn: need churned and active customers")

    if mrr_last and (churned_mrr is not None or contraction_mrr is not None):
        lost = (churned_mrr or 0) + (contraction_mrr or 0)
        r["Revenue_Churn_Pct"] = round(lost / mrr_last * 100, 2)

    # CAC
    cac = None
    if sm_spend is not None and new_customers:
        cac = sm_spend / new_customers
        r["CAC"] = round(cac, 2)
    else:
        missing.append("CAC: need fully loaded S&M spend and new customers")

    # LTV
    ltv = None
    if arpa and churn_dec:
        ltv = arpa * gm / churn_dec
        r["LTV"] = round(ltv, 2)
        lifetime = 1 / churn_dec
        r["Implied_Lifetime_Months"] = round(lifetime, 1)
        if lifetime > LIFETIME_WARN_MONTHS:
            warnings.append(
                f"Implied lifetime {lifetime:.0f} months exceeds {LIFETIME_WARN_MONTHS}; LTV is likely "
                "inflated. Cap the lifetime or use observed cohort LTV (cohort_channel_analyzer.py).")
    elif arpa and churn_dec == 0:
        missing.append("LTV: zero observed churn this month; use cohort LTV or cap the lifetime")
    else:
        missing.append("LTV: need ARPA and churn")

    if ltv is not None and cac:
        r["LTV_CAC"] = round(ltv / cac, 2)
    else:
        missing.append("LTV:CAC: need LTV and CAC")

    if cac and arpa and gm > 0:
        r["Payback_Months"] = round(cac / (arpa * gm), 1)
    elif cac and arpa:
        warnings.append("Gross margin is 0 or negative: CAC is never paid back.")
    else:
        missing.append("CAC payback: need CAC and ARPA")

    # NRR / GRR (monthly movement, annualized for benchmarking)
    if mrr_last and any(v is not None for v in (expansion_mrr, churned_mrr, contraction_mrr)):
        e, c, k = expansion_mrr or 0, churned_mrr or 0, contraction_mrr or 0
        nrr_m = (mrr_last + e - c - k) / mrr_last
        grr_m = (mrr_last - c - k) / mrr_last
        r["NRR_Monthly_Pct"] = round(nrr_m * 100, 2)
        r["NRR_Annualized_Pct"] = round(max(nrr_m, 0) ** 12 * 100, 2)
        r["GRR_Monthly_Pct"] = round(grr_m * 100, 2)
        r["GRR_Annualized_Pct"] = round(max(grr_m, 0) ** 12 * 100, 2)
        assumptions.append("NRR/GRR annualized from one month; prefer trailing-12-month cohort NRR when available.")
        if expansion_mrr is None:
            missing.append("Expansion MRR not provided; NRR equals GRR")
    elif churn_dec is not None:
        r["GRR_Est_Annualized_Pct"] = round((1 - churn_dec) ** 12 * 100, 2)
        missing.append("NRR: provide expansion, churned and contraction MRR (estimate uses logo churn only)")

    # Rule of 40
    if profit_margin is not None:
        if yoy_growth is not None:
            growth = yoy_growth
        elif r.get("MoM_Growth_Pct") is not None:
            growth = ((1 + r["MoM_Growth_Pct"] / 100) ** 12 - 1) * 100
            assumptions.append("Rule of 40 uses MoM growth compounded to a year; pass --yoy-growth for actuals.")
        else:
            growth = None
        if growth is not None:
            r["Rule_of_40"] = round(growth + profit_margin, 1)

    # Burn multiple (monthly net burn / monthly net new ARR)
    if net_burn is not None and mrr is not None and mrr_last is not None:
        net_new_arr = (mrr - mrr_last) * 12
        if net_new_arr > 0:
            r["Burn_Multiple"] = round(net_burn / net_new_arr, 2)
        else:
            r["Burn_Multiple"] = None
            warnings.append("Burn multiple undefined: net new ARR is zero or negative while burning cash.")

    seg = (segment or "").lower() or None
    stg = (stage or "").lower() or stage_from_arr(r.get("ARR"))
    if segment is None:
        assumptions.append("Segment not given; churn and GRR thresholds use SMB. Confirm the segment before scoring.")
        seg = "smb"
    r["_segment"], r["_stage"] = seg, stg
    r["_status"] = score(r, seg, stg)
    r["_decision"] = decision(r.get("LTV_CAC"), r.get("Payback_Months"))
    r["_missing"], r["_assumptions"], r["_warnings"] = missing, assumptions, warnings
    return r


def _band(value, healthy, critical, higher_is_better=True):
    if higher_is_better:
        if value >= healthy:
            return "HEALTHY"
        return "CRITICAL" if value < critical else "WATCH"
    if value < healthy:
        return "HEALTHY"
    return "CRITICAL" if value > critical else "WATCH"


def score(r, seg, stg):
    s = {}
    hb, ca = CHURN_THRESHOLDS.get(seg, CHURN_THRESHOLDS["smb"])
    for key in ("Logo_Churn_Pct", "Revenue_Churn_Pct"):
        if r.get(key) is not None:
            s[key] = _band(r[key], hb, ca, higher_is_better=False)
    if r.get("MoM_Growth_Pct") is not None and stg in GROWTH_THRESHOLDS:
        crit, healthy = GROWTH_THRESHOLDS[stg]
        s["MoM_Growth_Pct"] = _band(r["MoM_Growth_Pct"], healthy, crit)
    v = r.get("LTV_CAC")
    if v is not None:
        s["LTV_CAC"] = "CRITICAL" if v < 1 else "WATCH" if v < 3 else "HEALTHY" if v <= 8 else "WATCH"
    v = r.get("Payback_Months")
    if v is not None:
        s["Payback_Months"] = "HEALTHY" if v <= 18 else "WATCH" if v <= 24 else "CRITICAL"
    for key in ("NRR_Annualized_Pct",):
        if r.get(key) is not None:
            s[key] = _band(r[key], 100, 80)
    target = GRR_TARGET.get(seg, 85.0)
    for key in ("GRR_Annualized_Pct", "GRR_Est_Annualized_Pct"):
        if r.get(key) is not None:
            s[key] = _band(r[key], target, target - 10)
    s["Gross_Margin_Pct"] = _band(r["Gross_Margin_Pct"], 65, 50)
    v = r.get("Rule_of_40")
    if v is not None:
        if r.get("ARR") is not None and r["ARR"] < 5_000_000:
            s["Rule_of_40"] = "N/A (below ~5M ARR, growth dominates)"
        else:
            s["Rule_of_40"] = _band(v, 40, 20)
    if "Burn_Multiple" in r:
        v = r["Burn_Multiple"]
        s["Burn_Multiple"] = "CRITICAL" if v is None else ("HEALTHY" if v <= 1.5 else "WATCH" if v <= 2 else "CRITICAL")
    return s


def decision(ltv_cac, payback):
    """More conservative of the ratio row and the payback row."""
    if ltv_cac is None:
        return None
    if ltv_cac < 1:
        ratio = 0
    elif ltv_cac < 2:
        ratio = 1
    elif ltv_cac < 3:
        ratio = 2
    elif ltv_cac <= 5:
        ratio = 3
    else:
        ratio = 4
    if payback is None:
        return DECISIONS[ratio] + " (payback unknown)"
    pay = 4 if payback < 6 else 3 if payback < 12 else 2 if payback <= 18 else 1
    return DECISIONS[min(ratio, pay)]


LABELS = [
    ("MRR", "Monthly recurring revenue", "$"),
    ("ARR", "Annual recurring revenue (run rate)", "$"),
    ("ARPA", "Average revenue per account / month", "$"),
    ("MoM_Growth_Pct", "MoM MRR growth", "%"),
    ("Customers_Start", "Customers at start of month", ""),
    ("Logo_Churn_Pct", "Monthly logo churn", "%"),
    ("Revenue_Churn_Pct", "Monthly revenue churn (churn + contraction)", "%"),
    ("CAC", "Customer acquisition cost", "$"),
    ("LTV", "Lifetime value (gross margin based)", "$"),
    ("Implied_Lifetime_Months", "Implied lifetime", " months"),
    ("LTV_CAC", "LTV:CAC", ":1"),
    ("Payback_Months", "CAC payback", " months"),
    ("NRR_Monthly_Pct", "NRR (this month)", "%"),
    ("NRR_Annualized_Pct", "NRR annualized", "%"),
    ("GRR_Monthly_Pct", "GRR (this month)", "%"),
    ("GRR_Annualized_Pct", "GRR annualized", "%"),
    ("GRR_Est_Annualized_Pct", "GRR estimate from logo churn", "%"),
    ("Gross_Margin_Pct", "Gross margin", "%"),
    ("Rule_of_40", "Rule of 40 score", ""),
    ("Burn_Multiple", "Burn multiple", "x"),
]


def report(r):
    lines = ["=" * 72, "  SAAS METRICS", f"  segment: {r['_segment']}   stage: {r['_stage'] or 'unknown'}", "=" * 72]
    for key, label, unit in LABELS:
        if key not in r or r[key] is None:
            continue
        val = r[key]
        if unit == "$":
            txt = f"${val:,.2f}"
        elif unit == "%":
            txt = f"{val}%"
        elif unit == ":1":
            txt = f"{val}:1"
        else:
            txt = f"{val}{unit}"
        status = r["_status"].get(key, "")
        lines.append(f"  {label:<46} {txt:>14}  {status}")
    if r["_decision"]:
        lines += ["", f"  LTV:CAC x payback decision: {r['_decision']}"]
    for title, key in (("Missing", "_missing"), ("Assumptions", "_assumptions"), ("Warnings", "_warnings")):
        if r[key]:
            lines += ["", f"  {title}:"] + [f"    - {m}" for m in r[key]]
    lines.append("=" * 72)
    return "\n".join(lines)


SAMPLE = dict(mrr=22000, mrr_last=23500, customers=80, churned=9, new_customers=6,
              sm_spend=15000, gross_margin=65, segment="smb")


def _ask(prompt):
    while True:
        v = input(f"  {prompt}: ").strip()
        if not v:
            return None
        try:
            return float(v)
        except ValueError:
            print("    Enter a number, or press Enter to skip.")


def main():
    p = argparse.ArgumentParser(description="SaaS metrics calculator (stdlib only)")
    p.add_argument("--mrr", type=float, help="Current MRR")
    p.add_argument("--mrr-last", type=float, help="MRR last month")
    p.add_argument("--customers", type=int, help="Active customers at end of month")
    p.add_argument("--churned", type=int, help="Customers churned this month")
    p.add_argument("--new-customers", type=int, help="New customers this month")
    p.add_argument("--sm-spend", type=float, help="Fully loaded sales and marketing spend this month")
    p.add_argument("--gross-margin", type=float, help="Gross margin %% (default 70, flagged as assumption)")
    p.add_argument("--expansion-mrr", type=float, help="Expansion MRR this month")
    p.add_argument("--churned-mrr", type=float, help="MRR lost to churned customers")
    p.add_argument("--contraction-mrr", type=float, help="MRR lost to downgrades")
    p.add_argument("--profit-margin", type=float, help="Profit margin %% (EBITDA or FCF) for Rule of 40")
    p.add_argument("--yoy-growth", type=float, help="Actual YoY revenue growth %% for Rule of 40")
    p.add_argument("--net-burn", type=float, help="Monthly net cash burn for burn multiple")
    p.add_argument("--segment", choices=sorted(CHURN_THRESHOLDS), help="Market segment for thresholds")
    p.add_argument("--stage", choices=sorted(GROWTH_THRESHOLDS), help="Stage (default: from ARR)")
    p.add_argument("--sample", action="store_true", help="Run the built-in sample")
    p.add_argument("--json", action="store_true", help="JSON output")
    a = p.parse_args()

    if a.sample:
        inputs = dict(SAMPLE)
    elif a.mrr is not None:
        inputs = dict(mrr=a.mrr, mrr_last=a.mrr_last, customers=a.customers, churned=a.churned,
                      new_customers=a.new_customers, sm_spend=a.sm_spend, gross_margin=a.gross_margin,
                      expansion_mrr=a.expansion_mrr, churned_mrr=a.churned_mrr,
                      contraction_mrr=a.contraction_mrr, profit_margin=a.profit_margin,
                      yoy_growth=a.yoy_growth, net_burn=a.net_burn, segment=a.segment, stage=a.stage)
    elif sys.stdin.isatty():
        print("\nSaaS metrics calculator (Enter skips a field)\n")
        inputs = dict(mrr=_ask("Current MRR"), mrr_last=_ask("MRR last month"),
                      customers=_ask("Active customers (end of month)"), churned=_ask("Customers churned"),
                      new_customers=_ask("New customers"), sm_spend=_ask("S&M spend this month"),
                      gross_margin=_ask("Gross margin %"), expansion_mrr=_ask("Expansion MRR"),
                      churned_mrr=_ask("Churned MRR"), contraction_mrr=_ask("Contraction MRR"),
                      profit_margin=_ask("Profit margin % (optional)"))
        if inputs["mrr"] is None:
            print("MRR is required.")
            return 2
    else:
        p.print_help()
        return 0

    result = calculate(**inputs)
    print(json.dumps(result, indent=2) if a.json else report(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
