#!/usr/bin/env python3
"""Customer health score calculator.

Weighted health score across usage, engagement, support and relationship,
with segment-aware benchmarks, Green/Yellow/Red classification, trend versus
the previous period, and a data-completeness flag per customer.

Usage:
    python3 health_score_calculator.py customers.json
    python3 health_score_calculator.py customers.json --format json
    python3 health_score_calculator.py customers.json --config cs_config.json --strict

Exit codes: 0 ok, 1 input or config error, 2 --strict and at least one record is incomplete.
"""

import argparse
import json
import os
import sys
from typing import Any, Dict, List, Optional, Tuple

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cs_common import (  # noqa: E402
    DEFAULTS_NOTE, check_weights, clamp, deep_merge, load_config, load_customers,
    money, normalize_segment, num, review_flags, safe_divide,
)

# ---------------------------------------------------------------------------
# Defaults (illustrative; override with --config, section "health")
# ---------------------------------------------------------------------------

DEFAULTS: Dict[str, Any] = {
    "dimension_weights": {"usage": 0.30, "engagement": 0.25, "support": 0.20, "relationship": 0.25},
    # Floors: score >= green -> green, >= yellow -> yellow, else red.
    "segment_thresholds": {
        "enterprise": {"green": 75, "yellow": 50},
        "mid-market": {"green": 70, "yellow": 45},
        "smb": {"green": 65, "yellow": 40},
    },
    "segment_benchmarks": {
        "enterprise": {
            "login_frequency_target": 90, "feature_adoption_target": 80, "dau_mau_target": 0.50,
            "support_ticket_volume_max": 5, "meeting_attendance_target": 95, "nps_target": 9,
            "csat_target": 4.5, "open_tickets_max": 10, "escalation_rate_max": 0.25,
            "avg_resolution_hours_max": 72, "exec_sponsor_target": 90, "multi_threading_target": 5,
        },
        "mid-market": {
            "login_frequency_target": 80, "feature_adoption_target": 70, "dau_mau_target": 0.40,
            "support_ticket_volume_max": 8, "meeting_attendance_target": 85, "nps_target": 8,
            "csat_target": 4.0, "open_tickets_max": 15, "escalation_rate_max": 0.30,
            "avg_resolution_hours_max": 96, "exec_sponsor_target": 75, "multi_threading_target": 3,
        },
        "smb": {
            "login_frequency_target": 70, "feature_adoption_target": 60, "dau_mau_target": 0.30,
            "support_ticket_volume_max": 10, "meeting_attendance_target": 75, "nps_target": 7,
            "csat_target": 3.8, "open_tickets_max": 20, "escalation_rate_max": 0.40,
            "avg_resolution_hours_max": 120, "exec_sponsor_target": 60, "multi_threading_target": 2,
        },
    },
    "renewal_sentiment_scores": {"positive": 100.0, "neutral": 60.0, "negative": 20.0, "unknown": 50.0},
    "trend_band": 5,
}

REQUIRED_FIELDS = [
    "arr",
    "usage.login_frequency", "usage.feature_adoption", "usage.dau_mau_ratio",
    "engagement.support_ticket_volume", "engagement.meeting_attendance",
    "engagement.nps_score", "engagement.csat_score",
    "support.open_tickets", "support.escalation_rate", "support.avg_resolution_hours",
    "relationship.executive_sponsor_engagement", "relationship.multi_threading_depth",
    "relationship.renewal_sentiment",
]

LABELS = {"green": "HEALTHY", "yellow": "NEEDS ATTENTION", "red": "AT RISK"}

# Trend x classification -> follow-up priority (references/health-scoring-framework.md)
PRIORITY_MATRIX = {
    ("green", "declining"): "high",
    ("yellow", "declining"): "critical",
    ("yellow", "improving"): "medium",
    ("yellow", "stable"): "medium",
    ("red", "improving"): "high",
    ("red", "stable"): "critical",
    ("red", "declining"): "critical",
    ("red", "no_data"): "critical",
    ("yellow", "no_data"): "medium",
}


class Model:
    """Scoring parameters after applying an optional config override."""

    def __init__(self, override: Dict[str, Any]):
        cfg = deep_merge(DEFAULTS, override)
        self.weights: Dict[str, float] = cfg["dimension_weights"]
        check_weights(self.weights, "health.dimension_weights")
        self.thresholds: Dict[str, Dict[str, float]] = cfg["segment_thresholds"]
        self.benchmarks: Dict[str, Dict[str, float]] = cfg["segment_benchmarks"]
        self.sentiment: Dict[str, float] = cfg["renewal_sentiment_scores"]
        self.trend_band: float = float(cfg["trend_band"])
        self.custom = bool(override)

    def bench(self, segment: str) -> Dict[str, float]:
        return self.benchmarks.get(segment, self.benchmarks["mid-market"])

    def classify(self, score: float, segment: str) -> str:
        floors = self.thresholds.get(segment, self.thresholds["mid-market"])
        if score >= floors["green"]:
            return "green"
        if score >= floors["yellow"]:
            return "yellow"
        return "red"

    def trend(self, current: float, previous: Any) -> str:
        if previous is None or isinstance(previous, bool) or not isinstance(previous, (int, float)):
            return "no_data"
        diff = current - previous
        if diff > self.trend_band:
            return "improving"
        if diff < -self.trend_band:
            return "declining"
        return "stable"


