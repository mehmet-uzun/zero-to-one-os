#!/usr/bin/env python3
"""
cash_projector.py - 6-7 month cash projection with intramonth lows, floor checks and runway triggers.

Layout: TODAY (actual cash) -> Mo 1 (rest of the current month) -> Mo 2..N+1 (full months).
Each month: start + revenue - expenses = net -> end. Mo 1 starts from today's actual cash,
later months chain from the previous end.

The cash floor is checked against the intramonth LOW, not the month-end high:
  payout cadence monthly: low = end - revenue        (all inflow lands at month end)
  weekly:                 low = end - revenue / 4
  daily:                  low = end - revenue / 30
  none (invoices):        low = start - expenses     (worst case: pay before collect)
  Mo 1:                   low = start - remaining outflow
The low is capped at min(start, end).

Runway triggers (months of cash at the average projected net burn):
  <= 9 start fundraising or financing | <= 6 cost-reduction plan |
  <= 4 execute cuts, explore bridge   | <= 3 emergency plan only
Plus the question "if funding takes 6 months instead of 3, do we stay above the floor?"

Config (JSON), amounts per month, revenue net of processing fees:
{
  "currency": "USD", "run_date": "2026-10-01", "starting_cash": 251475.25,
  "cash_floor": 50000, "payout_cadence": "monthly", "months": 6,
  "baseline_revenue": 82000, "revenue_growth_pct": 0.5,
  "expenses": {"team": 42000, "software": 6800, "distributions": 24000, "other": 7150},
  "mo1": {"remaining_inflow": 82000, "remaining_outflow": 79950},
  "net_new_arr_monthly": 9000,
  "scenarios": [
    {"name": "Hire one engineer", "adjustments": [{"from_month": 3, "category": "team", "delta": 11000}]},
    {"name": "Churn spike", "revenue_pct": [{"from_month": 2, "pct": -12}]},
    {"name": "Client loss", "revenue_delta": [{"from_month": 3, "delta": -9000}]},
    {"name": "Insurance renewal", "one_time": [{"month": 4, "amount": -18000, "label": "annual policy"}]}
  ]
}
Without "mo1", the rest of the current month is pro-rated from run_date.

Usage:
  python3 cash_projector.py --config projector.json [--format md|json] [--output FILE]
Stdlib only.
"""

from __future__ import annotations

import argparse
import calendar
import json
import sys
from datetime import date, datetime
from pathlib import Path

TRIGGERS = [(3, "EMERGENCY: emergency plan only (bridge, strategic options, wind-down review)"),
            (4, "EXECUTE CUTS: execute the cost plan, explore bridge financing, inform the board"),
            (6, "COST PLAN: prepare a cost-reduction plan; cut non-essential spend"),
            (9, "START FUNDING: start the fundraising or financing process now")]
LOW_DIVISOR = {"monthly": 1, "weekly": 4, "daily": 30}


def month_label(run: date, k: int) -> str:
    y, m = run.year, run.month + k - 1
    y += (m - 1) // 12
    m = (m - 1) % 12 + 1
    return f"{y:04d}-{m:02d}"


def low_for(start: float, end: float, revenue: float, expenses: float, cadence: str) -> float:
    if cadence in LOW_DIVISOR:
        low = end - revenue / LOW_DIVISOR[cadence]
    else:
        low = start - expenses
    return min(low, start, end)


def project(cfg: dict, scen: dict) -> list[dict]:
    run = datetime.strptime(cfg["run_date"], "%Y-%m-%d").date()
    cadence = cfg.get("payout_cadence", "monthly")
    months = int(cfg.get("months", 6))
    g = float(cfg.get("revenue_growth_pct", 0.0)) / 100.0
    base_exp = {k: float(v) for k, v in cfg["expenses"].items()}
    rows = []

    mo1 = cfg.get("mo1")
    if mo1:
        inflow, outflow = float(mo1["remaining_inflow"]), float(mo1["remaining_outflow"])
        basis = "given"
    else:
        dim = calendar.monthrange(run.year, run.month)[1]
        frac = (dim - run.day + 1) / dim
        inflow = float(cfg["baseline_revenue"]) * frac
        outflow = sum(base_exp.values()) * frac
        basis = f"pro-rated {frac:.0%}"
    start = float(cfg["starting_cash"])
    end = start + inflow - outflow
    rows.append({"month": month_label(run, 1), "label": "Mo 1 (rest of month, " + basis + ")",
                 "start": start, "revenue": inflow, "expenses": outflow, "net": inflow - outflow,
                 "end": end, "low": min(start - outflow, start, end), "notes": ""})

    for k in range(2, months + 2):
        start = rows[-1]["end"]
        revenue = float(cfg["baseline_revenue"]) * (1 + g) ** (k - 1)
        for r in scen.get("revenue_pct", []):
            if k >= r["from_month"]:
                revenue *= 1 + r["pct"] / 100.0
        for r in scen.get("revenue_delta", []):
            if k >= r["from_month"]:
                revenue += r["delta"]
        exp = dict(base_exp)
        for adj in scen.get("adjustments", []):
            if k >= adj["from_month"] and (adj.get("to_month") is None or k <= adj["to_month"]):
                exp[adj["category"]] = exp.get(adj["category"], 0.0) + adj["delta"]
        expenses = sum(exp.values())
        notes = []
        for o in scen.get("one_time", []):
            if o["month"] == k:
                if o["amount"] >= 0:
                    revenue += o["amount"]
                else:
                    expenses += -o["amount"]
                notes.append(f"{o.get('label', 'one-time')} {o['amount']:+,.0f}")
        end = start + revenue - expenses
        rows.append({"month": month_label(run, k), "label": f"Mo {k}", "start": start, "revenue": revenue,
                     "expenses": expenses, "net": revenue - expenses, "end": end,
                     "low": low_for(start, end, revenue, expenses, cadence), "notes": "; ".join(notes)})
    return rows


