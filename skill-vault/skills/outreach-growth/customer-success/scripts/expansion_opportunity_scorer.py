#!/usr/bin/env python3
"""Expansion opportunity scorer.

Finds seat expansion, next-tier upsell, module cross-sell and department
expansion opportunities, estimates incremental ARR for each, ranks them by
revenue versus effort, and (with --health) gates them on account health.

Usage:
    python3 expansion_opportunity_scorer.py customers.json
    python3 expansion_opportunity_scorer.py customers.json --health health.json --format json
    python3 expansion_opportunity_scorer.py customers.json --config cs_config.json --strict

--health takes the JSON output of health_score_calculator.py.
Revenue figures are estimates from configurable assumptions, never quotes or prices.
Exit codes: 0 ok, 1 input or config error, 2 --strict and at least one record is incomplete.
"""

import argparse
import json
import os
import sys
from typing import Any, Dict, List, Optional, Tuple

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cs_common import (  # noqa: E402
    DEFAULTS_NOTE, clamp, deep_merge, load_config, load_customers, load_json, money,
    normalize_segment, num, review_flags, safe_divide,
)

# ---------------------------------------------------------------------------
# Defaults (illustrative; override with --config, section "expansion")
# ---------------------------------------------------------------------------

DEFAULTS: Dict[str, Any] = {
    # Price multiplier of each plan tier relative to the lowest tier
    "tier_uplift": {"starter": 1.0, "professional": 1.8, "enterprise": 3.0, "enterprise_plus": 4.5},
    # Module list price as a fraction of current ARR (0 = included in base)
    "module_revenue_fraction": {
        "core_platform": 0.00, "analytics_module": 0.15, "integrations_module": 0.12, "api_access": 0.10,
        "advanced_reporting": 0.18, "security_module": 0.20, "automation_module": 0.15,
        "collaboration_module": 0.10, "data_export": 0.08, "custom_workflows": 0.22,
        "sso_module": 0.08, "audit_module": 0.10,
    },
    "default_module_fraction": 0.10,
    "seat_utilisation_trigger": 0.90,
    "seat_growth_factor": {"enterprise": 0.25, "mid-market": 0.20, "smb": 0.15},
    "new_department_discount": 0.8,
    "effort_multiplier": {"low": 3.0, "medium": 2.0, "high": 1.0},
    # Revenue that maps to a priority sub-score of 100; set to your typical large deal
    "priority_revenue_cap": 200000,
}

REQUIRED_FIELDS = [
    "arr",
    "contract.licensed_seats", "contract.active_seats", "contract.plan_tier", "contract.available_tiers",
    "product_usage", "departments.current", "departments.potential",
]
# An empty list here is a valid answer ("no departments" / "no potential departments")
ALLOW_EMPTY = ["departments.current", "departments.potential"]

READINESS = {
    "green": "ready",
    "yellow": "caution: confirm value before pitching",
    "red": "fix health first: no expansion pitch",
}
NO_HEALTH = "unknown: no health result"
UNCONFIRMED = "unconfirmed: health data incomplete"
READINESS_ORDER = {"ready": 0, "caution: confirm value before pitching": 1, UNCONFIRMED: 2, NO_HEALTH: 2,
                   "fix health first: no expansion pitch": 3}


class Model:
    def __init__(self, override: Dict[str, Any]):
        cfg = deep_merge(DEFAULTS, override)
        self.tier_uplift: Dict[str, float] = {k.lower(): float(v) for k, v in cfg["tier_uplift"].items()}
        self.module_fraction: Dict[str, float] = {k.lower(): float(v) for k, v in cfg["module_revenue_fraction"].items()}
        self.default_module_fraction = float(cfg["default_module_fraction"])
        self.seat_trigger = float(cfg["seat_utilisation_trigger"])
        self.seat_growth: Dict[str, float] = cfg["seat_growth_factor"]
        self.dept_discount = float(cfg["new_department_discount"])
        self.effort_mult: Dict[str, float] = cfg["effort_multiplier"]
        self.revenue_cap = float(cfg["priority_revenue_cap"])
        self.custom = bool(override)

    def priority(self, revenue: float, effort: str) -> float:
        """Higher = better: revenue sub-score (0-100 against the cap) times effort multiplier."""
        rev_score = clamp(safe_divide(revenue, self.revenue_cap) * 100)
        return round(rev_score * self.effort_mult.get(effort, 1.0), 1)


def seat_expansion(arr: float, licensed: float, active: float, segment: str,
                   m: Model) -> Optional[Dict[str, Any]]:
    if licensed <= 0:
        return None
    util = safe_divide(active, licensed)
    if util < m.seat_trigger:
        return None
    factor = float(m.seat_growth.get(segment, 0.15))
    revenue = round(arr * factor, 0)
    return {
        "type": "expansion", "category": "seat_expansion", "estimated_revenue": revenue, "effort": "low",
        "rationale": f"Seat utilisation {util:.0%} (trigger {m.seat_trigger:.0%}): "
                     f"about {int(licensed * factor)} more seats",
    }


