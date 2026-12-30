#!/usr/bin/env python3
"""Churn risk analyzer.

Scores churn signals across usage decline, engagement drop, support issues,
relationship signals and commercial factors, applies a renewal-proximity
multiplier, assigns a risk tier with an intervention playbook, and flags
records whose inputs are incomplete.

Usage:
    python3 churn_risk_analyzer.py customers.json --as-of 2026-02-01
    python3 churn_risk_analyzer.py customers.json --format json --as-of 2026-02-01
    python3 churn_risk_analyzer.py customers.json --config cs_config.json --strict

--as-of fixes the reference date so results are reproducible; it defaults to today.
Exit codes: 0 ok, 1 input or config error, 2 --strict and at least one record is incomplete.
"""

import argparse
import json
import os
import sys
from datetime import date
from typing import Any, Dict, List, Optional, Tuple

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cs_common import (  # noqa: E402
    DEFAULTS_NOTE, check_weights, clamp, deep_merge, fail, load_config, load_customers,
    money, normalize_segment, num, parse_date, review_flags,
)

# ---------------------------------------------------------------------------
# Defaults (illustrative; override with --config, section "churn")
# ---------------------------------------------------------------------------

DEFAULTS: Dict[str, Any] = {
    "signal_weights": {
        "usage_decline": 0.30,
        "engagement_drop": 0.25,
        "support_issues": 0.20,
        "relationship_signals": 0.15,
        "commercial_factors": 0.10,
    },
    "tier_floors": {"critical": 80, "high": 60, "medium": 40},
    # (max days to renewal, multiplier); first match wins, beyond the last -> 1.0
    "renewal_multipliers": [[30, 1.5], [60, 1.35], [90, 1.2], [180, 1.1]],
}

REQUIRED_FIELDS = [
    "arr", "contract_end_date",
    "usage_decline.login_trend", "usage_decline.feature_adoption_change", "usage_decline.dau_mau_change",
    "engagement_drop.meeting_cancellations", "engagement_drop.response_time_days", "engagement_drop.nps_change",
    "support_issues.open_escalations", "support_issues.unresolved_critical", "support_issues.satisfaction_trend",
    "relationship_signals.champion_left", "relationship_signals.sponsor_change",
    "relationship_signals.competitor_mentions",
    "commercial_factors.contract_type", "commercial_factors.pricing_complaints",
    "commercial_factors.budget_cuts_mentioned",
]

SEVERITY_RANK = {"critical": 4, "high": 3, "medium": 2, "low": 1}

SATISFACTION_TREND_RISK = {"improving": 10.0, "stable": 30.0, "declining": 70.0, "critical": 95.0}

TIER_ACTION = {
    "critical": "Immediate executive escalation (act within 48 hours)",
    "high": "Urgent CSM intervention (act within 1 week)",
    "medium": "Proactive outreach (act within 2 weeks)",
    "low": "Standard monitoring",
}

PLAYBOOKS: Dict[str, List[str]] = {
    "critical": [
        "Brief CS leadership and the account owner today: signals, ARR at risk, renewal date",
        "Request an executive-to-executive call within 48 hours (human sends the invite)",
        "Draft a save plan with value milestones tied to the customer's business outcomes",
        "Prepare concession or restructuring options for human approval; never offer them unapproved",
        "Assign a rescue team (CSM + solutions engineer + support lead); short daily internal stand-up",
        "If a competitor is involved, prepare a displacement defence based on confirmed facts only",
    ],
    "high": [
        "Run root cause analysis on the declining signals (90-day usage, ticket history)",
        "Schedule a dedicated CSM call within 1 week (not a routine check-in)",
        "Build a 30-day recovery plan with weekly checkpoints and share it for mutual commitment",
        "Re-engage the executive sponsor for an alignment meeting",
        "Fast-track open support issues; weekly status updates to the customer",
    ],
    "medium": [
        "Schedule a value check-in within 2 weeks (positioned as routine)",
        "Propose training or a walkthrough for under-used features",
        "Review usage against success plan goals; surface unvoiced concerns",
        "Monitor bi-weekly until the score drops below 40",
    ],
    "low": [
        "Keep the standard touch cadence for the segment",
        "Share relevant product updates",
        "Review health trend monthly",
        "Start renewal preparation if the renewal is within 120 days",
    ],
}