def floor_status(low: float, floor: float) -> str:
    if low < floor:
        return "BREACH"
    if low < floor * 1.25:
        return "WATCH"
    return "OK"


def summarize(cfg: dict, rows: list[dict]) -> dict:
    floor = float(cfg.get("cash_floor", 0))
    full = rows[1:]
    avg_burn = -sum(r["net"] for r in full) / len(full)
    cash_now = float(cfg["starting_cash"])
    runway = cash_now / avg_burn if avg_burn > 0 else None
    trigger = None
    if runway is not None:
        for limit, text in TRIGGERS:
            if runway <= limit:
                trigger = text
                break
    first_breach = next((r["month"] for r in rows if r["low"] < floor), None)

    def lowest_until(n: int) -> float:
        # lowest intramonth low over the first n months (Mo 1 counts as the first);
        # past the horizon, extrapolate with the average net burn
        lows = [r["low"] for r in rows[:n]]
        extra = n - len(rows)
        if extra > 0:
            lows += [rows[-1]["low"] - avg_burn * i for i in range(1, extra + 1)]
        return min(lows)

    res = {"avg_net_burn": avg_burn, "runway_months": runway, "trigger": trigger,
           "first_floor_breach": first_breach,
           "funding_in_3_months": lowest_until(3) >= floor, "funding_in_6_months": lowest_until(6) >= floor}
    nna = cfg.get("net_new_arr_monthly")
    if nna:
        res["burn_multiple"] = (avg_burn / float(nna)) if avg_burn > 0 else 0.0
    return res


def fmt(v: float) -> str:
    return f"{v:,.0f}"


def render(cfg: dict, results: list[tuple[str, list[dict], dict]]) -> str:
    cur = cfg.get("currency", "USD")
    floor = float(cfg.get("cash_floor", 0))
    L = [f"# Cash projection from {cfg['run_date']} ({cur})\n",
         f"- Today's cash (cash accounts only): {fmt(float(cfg['starting_cash']))}",
         f"- Cash floor: {fmt(floor)} (checked against the intramonth low)",
         f"- Payout cadence: {cfg.get('payout_cadence', 'monthly')}; baseline revenue net of fees "
         f"{fmt(float(cfg['baseline_revenue']))}/month, growth {cfg.get('revenue_growth_pct', 0)}%/month\n"]
    L.append("| Scenario | Avg net burn/mo | Runway | Trigger | First floor breach | Survives 3-mo funding | Survives 6-mo funding |")
    L.append("|---|---:|---:|---|---|---|---|")
    for name, _, s in results:
        rw = f"{s['runway_months']:.1f} mo" if s["runway_months"] is not None else "not burning"
        L.append(f"| {name} | {fmt(s['avg_net_burn'])} | {rw} | {s['trigger'] or '-'} | "
                 f"{s['first_floor_breach'] or '-'} | {'yes' if s['funding_in_3_months'] else 'NO'} | "
                 f"{'yes' if s['funding_in_6_months'] else 'NO'} |")
    L.append("")
    for name, rows, s in results:
        L.append(f"## {name}\n")
        L.append("| Month | Start | + Revenue | - Expenses | = Net | End | Intramonth low | Floor | Notes |")
        L.append("|---|---:|---:|---:|---:|---:|---:|---|---|")
        for r in rows:
            L.append(f"| {r['month']} {r['label']} | {fmt(r['start'])} | {fmt(r['revenue'])} | "
                     f"{fmt(r['expenses'])} | {r['net']:+,.0f} | {fmt(r['end'])} | {fmt(r['low'])} | "
                     f"{floor_status(r['low'], floor)} | {r['notes']} |")
        if "burn_multiple" in s:
            bm = s["burn_multiple"]
            L.append(f"\nBurn multiple (net burn / net new ARR): {bm:.2f}x"
                     + (" (above 2x: spending outpaces growth)" if bm > 2 else ""))
        L.append("")
    L.append("Projections are estimates from the stated baselines, not commitments. Baselines must "
             "come from trailing actuals, not hoped-for numbers.")
    return "\n".join(L)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--config", required=True)
    p.add_argument("--format", choices=["md", "json"], default="md")
    p.add_argument("--output")
    a = p.parse_args(argv)
    try:
        cfg = json.loads(Path(a.config).read_text())
        for key in ("run_date", "starting_cash", "baseline_revenue", "expenses"):
            if key not in cfg:
                raise KeyError(f"config is missing '{key}'")
        if cfg.get("payout_cadence", "monthly") not in (*LOW_DIVISOR, "none"):
            raise ValueError("payout_cadence must be monthly, weekly, daily or none")
        if int(cfg.get("months", 6)) < 1:
            raise ValueError("months must be at least 1 (full months after Mo 1)")
        scenarios = [{"name": "Status quo"}] + list(cfg.get("scenarios", []))
        results = []
        for sc in scenarios:
            rows = project(cfg, sc)
            results.append((sc["name"], rows, summarize(cfg, rows)))
    except (OSError, ValueError, KeyError, TypeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if a.format == "json":
        out = json.dumps([{"scenario": n, "months": r, "summary": s} for n, r, s in results], indent=2)
    else:
        out = render(cfg, results)
    if a.output:
        Path(a.output).write_text(out)
    else:
        print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