def tier_upgrade(arr: float, current: str, available: List[Any], m: Model) -> Optional[Dict[str, Any]]:
    """Recommend the next tier above the current one (never skip tiers), whatever the list order."""
    cur_mult = m.tier_uplift.get(current)
    if cur_mult is None:
        return None
    higher = [(m.tier_uplift[t.lower()], t) for t in available
              if isinstance(t, str) and m.tier_uplift.get(t.lower(), 0) > cur_mult]
    if not higher:
        return None
    target_mult, target = min(higher)
    incremental = round(safe_divide(arr, cur_mult) * target_mult - arr, 0)
    if incremental <= 0:
        return None
    return {
        "type": "upsell", "category": "tier_upgrade", "target_tier": target, "estimated_revenue": incremental,
        "effort": "medium", "rationale": f"Next tier {current} -> {target} adds about {money(incremental)} ARR",
    }


def module_cross_sell(arr: float, usage: Dict[str, Any], m: Model) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    for name, data in usage.items():
        if not isinstance(data, dict) or data.get("adopted", False):
            continue  # adopted-but-underused modules need enablement, not a sales motion
        fraction = m.module_fraction.get(name.lower(), m.default_module_fraction)
        if fraction <= 0:
            continue
        revenue = round(arr * fraction, 0)
        out.append({
            "type": "cross_sell", "category": "module_cross_sell", "module": name,
            "estimated_revenue": revenue, "effort": "low",
            "rationale": f"Module {name} not adopted: about {money(revenue)} ARR",
        })
    return out


def department_expansion(arr: float, current: List[Any], potential: List[Any], m: Model) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    have = {str(d).lower() for d in current}
    per_dept = safe_divide(arr, max(len(current), 1))
    for dept in potential:
        if str(dept).lower() in have:
            continue
        revenue = round(per_dept * m.dept_discount, 0)
        out.append({
            "type": "expansion", "category": "department_expansion", "department": dept,
            "estimated_revenue": revenue, "effort": "high",
            "rationale": f"Expand to {dept}: about {money(revenue)} ARR (average per current department, discounted)",
        })
    return out


def health_index(path: Optional[str]) -> Dict[str, Dict[str, Any]]:
    """Map customer_id -> {classification, needs_human_review} from a health_score_calculator JSON report."""
    if not path:
        return {}
    data = load_json(path)
    rows = data.get("customers", []) if isinstance(data, dict) else []
    return {
        str(r.get("customer_id")): {
            "classification": r.get("classification"),
            "needs_human_review": r.get("needs_human_review") is True,
        }
        for r in rows if isinstance(r, dict)
    }


def readiness_for(row: Optional[Dict[str, Any]]) -> str:
    """Expansion readiness from one health row; a class built on incomplete data is not trusted."""
    if not row or row.get("classification") not in READINESS:
        return NO_HEALTH
    if row.get("needs_human_review"):
        return UNCONFIRMED
    return READINESS[row["classification"]]


