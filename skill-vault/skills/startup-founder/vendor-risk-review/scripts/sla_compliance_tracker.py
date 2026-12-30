#!/usr/bin/env python3
"""sla_compliance_tracker.py - contractual SLA compliance, trend and service-credit eligibility.

Standard library only, no network. One record per vendor SLA:

  {"vendor": "Acme Identity", "sla_metric": "uptime_pct", "target": 99.99,
   "actual_last_month": 99.95, "actual_last_quarter": 99.91, "breach_count_12m": 3,
   # optional:
   "direction": "higher" | "lower",          # default: inferred from the metric name
   "credit_delta": 0.5,                      # default 0.5 in the metric's unit
   "monthly_fee": 15000, "credit_pct": 10,   # credit estimate = monthly_fee * credit_pct / 100
   "claim_deadline": "2026-10-20",           # contractual last day to file the claim
   "measured_by": "own monitoring"}          # own monitoring | vendor status page | third party

Rules
  state      higher-is-better: MET if quarter >= target, AT-RISK if within 0.25, else BREACHED;
             lower-is-better: MET if quarter <= target, AT-RISK if within +10 %, else BREACHED
  trend      month vs quarter; higher-is-better moves of more than 0.1 units count,
             lower-is-better moves of more than 5 % of target count
  credit     eligible if breach_count_12m >= 2, OR the quarter misses the target by more than
             credit_delta (0.5 percentage points by default)

Credits are never filed automatically: the output is a reminder to file with evidence
inside the contractual window.

Usage:
    python3 sla_compliance_tracker.py --input sla.json [--as-of 2026-10-01] [--format md|json] [--output file]
    python3 sla_compliance_tracker.py --sample
Exit codes: 0 done, 2 input error.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import sys
from pathlib import Path
from typing import Any

LOWER_HINTS = ("response", "resolution", "latency", "hours", "minutes", "mttr", "time_to", "rto", "rpo")
DEFAULT_CREDIT_DELTA = 0.5

SAMPLE_RECORDS: list[dict[str, Any]] = [
    {"vendor": "Acme Identity", "sla_metric": "uptime_pct", "target": 99.99, "actual_last_month": 99.95,
     "actual_last_quarter": 99.91, "breach_count_12m": 3, "monthly_fee": 15000, "credit_pct": 10,
     "claim_deadline": "2026-10-20", "measured_by": "own monitoring"},
    {"vendor": "Acme Warehouse", "sla_metric": "uptime_pct", "target": 99.9, "actual_last_month": 99.98,
     "actual_last_quarter": 99.97, "breach_count_12m": 1, "measured_by": "vendor status page"},
    {"vendor": "Legacy CRM", "sla_metric": "support_p90_response_hours", "target": 8.0, "actual_last_month": 36.0,
     "actual_last_quarter": 38.0, "breach_count_12m": 11},
    {"vendor": "Charting Tool", "sla_metric": "uptime_pct", "target": 99.5, "actual_last_month": 99.6,
     "actual_last_quarter": 99.5, "breach_count_12m": 0},
    {"vendor": "Boutique QA", "sla_metric": "ticket_resolution_hours", "target": 24.0, "actual_last_month": 30.0,
     "actual_last_quarter": 28.0, "breach_count_12m": 6},
]


def lower_is_better(rec: dict[str, Any]) -> bool:
    d = rec.get("direction")
    if d in ("lower", "higher"):
        return d == "lower"
    return any(h in str(rec["sla_metric"]).lower() for h in LOWER_HINTS)


def compliance_pct(actual: float, target: float, lower: bool) -> float:
    if target <= 0:
        return 100.0
    if lower:
        return 100.0 if actual <= 0 else round(min(100.0, target / actual * 100.0), 2)
    return round(min(100.0, actual / target * 100.0), 2)


def state_of(quarter: float, target: float, lower: bool) -> str:
    if lower:
        return "met" if quarter <= target else "at-risk" if quarter <= target * 1.10 else "breached"
    return "met" if quarter >= target else "at-risk" if quarter >= target - 0.25 else "breached"


def trend_of(month: float, quarter: float, target: float, lower: bool) -> str:
    delta = month - quarter
    threshold = 0.1
    if lower:
        delta, threshold = -delta, max(0.05 * target, 0.1)
    return "improving" if delta > threshold else "degrading" if delta < -threshold else "stable"


def credit_eligible(quarter: float, target: float, breaches: int, lower: bool, delta: float) -> bool:
    if breaches >= 2:
        return True
    return quarter > target + delta if lower else quarter < target - delta


def evaluate(rec: dict[str, Any], as_of: _dt.date) -> dict[str, Any]:
    for key in ("vendor", "sla_metric", "target", "actual_last_month", "actual_last_quarter"):
        if key not in rec:
            raise ValueError(f"SLA record missing '{key}': {rec}")
    target, month, quarter = float(rec["target"]), float(rec["actual_last_month"]), float(rec["actual_last_quarter"])
    breaches = int(rec.get("breach_count_12m", 0))
    lower = lower_is_better(rec)
    st = state_of(quarter, target, lower)
    tr = trend_of(month, quarter, target, lower)
    eligible = credit_eligible(quarter, target, breaches, lower, float(rec.get("credit_delta", DEFAULT_CREDIT_DELTA)))
    actions: list[str] = []
    estimate = None
    deadline_note = None
    if eligible:
        if rec.get("monthly_fee") and rec.get("credit_pct"):
            estimate = round(float(rec["monthly_fee"]) * float(rec["credit_pct"]) / 100.0, 2)
        actions.append("File the service-credit claim with evidence (dates, durations, measurements) inside the contractual window.")
        if rec.get("claim_deadline"):
            try:
                days = (_dt.date.fromisoformat(str(rec["claim_deadline"])) - as_of).days
                deadline_note = f"claim deadline {rec['claim_deadline']} ({days} days left)" if days >= 0 else \
                    f"claim deadline {rec['claim_deadline']} PASSED {abs(days)} days ago"
            except ValueError:
                deadline_note = f"claim deadline '{rec['claim_deadline']}' unreadable"
        else:
            actions.append("Look up the claim window in the contract; credits are usually forfeited if not claimed in time.")
    if st == "breached":
        actions.append("Escalate to the vendor's executive sponsor; request a root-cause analysis and remediation plan.")
    if st == "at-risk" and tr == "degrading":
        actions.append("Schedule a business review within 30 days; the trend will breach if uncorrected.")
    if breaches >= 4:
        actions.append(f"{breaches} breaches in 12 months: mark the vendor REVIEW in the next scorecard.")
    if str(rec.get("measured_by", "")).lower() == "vendor status page":
        actions.append("Measured only by the vendor's own status page: add your own monitoring or a third-party probe.")
    if not actions:
        actions.append("No action; note in the next vendor review.")
    return {"vendor": str(rec["vendor"]), "sla_metric": str(rec["sla_metric"]), "direction": "lower" if lower else "higher",
            "target": target, "actual_last_month": month, "actual_last_quarter": quarter, "breach_count_12m": breaches,
            "compliance_month_pct": compliance_pct(month, target, lower),
            "compliance_quarter_pct": compliance_pct(quarter, target, lower),
            "state": st, "trend": tr, "credit_eligible": eligible, "credit_estimate": estimate,
            "claim_deadline_note": deadline_note, "actions": actions}


def render_markdown(results: list[dict[str, Any]], as_of: _dt.date) -> str:
    breached = sum(1 for r in results if r["state"] == "breached")
    at_risk = sum(1 for r in results if r["state"] == "at-risk")
    eligible = [r for r in results if r["credit_eligible"]]
    out = [f"# SLA compliance (as of {as_of.isoformat()})", "",
           f"{len(results)} SLAs, {breached} breached, {at_risk} at risk, {len(eligible)} credit-eligible.", "",
           "| Vendor | Metric | Target | Last month | Last quarter | Compliance Q | State | Trend | Breaches 12m | Credit |",
           "|---|---|---:|---:|---:|---:|---|---|---:|---|"]
    for r in results:
        out.append(f"| {r['vendor']} | {r['sla_metric']} ({r['direction']} is better) | {r['target']} | {r['actual_last_month']} | "
                   f"{r['actual_last_quarter']} | {r['compliance_quarter_pct']}% | {r['state']} | {r['trend']} | "
                   f"{r['breach_count_12m']} | {'YES' if r['credit_eligible'] else 'no'} |")
    if eligible:
        out += ["", "## Credit claims to file", "", "| Vendor | Metric | Estimate | Deadline |", "|---|---|---:|---|"]
        for r in eligible:
            est = f"{r['credit_estimate']:,.2f}" if r["credit_estimate"] is not None else "add monthly_fee and credit_pct"
            out.append(f"| {r['vendor']} | {r['sla_metric']} | {est} | {r['claim_deadline_note'] or 'check contract'} |")
    out += ["", "## Actions", ""]
    for r in results:
        out.append(f"### {r['vendor']}: {r['sla_metric']}")
        out += [f"- {a}" for a in r["actions"]]
        out.append("")
    return "\n".join(out).rstrip() + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Vendor SLA compliance and credit eligibility.",
                                     formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    parser.add_argument("--input", type=Path)
    parser.add_argument("--sample", action="store_true")
    parser.add_argument("--as-of", help="reference date YYYY-MM-DD (default today)")
    parser.add_argument("--format", choices=("md", "json"), default="md")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    try:
        as_of = _dt.date.fromisoformat(args.as_of) if args.as_of else _dt.date.today()
        if args.sample:
            records = SAMPLE_RECORDS
        elif args.input:
            records = json.loads(args.input.read_text(encoding="utf-8"))
            if not isinstance(records, list):
                raise ValueError("input must be a JSON list of SLA records")
        else:
            parser.print_usage(sys.stderr)
            print("error: give --input or --sample", file=sys.stderr)
            return 2
        results = [evaluate(r, as_of) for r in records]
    except (OSError, ValueError, TypeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    text = json.dumps({"as_of": as_of.isoformat(), "results": results}, indent=2, ensure_ascii=False) \
        if args.format == "json" else render_markdown(results, as_of)
    if args.output:
        args.output.write_text(text, encoding="utf-8")
        print(f"wrote {args.output}")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