class Model:
    def __init__(self, override: Dict[str, Any]):
        cfg = deep_merge(DEFAULTS, override)
        self.weights: Dict[str, float] = cfg["signal_weights"]
        check_weights(self.weights, "churn.signal_weights")
        self.floors: Dict[str, float] = cfg["tier_floors"]
        self.multipliers: List[List[float]] = sorted(cfg["renewal_multipliers"], key=lambda x: x[0])
        self.custom = bool(override)

    def tier(self, score: float) -> str:
        for name in ("critical", "high", "medium"):
            if score >= self.floors[name]:
                return name
        return "low"

    def multiplier(self, days: Optional[int]) -> float:
        if days is None:
            return 1.0
        for limit, mult in self.multipliers:
            if days <= limit:
                return float(mult)
        return 1.0


def warn(severity: str, signal: str) -> Dict[str, str]:
    return {"severity": severity, "signal": signal}


# ---------------------------------------------------------------------------
# Signal scoring (0-100, higher = more risk)
# ---------------------------------------------------------------------------


def score_usage_decline(d: Dict[str, Any]) -> Tuple[float, List[Dict[str, str]]]:
    w: List[Dict[str, str]] = []
    login = num(d, "login_trend")            # % change, negative = decline
    feature = num(d, "feature_adoption_change")
    dau_mau = num(d, "dau_mau_change")       # absolute ratio change
    score = round(clamp(abs(min(login, 0)) * 3.0) * 0.40      # -33% -> 100
                  + clamp(abs(min(feature, 0)) * 4.0) * 0.35  # -25% -> 100
                  + clamp(abs(min(dau_mau, 0)) * 500) * 0.25, 1)  # -0.20 -> 100
    if login <= -20:
        w.append(warn("critical", f"Login frequency dropped {abs(login):g}%"))
    elif login <= -10:
        w.append(warn("high", f"Login frequency declined {abs(login):g}%"))
    elif login < -5:
        w.append(warn("medium", f"Login frequency dipping {abs(login):g}%"))
    if feature <= -15:
        w.append(warn("high", f"Feature adoption dropped {abs(feature):g}%"))
    elif feature < -5:
        w.append(warn("medium", f"Feature adoption declining {abs(feature):g}%"))
    if dau_mau <= -0.10:
        w.append(warn("high", f"DAU/MAU ratio fell by {abs(dau_mau):.2f}"))
    return score, w


def score_engagement_drop(d: Dict[str, Any]) -> Tuple[float, List[Dict[str, str]]]:
    w: List[Dict[str, str]] = []
    cancels = num(d, "meeting_cancellations")
    response = num(d, "response_time_days", 1.0)
    nps_change = num(d, "nps_change")
    score = round(clamp(cancels * 25.0) * 0.30                 # 4 cancellations -> 100
                  + clamp((response - 1) * 15.0) * 0.35        # 1 day baseline
                  + clamp(abs(min(nps_change, 0)) * 20.0) * 0.35, 1)  # -5 -> 100
    if cancels >= 3:
        w.append(warn("critical", f"{cancels:g} meeting cancellations: customer disengaging"))
    elif cancels >= 2:
        w.append(warn("high", f"{cancels:g} meeting cancellations recently"))
    if response >= 7:
        w.append(warn("critical", f"Customer response time {response:g} days: going dark"))
    elif response >= 4:
        w.append(warn("high", f"Customer response time rising: {response:g} days"))
    if nps_change <= -4:
        w.append(warn("critical", f"NPS dropped by {abs(nps_change):g} points"))
    elif nps_change <= -2:
        w.append(warn("high", f"NPS declined by {abs(nps_change):g} points"))
    return score, w