def analyse(customer: Dict[str, Any], m: Model, health: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    arr = num(customer, "arr")
    segment = normalize_segment(customer.get("segment")) or "mid-market"
    contract = customer.get("contract") or {}
    usage = customer.get("product_usage") or {}
    depts = customer.get("departments") or {}
    licensed = num(contract, "licensed_seats")
    active = num(contract, "active_seats")
    current_tier = str(contract.get("plan_tier") or "").lower()
    current_depts = depts.get("current") or []
    potential_depts = depts.get("potential") or []

    opps: List[Dict[str, Any]] = []
    for opp in (seat_expansion(arr, licensed, active, segment, m),
                tier_upgrade(arr, current_tier, contract.get("available_tiers") or [], m)):
        if opp:
            opps.append(opp)
    opps += module_cross_sell(arr, usage, m)
    opps += department_expansion(arr, current_depts, potential_depts, m)
    for opp in opps:
        opp["priority_score"] = m.priority(opp["estimated_revenue"], opp["effort"])
    opps.sort(key=lambda o: o["priority_score"], reverse=True)

    adopted = [d for d in usage.values() if isinstance(d, dict) and d.get("adopted", False)]
    underused = sorted(name for name, d in usage.items()
                       if isinstance(d, dict) and d.get("adopted", False) and num(d, "usage_pct") < 30)
    health_row = health.get(str(customer.get("customer_id"))) if health else None
    cls = health_row.get("classification") if health_row else None
    readiness = readiness_for(health_row)

    result: Dict[str, Any] = {
        "customer_id": customer.get("customer_id", "unknown"),
        "name": customer.get("name", "Unknown"),
        "segment": segment,
        "arr": arr,
        "health_classification": cls,
        "expansion_readiness": readiness,
        "adoption_summary": {
            "total_modules": len(usage),
            "adopted_modules": len(adopted),
            "adoption_rate": round(safe_divide(len(adopted), len(usage)) * 100, 1),
            "avg_usage_pct": round(safe_divide(sum(num(d, "usage_pct") for d in adopted), max(len(adopted), 1)), 1),
            "underused_modules_needing_enablement": underused,
            "seat_utilisation": round(safe_divide(active, max(licensed, 1)) * 100, 1),
            "current_tier": current_tier,
            "departments_covered": len(current_depts),
            "departments_potential": len(potential_depts),
        },
        "total_estimated_revenue": round(sum(o["estimated_revenue"] for o in opps), 0),
        "opportunity_count": len(opps),
        "opportunities": opps,
    }
    result.update(review_flags(customer, REQUIRED_FIELDS, ALLOW_EMPTY))
    if current_tier and current_tier not in m.tier_uplift:
        result["missing_fields"].append(f"contract.plan_tier ({current_tier!r} not in tier_uplift config)")
        result["data_complete"] = False
        result["needs_human_review"] = True
    return result


def ordered(results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return sorted(results, key=lambda r: (READINESS_ORDER.get(r["expansion_readiness"], 2),
                                          -r["total_estimated_revenue"]))


def summary(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    ready = [r for r in results if r["expansion_readiness"] == "ready"]
    return {
        "total_customers": len(results),
        "total_estimated_revenue": sum(r["total_estimated_revenue"] for r in results),
        "estimated_revenue_ready_accounts": sum(r["total_estimated_revenue"] for r in ready),
        "total_opportunities": sum(r["opportunity_count"] for r in results),
        "records_needing_review": sum(1 for r in results if r["needs_human_review"]),
    }


def format_json(results: List[Dict[str, Any]], m: Model) -> str:
    return json.dumps({
        "report": "expansion_opportunities",
        "methodology": "custom" if m.custom else "defaults",
        "note": DEFAULTS_NOTE + " Revenue figures are estimates, not prices or quotes.",
        "summary": summary(results),
        "customers": ordered(results),
    }, indent=2)


def format_text(results: List[Dict[str, Any]], m: Model) -> str:
    s = summary(results)
    lines = ["=" * 72, "EXPANSION OPPORTUNITY REPORT", "=" * 72,
             f"Methodology: {'custom config' if m.custom else 'defaults (illustrative until confirmed)'}", "",
             f"Portfolio: {s['total_customers']} customers | {s['total_opportunities']} opportunities",
             f"  Estimated expansion ARR (all): {money(s['total_estimated_revenue'])}",
             f"  Estimated expansion ARR (health-ready accounts): {money(s['estimated_revenue_ready_accounts'])}",
             f"  Records needing human review (incomplete data): {s['records_needing_review']}", ""]
    for r in ordered(results):
        a = r["adoption_summary"]
        lines += ["-" * 72,
                  f"Customer: {r['name']} ({r['customer_id']}) | Segment: {r['segment']} | ARR: {money(r['arr'])}",
                  f"Readiness: {r['expansion_readiness']}",
                  f"Estimated potential: {money(r['total_estimated_revenue'])} ({r['opportunity_count']} opportunities)",
                  f"  Modules {a['adopted_modules']}/{a['total_modules']} adopted ({a['adoption_rate']}%), "
                  f"avg usage {a['avg_usage_pct']}%, seats {a['seat_utilisation']}%, tier {a['current_tier'] or 'n/a'}, "
                  f"departments {a['departments_covered']} active / {a['departments_potential']} potential"]
        if a["underused_modules_needing_enablement"]:
            lines.append("  Enablement first (adopted, <30% usage): " + ", ".join(a["underused_modules_needing_enablement"]))
        if r["needs_human_review"]:
            lines.append("  DATA INCOMPLETE, confirm before ranking: " + "; ".join(r["missing_fields"]))
        if r["opportunities"]:
            lines.append("  Opportunities (by priority):")
            for i, o in enumerate(r["opportunities"], 1):
                lines.append(f"    {i}. [{o['type']}] {o['category'].replace('_', ' ')} | est. {money(o['estimated_revenue'])}"
                             f" | effort {o['effort']} | priority {o['priority_score']}")
                lines.append(f"       {o['rationale']}")
        else:
            lines.append("  No expansion opportunities found.")
        lines.append("")
    lines += ["=" * 72, DEFAULTS_NOTE + " Revenue figures are estimates, not prices or quotes."]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Rank expansion opportunities with revenue estimates and health gating.")
    parser.add_argument("input_file", help="JSON file shaped {\"customers\": [...]} (see references/input-schema.md)")
    parser.add_argument("--format", choices=["text", "json"], default="text", dest="output_format")
    parser.add_argument("--config", help="Optional JSON config; section 'expansion' overrides tier, module and seat assumptions")
    parser.add_argument("--health", help="JSON output of health_score_calculator.py, used to gate expansion readiness")
    parser.add_argument("--strict", action="store_true", help="Exit 2 when any record has missing or unknown inputs")
    args = parser.parse_args()

    model = Model(load_config(args.config, "expansion"))
    health = health_index(args.health)
    results = [analyse(c, model, health) for c in load_customers(args.input_file)]
    print(format_json(results, model) if args.output_format == "json" else format_text(results, model))
    if args.strict and any(r["needs_human_review"] for r in results):
        sys.exit(2)


if __name__ == "__main__":
    main()
