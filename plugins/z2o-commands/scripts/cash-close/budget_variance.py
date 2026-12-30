#!/usr/bin/env python3
"""
budget_variance.py - budget vs actual (and vs prior year) with materiality and favorability.

A line is material when |variance %| >= --threshold-pct OR |variance| >= --threshold-amt.
Revenue above budget is favorable; an expense below budget is favorable. An expense or
revenue line with no budget is UNBUDGETED (material when its amount passes --threshold-amt).
Any line more than --investigate-pct (default 20%) off budget is marked INVESTIGATE.

Input, either:
  A) --input lines.json  {"period": "2026-09", "line_items": [
        {"name": "Team", "type": "expense", "category": "team", "actual": 42000, "budget": 40000,
         "prior_year": 36000}, ...]}
  B) --actuals <eom_cash history summary YYYY-MM.json> --budget budget.json
     budget.json: {"period": "2026-09", "revenue": {"revenue": 80000},
                   "expenses": {"team": 40000, "software": 6000}}
     Actual outflows come in negative from the cash summary and are flipped to positive costs.

Usage:
  python3 budget_variance.py --input lines.json [--threshold-pct 10] [--threshold-amt 5000]
  python3 budget_variance.py --actuals history/2026-09.json --budget budget.json --format json
Stdlib only.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REVENUE_TYPES = {"revenue", "income", "sales"}


def lines_from_actuals(actuals: dict, budget: dict) -> dict:
    cats = actuals.get("by_category", {})
    items = []
    for name, b in budget.get("revenue", {}).items():
        items.append({"name": name, "type": "revenue", "category": name,
                      "actual": cats.get(name, {}).get("in", 0.0), "budget": b})
    for name, b in budget.get("expenses", {}).items():
        items.append({"name": name, "type": "expense", "category": name,
                      "actual": -cats.get(name, {}).get("out", 0.0), "budget": b})
    budgeted = set(budget.get("revenue", {})) | set(budget.get("expenses", {}))
    for name, v in cats.items():
        if name in budgeted:
            continue
        if v.get("in"):
            items.append({"name": name, "type": "revenue", "category": name, "actual": v["in"], "budget": 0})
        if v.get("out"):
            items.append({"name": name, "type": "expense", "category": name, "actual": -v["out"], "budget": 0})
    return {"period": actuals.get("month", budget.get("period", "")), "line_items": items}


def analyze(data: dict, pct: float, amt: float, investigate: float) -> dict:
    rows = []
    for it in data.get("line_items", []):
        typ = str(it.get("type", "expense")).lower()
        actual, budget = float(it.get("actual", 0)), float(it.get("budget", 0))
        py = it.get("prior_year")
        var = actual - budget
        is_rev = typ in REVENUE_TYPES
        if budget == 0:
            var_pct = None
            fav = "UNBUDGETED" if actual else "-"
            material = actual != 0 and abs(actual) >= amt
            flag = "INVESTIGATE" if material else ""
        else:
            var_pct = var / abs(budget) * 100
            fav = ("Favorable" if var > 0 else "Unfavorable") if is_rev else \
                  ("Favorable" if var < 0 else "Unfavorable")
            if var == 0:
                fav = "On budget"
            material = abs(var_pct) >= pct or abs(var) >= amt
            flag = "INVESTIGATE" if abs(var_pct) > investigate else ""
        rows.append({"name": it.get("name", "?"), "type": "revenue" if is_rev else "expense",
                     "category": it.get("category", "other"), "actual": actual, "budget": budget,
                     "variance": var, "variance_pct": var_pct, "favorability": fav, "material": material,
                     "flag": flag, "prior_year": py,
                     "py_variance_pct": ((actual - float(py)) / abs(float(py)) * 100) if py else None})
    rev = [r for r in rows if r["type"] == "revenue"]
    exp = [r for r in rows if r["type"] == "expense"]
    rev_var = sum(r["variance"] for r in rev)
    exp_var = sum(r["variance"] for r in exp)
    return {"period": data.get("period", ""), "thresholds": {"pct": pct, "amount": amt, "investigate_pct": investigate},
            "revenue": {"actual": sum(r["actual"] for r in rev), "budget": sum(r["budget"] for r in rev),
                        "variance": rev_var},
            "expenses": {"actual": sum(r["actual"] for r in exp), "budget": sum(r["budget"] for r in exp),
                         "variance": exp_var},
            "net_impact": rev_var - exp_var, "lines": rows}


def fm(v) -> str:
    return "-" if v is None else f"{v:,.0f}"


def render(res: dict) -> str:
    t = res["thresholds"]
    L = [f"# Budget variance {res['period']}\n",
         f"Materiality: {t['pct']:g}% or {t['amount']:,.0f}; investigate above {t['investigate_pct']:g}%.\n",
         "| | Actual | Budget | Variance |", "|---|---:|---:|---:|"]
    for k in ("revenue", "expenses"):
        L.append(f"| {k.title()} | {fm(res[k]['actual'])} | {fm(res[k]['budget'])} | {res[k]['variance']:+,.0f} |")
    L.append(f"\nNet impact on profit vs budget: **{res['net_impact']:+,.0f}**\n")
    L.append("| Line | Type | Actual | Budget | Variance | % | vs prior year | Assessment | Material | Flag |")
    L.append("|---|---|---:|---:|---:|---:|---:|---|---|---|")
    for r in sorted(res["lines"], key=lambda r: -abs(r["variance"])):
        pct = "-" if r["variance_pct"] is None else f"{r['variance_pct']:+.1f}%"
        py = "-" if r["py_variance_pct"] is None else f"{r['py_variance_pct']:+.1f}%"
        L.append(f"| {r['name']} | {r['type']} | {fm(r['actual'])} | {fm(r['budget'])} | {r['variance']:+,.0f} | "
                 f"{pct} | {py} | {r['favorability']} | {'yes' if r['material'] else ''} | {r['flag']} |")
    L.append("\nExplain every material line in the report's why-paragraph; an unexplained INVESTIGATE "
             "line blocks the close.")
    return "\n".join(L)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--input", help="line_items JSON")
    p.add_argument("--actuals", help="eom_cash history summary JSON for the month")
    p.add_argument("--budget", help="budget JSON (with --actuals)")
    p.add_argument("--threshold-pct", type=float, default=10.0)
    p.add_argument("--threshold-amt", type=float, default=5000.0)
    p.add_argument("--investigate-pct", type=float, default=20.0)
    p.add_argument("--format", choices=["md", "json"], default="md")
    p.add_argument("--output")
    a = p.parse_args(argv)
    try:
        if a.input:
            data = json.loads(Path(a.input).read_text())
        elif a.actuals and a.budget:
            data = lines_from_actuals(json.loads(Path(a.actuals).read_text()),
                                      json.loads(Path(a.budget).read_text()))
        else:
            p.error("give --input, or --actuals with --budget")
        if not data.get("line_items"):
            raise ValueError("no line_items")
        res = analyze(data, a.threshold_pct, a.threshold_amt, a.investigate_pct)
    except (OSError, ValueError, TypeError, AttributeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    out = json.dumps(res, indent=2) if a.format == "json" else render(res)
    if a.output:
        Path(a.output).write_text(out)
    else:
        print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