def score_support_issues(d: Dict[str, Any]) -> Tuple[float, List[Dict[str, str]]]:
    w: List[Dict[str, str]] = []
    esc = num(d, "open_escalations")
    crit = num(d, "unresolved_critical")
    raw = d.get("satisfaction_trend") if isinstance(d, dict) else None
    trend = raw.lower() if isinstance(raw, str) else "stable"
    score = round(clamp(esc * 35.0) * 0.35 + clamp(crit * 50.0) * 0.35
                  + SATISFACTION_TREND_RISK.get(trend, 30.0) * 0.30, 1)
    if crit >= 2:
        w.append(warn("critical", f"{crit:g} unresolved critical support tickets"))
    elif crit >= 1:
        w.append(warn("high", "Unresolved critical support ticket"))
    if esc >= 2:
        w.append(warn("high", f"{esc:g} open escalations"))
    elif esc >= 1:
        w.append(warn("medium", "Open support escalation"))
    if trend == "critical":
        w.append(warn("critical", "Support satisfaction at critical levels"))
    elif trend == "declining":
        w.append(warn("high", "Support satisfaction trending down"))
    return score, w


def score_relationship_signals(d: Dict[str, Any]) -> Tuple[float, List[Dict[str, str]]]:
    w: List[Dict[str, str]] = []
    points = 0.0
    if isinstance(d, dict) and d.get("champion_left") is True:
        points += 45.0
        w.append(warn("critical", "Internal champion has left the organisation"))
    if isinstance(d, dict) and d.get("sponsor_change") is True:
        points += 30.0
        w.append(warn("high", "Executive sponsor change detected"))
    mentions = num(d, "competitor_mentions")
    if mentions >= 3:
        points += 35.0
        w.append(warn("critical", f"Competitor mentioned {mentions:g} times"))
    elif mentions >= 1:
        points += mentions * 12.0
        w.append(warn("medium", f"Competitor mentioned {mentions:g} time(s)"))
    return round(clamp(points), 1), w


def score_commercial_factors(d: Dict[str, Any]) -> Tuple[float, List[Dict[str, str]]]:
    w: List[Dict[str, str]] = []
    points = 0.0
    raw = d.get("contract_type") if isinstance(d, dict) else None
    contract = raw.lower() if isinstance(raw, str) else "annual"
    if contract == "month-to-month":
        points += 30.0
        w.append(warn("medium", "Month-to-month contract: low switching cost"))
    elif contract == "quarterly":
        points += 15.0
    if isinstance(d, dict) and d.get("pricing_complaints") is True:
        points += 35.0
        w.append(warn("high", "Customer raised pricing complaints"))
    if isinstance(d, dict) and d.get("budget_cuts_mentioned") is True:
        points += 40.0
        w.append(warn("high", "Customer mentioned budget cuts or cost reduction"))
    return round(clamp(points), 1), w


SCORERS = {
    "usage_decline": score_usage_decline,
    "engagement_drop": score_engagement_drop,
    "support_issues": score_support_issues,
    "relationship_signals": score_relationship_signals,
    "commercial_factors": score_commercial_factors,
}


def analyse(customer: Dict[str, Any], model: Model, as_of: date) -> Dict[str, Any]:
    signal_scores: Dict[str, Dict[str, Any]] = {}
    warnings: List[Dict[str, str]] = []
    raw = 0.0
    for key, fn in SCORERS.items():
        score, w = fn(customer.get(key) or {})
        signal_scores[key] = {"score": score, "weight": f"{model.weights[key]:.0%}"}
        warnings += w
        raw += score * model.weights[key]

    end = parse_date(customer.get("contract_end_date"))
    days = (end - as_of).days if end else None
    overdue = days is not None and days < 0
    mult = model.multiplier(max(days, 0) if days is not None else None)
    adjusted = clamp(round(raw * mult, 1))
    tier = model.tier(adjusted)
    warnings.sort(key=lambda x: SEVERITY_RANK.get(x["severity"], 0), reverse=True)
    if overdue:
        warnings.insert(0, warn("high", f"Contract end date passed {abs(days)} days ago: confirm renewal status"))

    result: Dict[str, Any] = {
        "customer_id": customer.get("customer_id", "unknown"),
        "name": customer.get("name", "Unknown"),
        "segment": normalize_segment(customer.get("segment")) or "unknown",
        "arr": num(customer, "arr"),
        "risk_score": adjusted,
        "raw_score": round(raw, 1),
        "risk_tier": tier,
        "tier_action": TIER_ACTION[tier],
        "urgency_multiplier": mult,
        "days_to_renewal": days,
        "renewal_overdue": overdue,
        "signal_scores": signal_scores,
        "warning_signals": warnings,
        "recommended_actions": PLAYBOOKS[tier],
    }
    result.update(review_flags(customer, REQUIRED_FIELDS))
    return result


# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------


def summary(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    out: Dict[str, Any] = {"total_customers": len(results)}
    for name in ("critical", "high", "medium", "low"):
        out[f"{name}_count"] = sum(1 for r in results if r["risk_tier"] == name)
    out["arr_at_risk_critical_high"] = sum(r["arr"] for r in results if r["risk_tier"] in ("critical", "high"))
    out["records_needing_review"] = sum(1 for r in results if r["needs_human_review"])
    return out


def format_json(results: List[Dict[str, Any]], model: Model, as_of: date) -> str:
    return json.dumps({
        "report": "churn_risk_analysis",
        "as_of": as_of.isoformat(),
        "methodology": "custom" if model.custom else "defaults",
        "note": DEFAULTS_NOTE,
        "summary": summary(results),
        "customers": sorted(results, key=lambda r: r["risk_score"], reverse=True),
    }, indent=2)


def format_text(results: List[Dict[str, Any]], model: Model, as_of: date) -> str:
    s = summary(results)
    lines = ["=" * 72, "CHURN RISK ANALYSIS REPORT", "=" * 72,
             f"As of: {as_of.isoformat()} | Methodology: "
             f"{'custom config' if model.custom else 'defaults (illustrative until confirmed)'}", "",
             f"Portfolio: {s['total_customers']} customers",
             f"  Critical {s['critical_count']} | High {s['high_count']} | Medium {s['medium_count']} | Low {s['low_count']}",
             f"  ARR at risk (critical + high): {money(s['arr_at_risk_critical_high'])}",
             f"  Records needing human review (incomplete data): {s['records_needing_review']}", ""]
    for r in sorted(results, key=lambda x: x["risk_score"], reverse=True):
        renewal = "N/A" if r["days_to_renewal"] is None else f"{r['days_to_renewal']} days"
        lines += ["-" * 72,
                  f"Customer: {r['name']} ({r['customer_id']})",
                  f"Segment: {r['segment']} | ARR: {money(r['arr'])} | Renewal: {renewal}",
                  f"Risk: {r['risk_score']}/100 [{r['risk_tier'].upper()}] {r['tier_action']}"]
        if r["urgency_multiplier"] > 1.0:
            lines.append(f"  Renewal urgency multiplier {r['urgency_multiplier']}x (raw {r['raw_score']})")
        if r["needs_human_review"]:
            lines.append("  DATA INCOMPLETE, confirm before classifying: " + "; ".join(r["missing_fields"]))
        lines.append("  Signals:")
        for name, d in r["signal_scores"].items():
            lines.append(f"    {name.replace('_', ' '):22s} {d['score']:6.1f}/100 ({d['weight']})")
        if r["warning_signals"]:
            lines.append("  Warnings:")
            lines += [f"    [{w['severity'].upper()}] {w['signal']}" for w in r["warning_signals"]]
        lines.append("  Recommended actions:")
        lines += [f"    {i}. {a}" for i, a in enumerate(r["recommended_actions"], 1)]
        lines.append("")
    lines += ["=" * 72, DEFAULTS_NOTE]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Churn risk tiers with renewal urgency and intervention playbooks.")
    parser.add_argument("input_file", help="JSON file shaped {\"customers\": [...]} (see references/input-schema.md)")
    parser.add_argument("--format", choices=["text", "json"], default="text", dest="output_format")
    parser.add_argument("--config", help="Optional JSON config; section 'churn' overrides weights, tier floors, multipliers")
    parser.add_argument("--as-of", dest="as_of", help="Reference date YYYY-MM-DD (default: today)")
    parser.add_argument("--strict", action="store_true", help="Exit 2 when any record has missing or unknown inputs")
    args = parser.parse_args()

    as_of = date.today()
    if args.as_of:
        as_of = parse_date(args.as_of)
        if as_of is None:
            fail("--as-of must be YYYY-MM-DD")
    model = Model(load_config(args.config, "churn"))
    results = [analyse(c, model, as_of) for c in load_customers(args.input_file)]
    out = format_json(results, model, as_of) if args.output_format == "json" else format_text(results, model, as_of)
    print(out)
    if args.strict and any(r["needs_human_review"] for r in results):
        sys.exit(2)


if __name__ == "__main__":
    main()