# ---------------------------------------------------------------------------
# Dimension scoring (each returns score 0-100 and recommendations)
# ---------------------------------------------------------------------------


def ratio_score(actual: float, target: float) -> float:
    return clamp(safe_divide(actual, target) * 100)


def inverse_score(actual: float, maximum: float) -> float:
    return clamp((1.0 - safe_divide(actual, maximum)) * 100)


def score_usage(data: Dict[str, Any], b: Dict[str, float]) -> Tuple[float, List[str]]:
    recs: List[str] = []
    login = ratio_score(num(data, "login_frequency"), b["login_frequency_target"])
    adoption = ratio_score(num(data, "feature_adoption"), b["feature_adoption_target"])
    dau_mau = ratio_score(num(data, "dau_mau_ratio"), b["dau_mau_target"])
    score = round(login * 0.35 + adoption * 0.40 + dau_mau * 0.25, 1)
    if login < 60:
        recs.append("Login frequency below target: schedule a product engagement session")
    if adoption < 50:
        recs.append("Feature adoption is low: offer a guided walkthrough of unused core features")
    if dau_mau < 50:
        recs.append("DAU/MAU indicates shallow usage: investigate stickiness barriers")
    return score, recs


def score_engagement(data: Dict[str, Any], b: Dict[str, float]) -> Tuple[float, List[str]]:
    recs: List[str] = []
    tickets = inverse_score(num(data, "support_ticket_volume"), b["support_ticket_volume_max"])
    attendance = ratio_score(num(data, "meeting_attendance"), b["meeting_attendance_target"])
    nps_raw = num(data, "nps_score", 5.0)
    csat_raw = num(data, "csat_score", 3.0)
    nps = ratio_score(nps_raw, b["nps_target"])
    csat = ratio_score(csat_raw, b["csat_target"])
    score = round(tickets * 0.20 + attendance * 0.30 + nps * 0.25 + csat * 0.25, 1)
    if attendance < 60:
        recs.append("Meeting attendance is low: re-evaluate meeting cadence and agenda value")
    if nps_raw < 7:
        recs.append("NPS below 7: run a feedback deep-dive with the customer")
    if csat_raw < 3.5:
        recs.append("CSAT critically low: escalate to support leadership")
    return score, recs


def score_support(data: Dict[str, Any], b: Dict[str, float]) -> Tuple[float, List[str]]:
    recs: List[str] = []
    open_tix = num(data, "open_tickets")
    esc_rate = num(data, "escalation_rate")
    res_hours = num(data, "avg_resolution_hours")
    score = round(
        inverse_score(open_tix, b["open_tickets_max"]) * 0.35
        + inverse_score(esc_rate, b["escalation_rate_max"]) * 0.35
        + inverse_score(res_hours, b["avg_resolution_hours_max"]) * 0.30,
        1,
    )
    if open_tix > b["open_tickets_max"] * 0.5:
        recs.append("Open ticket count elevated: prioritise resolution of this account's queue")
    if esc_rate > b["escalation_rate_max"] * 0.5:
        recs.append("Escalation rate high: review support process for this account")
    if res_hours > b["avg_resolution_hours_max"] * 0.5:
        recs.append("Resolution time above half the segment maximum: engage support leadership")
    return score, recs


def score_relationship(data: Dict[str, Any], b: Dict[str, float],
                       sentiment_scores: Dict[str, float]) -> Tuple[float, List[str]]:
    recs: List[str] = []
    exec_score = ratio_score(num(data, "executive_sponsor_engagement"), b["exec_sponsor_target"])
    threading = num(data, "multi_threading_depth", 1.0)
    thread_score = ratio_score(threading, b["multi_threading_target"])
    raw = data.get("renewal_sentiment") if isinstance(data, dict) else None
    sentiment = raw.lower() if isinstance(raw, str) else "unknown"
    sentiment_score = sentiment_scores.get(sentiment, sentiment_scores["unknown"])
    score = round(exec_score * 0.35 + thread_score * 0.30 + sentiment_score * 0.35, 1)
    if exec_score < 50:
        recs.append("Executive sponsor engagement weak: schedule an executive alignment meeting")
    if threading < 2:
        recs.append("Single-threaded relationship: add contacts across departments")
    if sentiment == "negative":
        recs.append("Renewal sentiment negative: open a save plan (pricing or concessions need human approval)")
    return score, recs


