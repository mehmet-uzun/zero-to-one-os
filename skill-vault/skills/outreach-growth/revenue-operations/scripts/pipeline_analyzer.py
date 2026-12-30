#!/usr/bin/env python3
"""pipeline_analyzer.py - Pipeline health from a CRM export: coverage, conversion,
velocity, aging, concentration and data quality.

Stdlib only. Deterministic: no clock reads; pass "as_of" for date-based checks.

Input JSON:
  {
    "quota": 500000,                  # target for the period the export covers
    "quota_period": "year",           # "year" (default) or "quarter": how the per-quarter
                                      # target is derived (quota / 4, or quota as-is)
    "stages": ["Discovery", "Qualification", "Proposal", "Negotiation", "Closed Won"],
    "won_stage": "Closed Won",        # default: last item of stages (lost stage excluded)
    "lost_stage": "Closed Lost",      # default: "Closed Lost"; not part of stages
    "average_cycle_days": 45,
    "as_of": "2026-03-01",            # optional; enables past-close-date and quarter checks
    "deals": [{"id": "D001", "name": "Acme 01", "stage": "Proposal", "value": 85000,
               "age_days": 32, "close_date": "2026-03-15", "owner": "rep_1"}]
  }

Metrics:
  coverage      open pipeline / quota       Strong >=4x, Healthy 3-4x, At Risk 2-3x, Critical <2x
                (export only deals closing in the quota's period for a clean overall ratio;
                the per-quarter table is the more reliable view)
  conversion    cumulative snapshot proxy: a deal at stage N passed stages 0..N
  velocity      open opps x avg won size x win rate / avg won cycle  (per day and per month)
  aging         open deal older than its stage threshold (first stage 2x average cycle,
                tapering to about 1x at the last open stage)
  concentration one deal >40% of open pipeline HIGH, >25% MEDIUM; top 3 >70% HIGH
  quarters      with as_of: current quarter needs 3x of quarterly target, next quarter 1.5x;
                without as_of every quarter is checked against 3x
  data quality  missing fields, unknown stages, open deals with a past close date

Usage:
    python3 pipeline_analyzer.py --sample
    python3 pipeline_analyzer.py --input pipeline.json --format text
    python3 pipeline_analyzer.py --input pipeline.json --format json
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime
from pathlib import Path
from typing import Any


REQUIRED_DEAL_FIELDS = ("id", "stage", "value", "age_days", "close_date", "owner")

SAMPLE_DATA = {
    "quota": 300000,
    "quota_period": "quarter",
    "average_cycle_days": 45,
    "as_of": "2026-05-01",
    "stages": ["discovery", "demo", "proposal", "negotiation", "closed_won"],
    "won_stage": "closed_won",
    "lost_stage": "closed_lost",
    "deals": [
        {"id": "D-1", "name": "Acme renewal", "stage": "proposal", "value": 120000,
         "age_days": 30, "close_date": "2026-06-15", "owner": "rep_a"},
        {"id": "D-2", "name": "Acme Labs new logo", "stage": "discovery", "value": 80000,
         "age_days": 10, "close_date": "2026-08-01", "owner": "rep_b"},
        {"id": "D-3", "name": "Acme Retail expansion", "stage": "negotiation", "value": 200000,
         "age_days": 70, "close_date": "2026-04-30", "owner": "rep_a"},
        {"id": "D-4", "name": "Acme Bank upsell", "stage": "closed_won", "value": 60000,
         "age_days": 50, "close_date": "2026-03-20", "owner": "rep_b"},
        {"id": "D-5", "name": "Acme Health pilot", "stage": "closed_lost", "value": 40000,
         "age_days": 35, "close_date": "2026-02-10", "owner": "rep_c"},
        {"id": "D-6", "name": "Acme Travel", "stage": "demo", "value": 30000,
         "age_days": 20, "close_date": "2026-07-10", "owner": ""},
    ],
}


def safe_divide(n: float, d: float, default: float = 0.0) -> float:
    return default if d == 0 else n / d


def is_num(x: Any) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def parse_date(s: str) -> date:
    return datetime.strptime(s, "%Y-%m-%d").date()


def quarter_of(d: date) -> str:
    return f"{d.year}-Q{(d.month - 1) // 3 + 1}"


def next_quarter(q: str) -> str:
    year, n = int(q[:4]), int(q[-1])
    return f"{year + 1}-Q1" if n == 4 else f"{year}-Q{n + 1}"


def split_deals(deals: list[dict], won: str, lost: str) -> tuple[list[dict], list[dict], list[dict]]:
    open_, won_, lost_ = [], [], []
    for d in deals:
        if d.get("stage") == won:
            won_.append(d)
        elif d.get("stage") == lost:
            lost_.append(d)
        else:
            open_.append(d)
    return open_, won_, lost_


def coverage(open_deals: list[dict], quota: float) -> dict[str, Any]:
    total = sum(d["value"] for d in open_deals)
    ratio = safe_divide(total, quota)
    if ratio >= 4.0:
        rating = "Strong"
    elif ratio >= 3.0:
        rating = "Healthy"
    elif ratio >= 2.0:
        rating = "At Risk"
    else:
        rating = "Critical"
    return {"open_pipeline_value": total, "quota": quota, "coverage_ratio": round(ratio, 2),
            "rating": rating, "target": "3.0x - 4.0x"}


def stage_conversions(open_and_won: list[dict], stages: list[str]) -> list[dict[str, Any]]:
    order = {s: i for i, s in enumerate(stages)}
    counts = {s: 0 for s in stages}
    for d in open_and_won:
        if d["stage"] in order:
            for i in range(order[d["stage"]] + 1):
                counts[stages[i]] += 1
    out = []
    for a, b in zip(stages, stages[1:]):
        out.append({"from_stage": a, "to_stage": b, "from_count": counts[a], "to_count": counts[b],
                    "conversion_rate_pct": round(safe_divide(counts[b], counts[a]) * 100, 1)})
    return out


def velocity(open_deals: list[dict], won: list[dict], lost: list[dict], avg_cycle_input: float) -> dict[str, Any]:
    notes: list[str] = []
    n_open = len(open_deals)
    if won:
        avg_size = safe_divide(sum(d["value"] for d in won), len(won))
        aged = [d["age_days"] for d in won if is_num(d.get("age_days"))]
        avg_cycle = safe_divide(sum(aged), len(aged)) if aged else avg_cycle_input
        if not aged:
            notes.append("won deals have no age_days: cycle from average_cycle_days")
    else:
        avg_size = safe_divide(sum(d["value"] for d in open_deals), n_open)
        avg_cycle = avg_cycle_input
        notes.append("no won deals: deal size from open deals, cycle from average_cycle_days")
    closed = len(won) + len(lost)
    if closed:
        win_rate = safe_divide(len(won), closed)
        if not lost:
            notes.append("no closed-lost deals in the export: win rate is overstated")
    else:
        win_rate = 0.0
        notes.append("no closed deals: win rate unknown, velocity not meaningful")
    per_day = safe_divide(n_open * avg_size * win_rate, avg_cycle)
    return {"open_opportunities": n_open, "avg_won_deal_size": round(avg_size, 2),
            "win_rate_pct": round(win_rate * 100, 1), "avg_cycle_days": round(avg_cycle, 1),
            "velocity_per_day": round(per_day, 2), "velocity_per_month": round(per_day * 30, 2),
            "notes": notes}


def aging(open_deals: list[dict], avg_cycle: int, open_stages: list[str]) -> dict[str, Any]:
    thresholds: dict[str, int] = {}
    n = len(open_stages)
    for i, s in enumerate(open_stages):
        progress = safe_divide(i, n - 1) if n > 1 else 0.0
        thresholds[s] = int(avg_cycle * (2.0 - progress))
    flagged = []
    for d in open_deals:
        if not is_num(d.get("age_days")):
            continue  # reported under data quality
        t = thresholds.get(d["stage"], avg_cycle * 2)
        if d["age_days"] > t:
            flagged.append({"id": d["id"], "name": d.get("name", ""), "stage": d["stage"],
                            "age_days": d["age_days"], "threshold_days": t,
                            "days_over": d["age_days"] - t, "value": d["value"]})
    flagged.sort(key=lambda x: x["days_over"], reverse=True)
    return {"stage_thresholds": thresholds, "open_deals": len(open_deals),
            "aging_deals": flagged, "aging_count": len(flagged)}


def concentration(open_deals: list[dict]) -> dict[str, Any]:
    total = sum(d["value"] for d in open_deals)
    risks = []
    for d in open_deals:
        pct = safe_divide(d["value"], total) * 100
        if pct > 25:
            risks.append({"id": d["id"], "name": d.get("name", ""), "value": d["value"],
                          "pct_of_pipeline": round(pct, 1), "risk_level": "HIGH" if pct > 40 else "MEDIUM"})
    top3 = sorted((d["value"] for d in open_deals), reverse=True)[:3]
    top3_pct = round(safe_divide(sum(top3), total) * 100, 1)
    return {"deals_over_25pct": risks, "top3_pct_of_pipeline": top3_pct,
            "high": any(r["risk_level"] == "HIGH" for r in risks) or (len(open_deals) > 3 and top3_pct > 70)}


def quarter_coverage(open_deals: list[dict], quota: float, period: str, as_of: date | None) -> list[dict[str, Any]]:
    q_target = quota / 4 if period == "year" else quota
    by_q: dict[str, float] = {}
    for d in open_deals:
        try:
            q = quarter_of(parse_date(d["close_date"]))
        except (KeyError, ValueError, TypeError):
            continue
        by_q[q] = by_q.get(q, 0.0) + d["value"]
    rows = []
    cur = quarter_of(as_of) if as_of else None
    for q in sorted(by_q):
        if cur and q < cur:
            continue
        if cur is None:
            need = 3.0
        elif q == cur:
            need = 3.0
        elif q == next_quarter(cur):
            need = 1.5
        else:
            need = None
        ratio = safe_divide(by_q[q], q_target)
        rows.append({"quarter": q, "pipeline_value": by_q[q], "quarterly_target": q_target,
                     "coverage_ratio": round(ratio, 2), "required": need,
                     "gap": bool(need is not None and ratio < need)})
    return rows


def data_quality(deals: list[dict], stages: list[str], won: str, lost: str, as_of: date | None) -> dict[str, Any]:
    missing, unknown, past = [], [], []
    known = set(stages) | {won, lost}
    for d in deals:
        absent = [f for f in REQUIRED_DEAL_FIELDS if d.get(f) in (None, "")]
        if d.get("value") not in (None, "") and not is_num(d.get("value")):
            absent.append("value (not a number; deal excluded from metrics)")
        if d.get("age_days") not in (None, "") and not is_num(d.get("age_days")):
            absent.append("age_days (not a number; deal skipped in aging)")
        if d.get("close_date") not in (None, ""):
            try:
                parse_date(str(d["close_date"]))
            except ValueError:
                absent.append("close_date (not YYYY-MM-DD)")
        if absent:
            missing.append({"id": d.get("id", "?"), "missing": absent})
        if d.get("stage") not in known:
            unknown.append({"id": d.get("id", "?"), "stage": d.get("stage")})
        if as_of and d.get("stage") not in (won, lost):
            try:
                if parse_date(d["close_date"]) < as_of:
                    past.append({"id": d["id"], "close_date": d["close_date"]})
            except (KeyError, ValueError, TypeError):
                pass
    return {"missing_fields": missing, "unknown_stages": unknown, "past_close_dates": past}


def analyze(data: dict) -> dict[str, Any]:
    lost = data.get("lost_stage", "Closed Lost")
    stages = [s for s in data["stages"] if s != lost]
    won = data.get("won_stage", stages[-1])
    open_stages = [s for s in stages if s != won]
    as_of = parse_date(data["as_of"]) if data.get("as_of") else None
    quota = float(data["quota"])
    period = data.get("quota_period", "year")
    avg_cycle = int(data.get("average_cycle_days", 45))

    deals = [{"id": "?", "name": "", "stage": "", **d} for d in data["deals"] if is_num(d.get("value"))]
    open_deals, won_deals, lost_deals = split_deals(deals, won, lost)

    cov = coverage(open_deals, quota)
    conc = concentration(open_deals)
    quarters = quarter_coverage(open_deals, quota, period, as_of)
    stage_dist = {}
    total_open = cov["open_pipeline_value"]
    for s in open_stages:
        sd = [d for d in open_deals if d["stage"] == s]
        stage_dist[s] = {"count": len(sd), "value": sum(d["value"] for d in sd),
                         "pct_of_pipeline": round(safe_divide(sum(d["value"] for d in sd), total_open) * 100, 1)}
    empty = [s for s, v in stage_dist.items() if v["count"] == 0]

    risk_points = (2 if conc["high"] else 0) + (1 if empty else 0) \
        + (1 if any(q["gap"] for q in quarters) else 0) + (2 if cov["coverage_ratio"] < 3.0 else 0)
    overall = "HIGH" if risk_points >= 4 else "MEDIUM" if risk_points >= 2 else "LOW"

    return {
        "as_of": data.get("as_of"),
        "deal_counts": {"open": len(open_deals), "won": len(won_deals), "lost": len(lost_deals)},
        "coverage": cov,
        "stage_conversions": stage_conversions(open_deals + won_deals, stages),
        "velocity": velocity(open_deals, won_deals, lost_deals, avg_cycle),
        "aging": aging(open_deals, avg_cycle, open_stages),
        "risk": {"overall_risk": overall, "risk_points": risk_points, "concentration": conc,
                 "stage_distribution": stage_dist, "empty_stages": empty,
                 "quarter_coverage": quarters},
        "data_quality": data_quality(data["deals"], stages, won, lost, as_of),
    }


def money(v: float) -> str:
    if abs(v) >= 1_000_000:
        return f"{v / 1_000_000:,.1f}M"
    if abs(v) >= 1_000:
        return f"{v / 1_000:,.1f}K"
    return f"{v:,.0f}"


def render_text(r: dict) -> str:
    c, v, a, k, q = r["coverage"], r["velocity"], r["aging"], r["risk"], r["data_quality"]
    L = ["=" * 66, "PIPELINE ANALYSIS" + (f" (as of {r['as_of']})" if r["as_of"] else ""), "=" * 66, "",
         f"Deals: {r['deal_counts']['open']} open, {r['deal_counts']['won']} won, {r['deal_counts']['lost']} lost", "",
         "COVERAGE",
         f"  Open pipeline {money(c['open_pipeline_value'])} vs quota {money(c['quota'])}: "
         f"{c['coverage_ratio']}x ({c['rating']}; target {c['target']})", "",
         "STAGE CONVERSION (snapshot proxy)"]
    for s in r["stage_conversions"]:
        L.append(f"  {s['from_stage']} -> {s['to_stage']}: {s['conversion_rate_pct']}% "
                 f"({s['to_count']}/{s['from_count']})")
    L += ["", "VELOCITY",
          f"  {v['open_opportunities']} open x {money(v['avg_won_deal_size'])} x {v['win_rate_pct']}% "
          f"/ {v['avg_cycle_days']}d = {money(v['velocity_per_day'])}/day, {money(v['velocity_per_month'])}/month"]
    L += [f"  note: {n}" for n in v["notes"]]
    L += ["", f"AGING ({a['aging_count']} of {a['open_deals']} open deals over threshold)"]
    for d in a["aging_deals"]:
        L.append(f"  - {d['id']} {d['name']} [{d['stage']}]: {d['age_days']}d vs {d['threshold_days']}d "
                 f"(+{d['days_over']}d) {money(d['value'])}")
    L += ["", f"RISK: {k['overall_risk']} ({k['risk_points']} points)",
          f"  Top 3 deals = {k['concentration']['top3_pct_of_pipeline']}% of open pipeline"]
    for cr in k["concentration"]["deals_over_25pct"]:
        L.append(f"  - {cr['id']} {cr['name']}: {cr['pct_of_pipeline']}% [{cr['risk_level']}]")
    if k["empty_stages"]:
        L.append(f"  Empty stages: {', '.join(k['empty_stages'])}")
    for s, d in k["stage_distribution"].items():
        L.append(f"  {s:16s} {d['count']:3d} deals {money(d['value']):>8s} {d['pct_of_pipeline']:5.1f}%")
    if k["quarter_coverage"]:
        L.append("  Quarter coverage:")
        for qq in k["quarter_coverage"]:
            need = f"needs {qq['required']}x" if qq["required"] else "info only"
            flag = "  GAP" if qq["gap"] else ""
            L.append(f"    {qq['quarter']}: {qq['coverage_ratio']}x of {money(qq['quarterly_target'])} ({need}){flag}")
    L += ["", "DATA QUALITY"]
    if not any(q.values()):
        L.append("  No missing fields, unknown stages or past close dates.")
    for m in q["missing_fields"]:
        L.append(f"  - {m['id']}: missing {', '.join(m['missing'])}")
    for u in q["unknown_stages"]:
        L.append(f"  - {u['id']}: unknown stage '{u['stage']}'")
    for p in q["past_close_dates"]:
        L.append(f"  - {p['id']}: open with past close date {p['close_date']}")
    L += ["", "=" * 66]
    return "\n".join(L)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Analyze sales pipeline health from a CRM export.")
    parser.add_argument("--input", help="Path to the pipeline JSON.")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    parser.add_argument("--sample", action="store_true", help="Analyze the embedded synthetic pipeline.")
    args = parser.parse_args(argv)

    if args.sample:
        data = SAMPLE_DATA
    elif args.input:
        try:
            data = json.loads(Path(args.input).read_text(encoding="utf-8"))
        except FileNotFoundError:
            print(f"ERROR: file not found: {args.input}", file=sys.stderr)
            return 1
        except json.JSONDecodeError as e:
            print(f"ERROR: invalid JSON in {args.input}: {e}", file=sys.stderr)
            return 1
    else:
        parser.print_help()
        return 0

    for f in ("deals", "quota", "stages"):
        if f not in data:
            print(f"ERROR: missing required field '{f}'", file=sys.stderr)
            return 1

    result = analyze(data)
    print(json.dumps(result, indent=2) if args.format == "json" else render_text(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
