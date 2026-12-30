#!/usr/bin/env python3
"""What-if simulator for unit economics. Python 3 standard library only.

Rolls MRR forward month by month from a gross growth rate (new + expansion,
as % of MRR) and a revenue churn rate, and reports revenue, gross profit,
S&M spend and contribution after S&M. This is a scenario tool for "what if
churn drops to X" questions, not a pipeline-based revenue forecast.

If --cac and --arpa are given, it also checks whether the growth assumption is
funded: S&M spend / CAC = implied new customers, x ARPA = implied new MRR.
An assumed gross new MRR far above the implied figure is flagged.

Usage:
  python3 unit_economics_simulator.py --mrr 50000 --growth 10 --churn 3
  python3 unit_economics_simulator.py --mrr 50000 --growth 10 --churn 3 --cac 2000 --arpa 400 --json
"""

import argparse
import json
import sys

FUNDING_GAP_TOLERANCE = 1.25


def _pct(v):
    return v / 100.0 if v > 1 else v


def simulate(mrr, monthly_growth_pct, monthly_churn_pct, gross_margin=0.70, sm_spend_pct=0.30,
             months=12, cac=None, arpa=None):
    g, c = monthly_growth_pct / 100.0, monthly_churn_pct / 100.0
    rows, warnings = [], []
    current = mrr
    for month in range(1, months + 1):
        revenue = current
        gross_profit = revenue * gross_margin
        sm_spend = revenue * sm_spend_pct
        row = {
            "month": month,
            "mrr": round(current, 2),
            "arr_run_rate": round(current * 12, 2),
            "gross_profit": round(gross_profit, 2),
            "sm_spend": round(sm_spend, 2),
            "contribution_after_sm": round(gross_profit - sm_spend, 2),
            "assumed_gross_new_mrr": round(current * g, 2),
        }
        if cac and arpa:
            implied_customers = sm_spend / cac
            implied_new_mrr = implied_customers * arpa
            row["implied_new_customers"] = round(implied_customers, 1)
            row["implied_new_mrr_from_sm"] = round(implied_new_mrr, 2)
            if implied_new_mrr > 0 and current * g > implied_new_mrr * FUNDING_GAP_TOLERANCE and month == 1:
                warnings.append(
                    f"Month 1 assumes ${current * g:,.0f} of new + expansion MRR, but S&M spend at this CAC buys "
                    f"only ${implied_new_mrr:,.0f} of new MRR. Unless expansion covers the gap, the growth "
                    "rate is not funded; lower it or raise spend.")
        rows.append(row)
        current = current * (1 + g - c)

    total_rev = sum(r["mrr"] for r in rows)
    summary = {
        "starting_mrr": mrr,
        "ending_mrr": rows[-1]["mrr"],
        "ending_arr_run_rate": rows[-1]["arr_run_rate"],
        "mrr_change_pct": round((rows[-1]["mrr"] - mrr) / mrr * 100, 2) if mrr else None,
        "net_monthly_growth_pct": round(monthly_growth_pct - monthly_churn_pct, 2),
        "total_revenue": round(total_rev, 2),
        "total_gross_profit": round(sum(r["gross_profit"] for r in rows), 2),
        "total_sm_spend": round(sum(r["sm_spend"] for r in rows), 2),
        "total_contribution_after_sm": round(sum(r["contribution_after_sm"] for r in rows), 2),
    }
    return {
        "inputs": {"starting_mrr": mrr, "monthly_growth_pct": monthly_growth_pct,
                   "monthly_churn_pct": monthly_churn_pct, "gross_margin": gross_margin,
                   "sm_spend_pct": sm_spend_pct, "months": months, "cac": cac, "arpa": arpa},
        "projections": rows,
        "summary": summary,
        "warnings": warnings,
        "note": "Contribution after S&M excludes R&D and G&A; it is not net profit.",
    }


def format_report(r):
    i, s = r["inputs"], r["summary"]
    lines = [
        "=" * 72,
        f"UNIT ECONOMICS WHAT-IF ({i['months']} months)",
        "=" * 72,
        f"Start MRR ${i['starting_mrr']:,.0f} | gross growth {i['monthly_growth_pct']}%/mo | "
        f"churn {i['monthly_churn_pct']}%/mo | GM {i['gross_margin']:.0%} | S&M {i['sm_spend_pct']:.0%} of revenue",
        "",
        f"{'Month':<7}{'MRR':>14}{'ARR run rate':>16}{'Gross profit':>15}{'Contrib. after S&M':>20}",
        "-" * 72,
    ]
    rows = r["projections"]
    shown = rows if len(rows) <= 6 else rows[:3] + [None] + rows[-3:]
    for p in shown:
        if p is None:
            lines.append("  ...")
            continue
        lines.append(f"{p['month']:<7}{p['mrr']:>14,.0f}{p['arr_run_rate']:>16,.0f}"
                     f"{p['gross_profit']:>15,.0f}{p['contribution_after_sm']:>20,.0f}")
    lines += [
        "",
        f"Ending MRR ${s['ending_mrr']:,.0f} ({s['mrr_change_pct']:+.1f}%), ending ARR run rate ${s['ending_arr_run_rate']:,.0f}",
        f"Total revenue ${s['total_revenue']:,.0f} | gross profit ${s['total_gross_profit']:,.0f} | "
        f"S&M ${s['total_sm_spend']:,.0f} | contribution after S&M ${s['total_contribution_after_sm']:,.0f}",
        r["note"],
    ]
    for w in r["warnings"]:
        lines.append(f"WARNING: {w}")
    lines.append("=" * 72)
    return "\n".join(lines)


def main():
    p = argparse.ArgumentParser(description="Unit economics what-if simulator")
    p.add_argument("--mrr", type=float, required=True, help="Starting MRR")
    p.add_argument("--growth", type=float, required=True, help="Gross new + expansion MRR, %% of MRR per month")
    p.add_argument("--churn", type=float, required=True, help="Revenue churn, %% of MRR per month")
    p.add_argument("--gross-margin", type=float, default=70, help="Gross margin %% (default 70)")
    p.add_argument("--sm-spend", type=float, default=30, help="S&M spend as %% of revenue (default 30)")
    p.add_argument("--months", type=int, default=12, help="Months to project (default 12)")
    p.add_argument("--cac", type=float, help="Fully loaded CAC, enables the funding check")
    p.add_argument("--arpa", type=float, help="ARPA of new customers per month, enables the funding check")
    p.add_argument("--json", action="store_true", help="JSON output")
    a = p.parse_args()
    if a.months < 1 or a.mrr <= 0:
        p.error("--months must be >= 1 and --mrr > 0")
    r = simulate(a.mrr, a.growth, a.churn, _pct(a.gross_margin), _pct(a.sm_spend), a.months, a.cac, a.arpa)
    print(json.dumps(r, indent=2) if a.json else format_report(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