def calculate(customer: Dict[str, Any], model: Model) -> Dict[str, Any]:
    segment = normalize_segment(customer.get("segment")) or "mid-market"
    b = model.bench(segment)
    usage, r1 = score_usage(customer.get("usage") or {}, b)
    engagement, r2 = score_engagement(customer.get("engagement") or {}, b)
    support, r3 = score_support(customer.get("support") or {}, b)
    relationship, r4 = score_relationship(customer.get("relationship") or {}, b, model.sentiment)
    scores = {"usage": usage, "engagement": engagement, "support": support, "relationship": relationship}
    overall = round(sum(scores[k] * model.weights[k] for k in scores), 1)
    classification = model.classify(overall, segment)

    prev = customer.get("previous_period") or {}
    trends = {k: model.trend(v, prev.get(f"{k}_score")) for k, v in scores.items()}
    trends["overall"] = model.trend(overall, prev.get("overall_score"))

    result: Dict[str, Any] = {
        "customer_id": customer.get("customer_id", "unknown"),
        "name": customer.get("name", "Unknown"),
        "segment": segment,
        "arr": num(customer, "arr"),
        "overall_score": overall,
        "classification": classification,
        "follow_up_priority": PRIORITY_MATRIX.get((classification, trends["overall"]), "standard"),
        "dimensions": {
            k: {"score": v, "weight": f"{model.weights[k]:.0%}", "classification": model.classify(v, segment)}
            for k, v in scores.items()
        },
        "trends": trends,
        "recommendations": r1 + r2 + r3 + r4,
    }
    result.update(review_flags(customer, REQUIRED_FIELDS))
    return result


# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------


def summary(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    total = len(results)
    return {
        "total_customers": total,
        "average_score": round(safe_divide(sum(r["overall_score"] for r in results), total), 1),
        "green_count": sum(1 for r in results if r["classification"] == "green"),
        "yellow_count": sum(1 for r in results if r["classification"] == "yellow"),
        "red_count": sum(1 for r in results if r["classification"] == "red"),
        "records_needing_review": sum(1 for r in results if r["needs_human_review"]),
    }


def format_json(results: List[Dict[str, Any]], model: Model) -> str:
    return json.dumps({
        "report": "customer_health_scores",
        "methodology": "custom" if model.custom else "defaults",
        "note": DEFAULTS_NOTE,
        "summary": summary(results),
        "customers": results,
    }, indent=2)


def format_text(results: List[Dict[str, Any]], model: Model) -> str:
    s = summary(results)
    arrow = {"improving": "+", "declining": "-", "stable": "=", "no_data": "?"}
    lines = ["=" * 72, "CUSTOMER HEALTH SCORE REPORT", "=" * 72,
             f"Methodology: {'custom config' if model.custom else 'defaults (illustrative until confirmed)'}", "",
             f"Portfolio: {s['total_customers']} customers | average {s['average_score']}/100",
             f"  Green {s['green_count']} | Yellow {s['yellow_count']} | Red {s['red_count']}",
             f"  Records needing human review (incomplete data): {s['records_needing_review']}", ""]
    for r in results:
        lines += ["-" * 72,
                  f"Customer: {r['name']} ({r['customer_id']})",
                  f"Segment: {r['segment']} | ARR: {money(r['arr'])}",
                  f"Overall: {r['overall_score']}/100 [{LABELS[r['classification']]}] "
                  f"| trend {r['trends']['overall']} | follow-up priority {r['follow_up_priority']}"]
        if r["needs_human_review"]:
            lines.append("  DATA INCOMPLETE, confirm before classifying: " + "; ".join(r["missing_fields"]))
        lines.append("  Dimensions:")
        for name, d in r["dimensions"].items():
            lines.append(f"    {name:13s} {d['score']:6.1f}/100 ({d['weight']}) [{LABELS[d['classification']]}] "
                         f"{arrow[r['trends'][name]]} {r['trends'][name]}")
        if r["recommendations"]:
            lines.append("  Recommendations:")
            lines += [f"    {i}. {rec}" for i, rec in enumerate(r["recommendations"], 1)]
        lines.append("")
    lines += ["=" * 72, DEFAULTS_NOTE]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Weighted customer health scores with trend and data-completeness flags.")
    parser.add_argument("input_file", help="JSON file shaped {\"customers\": [...]} (see references/input-schema.md)")
    parser.add_argument("--format", choices=["text", "json"], default="text", dest="output_format")
    parser.add_argument("--config", help="Optional JSON config; section 'health' overrides weights, thresholds, benchmarks")
    parser.add_argument("--strict", action="store_true", help="Exit 2 when any record has missing or unknown inputs")
    args = parser.parse_args()

    model = Model(load_config(args.config, "health"))
    results = [calculate(c, model) for c in load_customers(args.input_file)]
    print(format_json(results, model) if args.output_format == "json" else format_text(results, model))
    if args.strict and any(r["needs_human_review"] for r in results):
        sys.exit(2)


if __name__ == "__main__":
    main()
