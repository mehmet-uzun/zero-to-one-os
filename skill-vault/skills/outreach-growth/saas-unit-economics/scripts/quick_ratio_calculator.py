#!/usr/bin/env python3
"""SaaS quick ratio: growth efficiency of the MRR base. Python 3 standard library only.

Quick ratio = (new MRR + expansion MRR) / (churned MRR + contraction MRR)

  < 1   CRITICAL   losing revenue faster than gaining it
  1-2   WATCH      marginal growth
  2-4   HEALTHY    efficient growth
  > 4   EXCELLENT  strong, efficient growth

Usage:
  python3 quick_ratio_calculator.py --new-mrr 10000 --expansion 2000 --churned 3000 --contraction 500
  python3 quick_ratio_calculator.py --new-mrr 10000 --churned 3000 --json
"""

import argparse
import json
import sys


def calculate_quick_ratio(new_mrr, expansion_mrr, churned_mrr, contraction_mrr):
    growth = new_mrr + expansion_mrr
    lost = churned_mrr + contraction_mrr

    if lost == 0:
        ratio = None
        display = "inf" if growth > 0 else "0"
        status = "EXCELLENT" if growth > 0 else "WATCH"
        interpretation = ("No MRR lost this period; confirm the period is long enough to show churn."
                          if growth > 0 else "No MRR movement in either direction.")
    else:
        ratio = growth / lost
        display = f"{ratio:.2f}"
        if ratio >= 4:
            status, interpretation = "EXCELLENT", "Gaining MRR at least 4x faster than losing it."
        elif ratio >= 2:
            status, interpretation = "HEALTHY", "Gaining MRR 2-4x faster than losing it."
        elif ratio >= 1:
            status, interpretation = "WATCH", "Barely gaining more than losing; growth is fragile."
        else:
            status, interpretation = "CRITICAL", "Losing MRR faster than gaining it; growth is not sustainable."

    def share(part, whole):
        return round(part / whole * 100, 1) if whole > 0 else 0.0

    return {
        "quick_ratio": round(ratio, 3) if ratio is not None else None,
        "quick_ratio_display": display,
        "status": status,
        "interpretation": interpretation,
        "components": {
            "growth_mrr": round(growth, 2),
            "lost_mrr": round(lost, 2),
            "new_mrr": round(new_mrr, 2),
            "expansion_mrr": round(expansion_mrr, 2),
            "churned_mrr": round(churned_mrr, 2),
            "contraction_mrr": round(contraction_mrr, 2),
            "net_new_mrr": round(growth - lost, 2),
        },
        "breakdown_pct": {
            "new_of_growth": share(new_mrr, growth),
            "expansion_of_growth": share(expansion_mrr, growth),
            "churn_of_loss": share(churned_mrr, lost),
            "contraction_of_loss": share(contraction_mrr, lost),
        },
    }


def format_report(r):
    c, b = r["components"], r["breakdown_pct"]
    return "\n".join([
        "=" * 64,
        "QUICK RATIO",
        "=" * 64,
        f"Quick ratio: {r['quick_ratio_display']}   Status: {r['status']}",
        r["interpretation"],
        "",
        f"Growth MRR (new + expansion):       ${c['growth_mrr']:,.2f}",
        f"  new {b['new_of_growth']}%  |  expansion {b['expansion_of_growth']}%",
        f"Lost MRR (churn + contraction):     ${c['lost_mrr']:,.2f}",
        f"  churn {b['churn_of_loss']}%  |  contraction {b['contraction_of_loss']}%",
        f"Net new MRR:                        ${c['net_new_mrr']:,.2f}",
        "",
        "Bands: <1 CRITICAL | 1-2 WATCH | 2-4 HEALTHY | >4 EXCELLENT",
        "=" * 64,
    ])


def main():
    p = argparse.ArgumentParser(description="SaaS quick ratio (growth efficiency)")
    p.add_argument("--new-mrr", type=float, required=True, help="MRR from new customers")
    p.add_argument("--expansion", type=float, default=0, help="Expansion MRR (default 0)")
    p.add_argument("--churned", type=float, required=True, help="MRR lost to churned customers")
    p.add_argument("--contraction", type=float, default=0, help="MRR lost to downgrades (default 0)")
    p.add_argument("--json", action="store_true", help="JSON output")
    a = p.parse_args()
    r = calculate_quick_ratio(a.new_mrr, a.expansion, a.churned, a.contraction)
    print(json.dumps(r, indent=2) if a.json else format_report(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
