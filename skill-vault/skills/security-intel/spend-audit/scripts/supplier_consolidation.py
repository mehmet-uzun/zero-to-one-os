#!/usr/bin/env python3
"""
supplier_consolidation.py - duplicate-function clusters and a risk-flagged consolidation plan.

Input: suppliers with category, annual spend, criticality tier, contract term, number of
integrations with other systems, switching cost estimate, absorption cost (extra annual
cost at the surviving supplier to take over the work), renewal date and whether a
break-glass (72-hour contingency) plan is documented for that supplier.

Output: markdown plan that
  - clusters suppliers by category (two or more suppliers = duplicate-function candidate)
  - proposes a surviving supplier per cluster
  - REFUSES single-source consolidation for tier-1 clusters (a tier-1 member, or a category
    the profile treats as tier-1) unless the survivor has a documented break-glass plan
  - nets savings: losers' spend - absorption cost at the survivor - migration cost
  - shows payback months on the migration cost
  - lists renewal months with 3+ contracts (no negotiation leverage) and a renewal calendar

Usage:
  python3 supplier_consolidation.py --sample
  python3 supplier_consolidation.py --input suppliers.json --profile scaleup --output plan.md
      [--min-net 10000] [--renewal-threshold 3]

Stdlib only. Deterministic.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any

PROFILE_TIER1_CATEGORIES: dict[str, list[str]] = {
    "tech-startup": ["Cloud Infrastructure", "Data Warehouse", "Security Tooling", "CRM Platform"],
    "scaleup": ["Cloud Infrastructure", "CRM Platform", "HRIS / Payroll", "Data Warehouse"],
    "enterprise": ["Cloud Infrastructure", "HRIS / Payroll", "Business Insurance", "Outside Counsel"],
    "services": ["CRM Platform", "Outside Counsel", "Contractor / Freelance"],
    "manufacturing": ["Endpoint Devices", "Business Insurance", "Utilities"],
}


def _parse_date(d: Any) -> date | None:
    if not d:
        return None
    try:
        return datetime.strptime(str(d)[:10], "%Y-%m-%d").date()
    except ValueError:
        return None


@dataclass
class Supplier:
    name: str
    category: str
    annual_spend: float
    criticality: str  # tier-1 | tier-2 | tier-3
    contract_term_months: int
    integrations: int
    switching_cost: float
    absorption_cost: float
    renewal_date: date | None
    break_glass: bool
    currency: str

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "Supplier":
        return cls(
            name=str(d.get("name", "")),
            category=str(d.get("category") or "Uncategorized"),
            annual_spend=float(d.get("annual_spend", 0.0)),
            criticality=str(d.get("criticality", "tier-3")).lower(),
            contract_term_months=int(d.get("contract_term_months", 12)),
            integrations=int(d.get("integration_count_with_other_systems", 0)),
            switching_cost=float(d.get("switching_cost_estimate", 0.0)),
            absorption_cost=float(d.get("absorption_cost_estimate", 0.0)),
            renewal_date=_parse_date(d.get("renewal_date")),
            break_glass=bool(d.get("break_glass_documented", False)),
            currency=str(d.get("currency", "USD")).upper(),
        )


@dataclass
class Recommendation:
    category: str
    members: list[Supplier]
    winner: Supplier
    losers: list[Supplier]
    gross_savings: float
    absorption: float
    migration_cost: float
    net_y1: float
    payback_months: float | None
    risk: str  # OK | TIER1_NO_BREAKGLASS | LOW_SAVINGS | NO_SAVINGS
    rationale: str
    missing_switching_cost: list[str]


def clusters(suppliers: list[Supplier]) -> dict[str, list[Supplier]]:
    by_cat: dict[str, list[Supplier]] = {}
    for s in suppliers:
        by_cat.setdefault(s.category, []).append(s)
    return {c: m for c, m in by_cat.items() if len(m) >= 2}


def pick_winner(members: list[Supplier]) -> Supplier:
    """Highest-spend tier-1 member survives; otherwise the most integrated one
    (ties: lowest switching cost, then highest spend)."""
    tier1 = [m for m in members if m.criticality == "tier-1"]
    if tier1:
        return max(tier1, key=lambda m: m.annual_spend)
    return max(members, key=lambda m: (m.integrations, -m.switching_cost, m.annual_spend))


def build(suppliers: list[Supplier], profile: str, min_net: float, cur: str) -> list[Recommendation]:
    tier1_cats = set(PROFILE_TIER1_CATEGORIES.get(profile, []))
    recs = []
    for cat, members in clusters(suppliers).items():
        winner = pick_winner(members)
        losers = [m for m in members if m is not winner]
        gross = sum(m.annual_spend for m in losers)
        absorb = sum(m.absorption_cost for m in losers)
        migration = sum(m.switching_cost for m in losers)
        annual_net = gross - absorb
        net_y1 = annual_net - migration
        payback = (migration / (annual_net / 12)) if annual_net > 0 else None
        tier1 = any(m.criticality == "tier-1" for m in members) or cat in tier1_cats
        missing = [m.name for m in losers if m.switching_cost <= 0]

        if tier1 and not winner.break_glass:
            risk = "TIER1_NO_BREAKGLASS"
            why = ("DO NOT CONSOLIDATE: tier-1 cluster and the surviving supplier has no documented "
                   "break-glass plan. Write and test a 72-hour contingency (fallback supplier, who "
                   "switches, data export path, contractual exit) first, then rerun.")
        elif annual_net <= 0:
            risk = "NO_SAVINGS"
            why = ("No saving: absorbing the offboarded work at the survivor costs as much as the spend "
                   "removed. Keep the cluster or renegotiate instead.")
        elif net_y1 < min_net:
            risk = "LOW_SAVINGS"
            pb = f"{payback:.1f}" if payback is not None else "n/a"
            why = (f"Defer: net year-1 saving {net_y1:,.0f} {cur} is below the {min_net:,.0f} {cur} bar "
                   f"(migration payback {pb} months). Revisit at the next renewal or if integration "
                   "debt or supplier risk justifies it.")
        else:
            risk = "OK"
            why = (f"Consolidate to {winner.name}; offboard {len(losers)} supplier(s). Net year-1 saving "
                   f"{net_y1:,.0f} {cur} (removed {gross:,.0f} - absorption {absorb:,.0f} - migration "
                   f"{migration:,.0f}).")
        if missing:
            why += (" Switching cost is missing for: " + ", ".join(missing) +
                    "; the saving is overstated until it is estimated.")
        recs.append(Recommendation(cat, members, winner, losers, gross, absorb, migration, net_y1,
                                   payback, risk, why, missing))
    recs.sort(key=lambda r: -r.net_y1)
    return recs


def renewal_months(suppliers: list[Supplier]) -> dict[str, list[Supplier]]:
    by_month: dict[str, list[Supplier]] = {}
    for s in suppliers:
        if s.renewal_date is not None:
            by_month.setdefault(s.renewal_date.strftime("%Y-%m"), []).append(s)
    return by_month


BADGE = {"OK": "RECOMMEND", "TIER1_NO_BREAKGLASS": "DO NOT CONSOLIDATE",
         "LOW_SAVINGS": "DEFER", "NO_SAVINGS": "NO SAVING"}


def render(profile, suppliers, recs, months, threshold, cur) -> str:
    total = sum(s.annual_spend for s in suppliers)
    ok_net = sum(r.net_y1 for r in recs if r.risk == "OK")
    L = [f"# Supplier consolidation plan ({profile} profile)\n",
         f"- **Suppliers analyzed:** {len(suppliers)}",
         f"- **Total annual spend:** {total:,.0f} {cur}",
         f"- **Duplicate-function clusters:** {len(recs)}",
         f"- **Net year-1 saving, recommended clusters only:** {ok_net:,.0f} {cur}"]
    if recs and all(r.absorption == 0 for r in recs):
        L.append("- **Assumption:** absorption_cost_estimate is 0 everywhere, so the survivor is assumed "
                 "to take over the work at no extra cost (check seat and usage tiers)")
    L.append("")
    if not recs:
        L.append("No duplicate-function clusters found.\n")
    else:
        L.append("## Recommendations (ranked by net year-1 saving)\n")
        for r in recs:
            L.append(f"### {r.category}: {BADGE[r.risk]}\n")
            L.append("**Cluster:** " + ", ".join(
                f"{m.name} ({m.annual_spend:,.0f} {cur}, {m.criticality}, {m.integrations} integrations)"
                for m in r.members))
            L.append(f"\n**Proposed survivor:** {r.winner.name} "
                     f"(break-glass plan: {'yes' if r.winner.break_glass else 'no'})")
            L.append("\n**Offboard:** " + ", ".join(m.name for m in r.losers))
            pb = f"{r.payback_months:.1f} months" if r.payback_months is not None else "n/a"
            L.append(f"\n- Spend removed: {r.gross_savings:,.0f} {cur}")
            L.append(f"- Absorption cost at survivor: {r.absorption:,.0f} {cur}/yr")
            L.append(f"- Migration cost: {r.migration_cost:,.0f} {cur}")
            L.append(f"- **Net year-1 saving: {r.net_y1:,.0f} {cur}** (payback {pb})")
            L.append(f"- Risk flag: `{r.risk}`")
            L.append(f"\n{r.rationale}\n")
        L.append("Offboarding checklist per offboarded supplier: cancel auto-renew in writing, export "
                 "then delete data, revoke API keys and integrations, rotate shared credentials, "
                 "remove user accounts and SSO apps, confirm the final invoice.\n")

    clustered = {m: s for m, s in months.items() if len(s) >= threshold}
    L.append(f"## Renewal clusters ({threshold}+ renewals in one month)\n")
    if not clustered:
        L.append("None. Negotiation leverage is preserved.\n")
    else:
        for month, members in sorted(clustered.items()):
            L.append(f"### {month}: {len(members)} renewals, "
                     f"{sum(m.annual_spend for m in members):,.0f} {cur}\n")
            for m in sorted(members, key=lambda x: -x.annual_spend):
                L.append(f"- {m.name} ({m.category}): {m.annual_spend:,.0f} {cur}, renews {m.renewal_date}")
            L.append("")
        L.append("Action: stagger renewals. At the next renewal negotiate term length deliberately "
                 "(for example 18, 6 and 12 months) so the calendar spreads out for good. Get one "
                 "competing quote before any large renewal.\n")

    if months:
        L.append("## Renewal calendar\n")
        L.append("| Month | Renewals | Spend |")
        L.append("|---|---:|---:|")
        for month, members in sorted(months.items()):
            L.append(f"| {month} | {len(members)} | {sum(m.annual_spend for m in members):,.0f} {cur} |")
        L.append("")

    L.append("## Action summary\n")
    for key, label in [("OK", "Proceed now"), ("TIER1_NO_BREAKGLASS", "Blocked on a break-glass plan"),
                       ("LOW_SAVINGS", "Defer"), ("NO_SAVINGS", "No saving")]:
        cats = [r.category for r in recs if r.risk == key]
        L.append(f"- **{label} ({len(cats)}):** " + (", ".join(cats) or "-"))
    return "\n".join(L)


SAMPLE_INPUT: list[dict[str, Any]] = [
    {"name": "Monitoring vendor A", "category": "Monitoring / Observability", "annual_spend": 180000,
     "criticality": "tier-2", "integration_count_with_other_systems": 12, "switching_cost_estimate": 80000,
     "renewal_date": "2026-09-15", "break_glass_documented": False},
    {"name": "Monitoring vendor B", "category": "Monitoring / Observability", "annual_spend": 90000,
     "criticality": "tier-2", "integration_count_with_other_systems": 4, "switching_cost_estimate": 25000,
     "absorption_cost_estimate": 20000, "renewal_date": "2026-09-30", "break_glass_documented": False},
    {"name": "Monitoring vendor C", "category": "Monitoring / Observability", "annual_spend": 45000,
     "criticality": "tier-2", "integration_count_with_other_systems": 6, "switching_cost_estimate": 18000,
     "absorption_cost_estimate": 10000, "renewal_date": "2026-09-22", "break_glass_documented": False},
    {"name": "Card provider", "category": "Expense / Spend Management", "annual_spend": 30000,
     "criticality": "tier-3", "integration_count_with_other_systems": 8, "switching_cost_estimate": 15000,
     "renewal_date": "2026-09-10", "break_glass_documented": True},
    {"name": "Expense app", "category": "Expense / Spend Management", "annual_spend": 12000,
     "criticality": "tier-3", "integration_count_with_other_systems": 2, "switching_cost_estimate": 5000,
     "renewal_date": "2026-09-05", "break_glass_documented": True},
    {"name": "Email tool A", "category": "Email Marketing Platform", "annual_spend": 36000,
     "criticality": "tier-1", "integration_count_with_other_systems": 10, "switching_cost_estimate": 25000,
     "renewal_date": "2026-11-15", "break_glass_documented": False},
    {"name": "Email tool B", "category": "Email Marketing Platform", "annual_spend": 3000,
     "criticality": "tier-3", "integration_count_with_other_systems": 1, "switching_cost_estimate": 2000,
     "renewal_date": "2026-03-15", "break_glass_documented": False},
    {"name": "Email tool C", "category": "Email Marketing Platform", "annual_spend": 50000,
     "criticality": "tier-2", "integration_count_with_other_systems": 5, "switching_cost_estimate": 15000,
     "renewal_date": "2026-04-30", "break_glass_documented": False},
    {"name": "Cloud provider", "category": "Cloud Infrastructure", "annual_spend": 720000,
     "criticality": "tier-1", "contract_term_months": 36, "integration_count_with_other_systems": 40,
     "switching_cost_estimate": 600000, "renewal_date": "2027-03-31", "break_glass_documented": True},
]


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--input", help="JSON list of supplier records")
    p.add_argument("--profile", default="tech-startup", choices=sorted(PROFILE_TIER1_CATEGORIES))
    p.add_argument("--min-net", type=float, default=10000.0,
                   help="net year-1 saving below this is DEFER (default 10000)")
    p.add_argument("--renewal-threshold", type=int, default=3,
                   help="renewals in one month that count as a cluster (default 3)")
    p.add_argument("--output", help="write markdown here instead of stdout")
    p.add_argument("--sample", action="store_true", help="run on built-in sample data")
    a = p.parse_args(argv)
    if a.sample:
        data = SAMPLE_INPUT
    elif a.input:
        try:
            data = json.loads(Path(a.input).read_text())
        except Exception as e:  # noqa: BLE001
            print(f"error reading {a.input}: {e}", file=sys.stderr)
            return 2
    else:
        p.print_help()
        return 0
    suppliers = [Supplier.from_dict(d) for d in data]
    currencies = sorted({s.currency for s in suppliers})
    if len(currencies) > 1:
        print(f"error: mixed currencies {currencies}; convert to one currency first", file=sys.stderr)
        return 2
    cur = currencies[0] if currencies else "USD"
    recs = build(suppliers, a.profile, a.min_net, cur)
    md = render(a.profile, suppliers, recs, renewal_months(suppliers), a.renewal_threshold, cur)
    if a.output:
        Path(a.output).write_text(md)
        print(f"wrote {a.output}")
    else:
        print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
