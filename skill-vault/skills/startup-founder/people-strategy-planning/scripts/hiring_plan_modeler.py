#!/usr/bin/env python3
"""Hiring plan modeler. Python 3 standard library only, no network access.

Builds a quarterly headcount plan from planned hires and computes, per hire and
in total: annual compensation, employer payroll tax, overhead, agency fee,
recurring fully loaded cost, cash first-year cost, the ramp productivity gap
and the in-year budget impact (fully loaded cost x share of the year left after
the start quarter). Flags plan risks: growth pace, quarter concentration,
revenue-per-employee drop, low-priority spend, missing business cases and
agency-fee exposure.

Usage:
  python3 hiring_plan_modeler.py                          # anonymous sample plan
  python3 hiring_plan_modeler.py --config plan.json       # your plan
  python3 hiring_plan_modeler.py --config plan.json --json
  python3 hiring_plan_modeler.py --export-template > plan.json
  python3 hiring_plan_modeler.py --config plan.json --export-csv > hires.csv
  python3 hiring_plan_modeler.py --config plan.json --currency EUR

All money values are annual amounts in the plan currency. Rates are fractions
(0.10 = 10%). Defaults that are applied are listed under "assumptions".
"""

import argparse
import csv
import io
import json
import re
import sys
from dataclasses import asdict, dataclass, field, fields

QUARTER_RE = re.compile(r"^Q([1-4])-(\d{4})$")


@dataclass
class HireTarget:
    """One planned hire."""
    role: str
    level: str                      # L1-L5, M1-M5 or your own scheme
    function: str                   # Engineering, Sales, Product, G&A, ...
    quarter: str                    # start quarter, "Q1-2027"
    base_salary: int                # annual
    bonus_pct: float = 0.0          # target bonus as share of base
    equity_annual: int = 0          # grant value at current equity fair value / vesting years
    benefits_annual: int = 0        # employer-paid benefits
    recruiter_fee_pct: float = 0.0  # agency fee as share of base (0 = internal hire)
    ramp_months: int = 3            # months to full productivity
    priority: str = "High"          # High / Medium / Low
    business_case: str = ""         # what revenue or risk the role addresses
    open_to_internal: bool = False


@dataclass
class HiringPlan:
    company: str
    plan_period: str
    current_headcount: int
    current_revenue: int = 0
    target_revenue: int = 0
    currency: str = "USD"
    employer_tax_rate: float = 0.0       # employer payroll taxes and social charges, share of cash pay
    overhead_rate: float = 0.25          # workspace, tools, onboarding, share of base
    ramp_productivity: float = 0.5       # average productivity during ramp (0-1)
    internal_recruiter_cost: int = 0     # fully loaded annual cost of an internal recruiter, if any
    hires: list = field(default_factory=list)


PLAN_DEFAULT_NOTES = {
    "employer_tax_rate": "Employer payroll tax not set: 0% assumed, so fully loaded cost is understated.",
    "overhead_rate": "Overhead (workspace, tools, onboarding) assumed at 25% of base.",
    "ramp_productivity": "Average productivity during ramp assumed at 50%.",
}
HIRE_DEFAULT_NOTES = {
    "benefits_annual": "employer-paid benefits not given (0 used)",
    "recruiter_fee_pct": "agency fee not given (internal hire assumed)",
    "ramp_months": "ramp not given (3 months used)",
}


# ---------------------------------------------------------------------------
# Computation
# ---------------------------------------------------------------------------

def parse_quarter(q):
    """'Q2-2027' -> (2027, 2)."""
    m = QUARTER_RE.match(str(q).strip().upper())
    if not m:
        raise ValueError(f"quarter must look like Q1-2027, got {q!r}")
    return int(m.group(2)), int(m.group(1))


def compute_hire_costs(hire, plan):
    base = hire.base_salary
    bonus = round(base * hire.bonus_pct)
    total_comp = base + bonus + hire.equity_annual + hire.benefits_annual
    payroll_tax = round((base + bonus) * plan.employer_tax_rate)
    overhead = round(base * plan.overhead_rate)
    recruiter_fee = round(base * hire.recruiter_fee_pct)
    run_rate = total_comp + payroll_tax + overhead
    ramp_gap = round(base * (hire.ramp_months / 12) * (1 - plan.ramp_productivity))
    year, q = parse_quarter(hire.quarter)
    share = (5 - q) / 4
    return {
        "base_salary": base,
        "target_bonus": bonus,
        "equity_annual": hire.equity_annual,
        "benefits": hire.benefits_annual,
        "total_comp": total_comp,
        "employer_payroll_tax": payroll_tax,
        "overhead": overhead,
        "recruiter_fee": recruiter_fee,
        "fully_loaded_annual": run_rate,
        "cash_first_year": run_rate + recruiter_fee,
        "ramp_productivity_gap": ramp_gap,
        "start_year": year,
        "share_of_start_year": share,
        "start_year_budget": round(run_rate * share) + recruiter_fee,
    }


def summarize_by_quarter(plan):
    quarters = sorted({h.quarter for h in plan.hires}, key=parse_quarter)
    out = {}
    running = plan.current_headcount
    for q in quarters:
        q_hires = [h for h in plan.hires if h.quarter == q]
        costs = [compute_hire_costs(h, plan) for h in q_hires]
        running += len(q_hires)
        out[q] = {
            "new_hires": len(q_hires),
            "headcount_end_of_quarter": running,
            "fully_loaded_annual_added": sum(c["fully_loaded_annual"] for c in costs),
            "cash_first_year": sum(c["cash_first_year"] for c in costs),
            "recruiter_fees": sum(c["recruiter_fee"] for c in costs),
        }
    return out


def summarize_by_function(plan):
    out = {}
    for h in plan.hires:
        c = compute_hire_costs(h, plan)
        f = out.setdefault(h.function, {"count": 0, "fully_loaded_annual": 0, "cash_first_year": 0, "roles": []})
        f["count"] += 1
        f["fully_loaded_annual"] += c["fully_loaded_annual"]
        f["cash_first_year"] += c["cash_first_year"]
        f["roles"].append(h.role)
    return out


def budget_by_year(plan):
    """Headcount budget = sum(fully loaded cost x share of year employed) + agency fees.

    Hires keep their full annual run rate in later years of a multi-year plan."""
    if not plan.hires:
        return {}
    costs = [(compute_hire_costs(h, plan), h) for h in plan.hires]
    years = sorted({c["start_year"] for c, _ in costs})
    out = {}
    for y in range(years[0], years[-1] + 1):
        total = 0
        for c, _ in costs:
            if c["start_year"] == y:
                total += c["start_year_budget"]
            elif c["start_year"] < y:
                total += c["fully_loaded_annual"]
        out[str(y)] = total
    return out


def compute_totals(plan):
    costs = [compute_hire_costs(h, plan) for h in plan.hires]
    n = len(plan.hires)
    final_hc = plan.current_headcount + n
    rpe_now = plan.current_revenue / plan.current_headcount if plan.current_headcount and plan.current_revenue else 0
    rpe_target = plan.target_revenue / final_hc if final_hc and plan.target_revenue else 0
    return {
        "total_hires": n,
        "final_headcount": final_hc,
        "headcount_growth_pct": round(n / plan.current_headcount * 100, 1) if plan.current_headcount else None,
        "total_comp_added": sum(c["total_comp"] for c in costs),
        "fully_loaded_annual_added": sum(c["fully_loaded_annual"] for c in costs),
        "cash_first_year": sum(c["cash_first_year"] for c in costs),
        "ramp_productivity_gap": sum(c["ramp_productivity_gap"] for c in costs),
        "recruiter_fees": sum(c["recruiter_fee"] for c in costs),
        "avg_fully_loaded_per_hire": round(sum(c["fully_loaded_annual"] for c in costs) / n) if n else 0,
        "revenue_per_employee_now": round(rpe_now),
        "revenue_per_employee_target": round(rpe_target),
    }


def assess_risks(plan, totals):
    risks = []
    growth = totals["headcount_growth_pct"]
    if growth is not None and growth > 80:
        risks.append(("HIGH", "Execution",
                      f"Headcount grows {growth:.0f}% in this plan. Culture and processes rarely scale this fast without breaking.",
                      "Stagger the later-quarter hires; confirm the first cohort is onboarded before the next wave."))
    elif growth is not None and growth > 50:
        risks.append(("MEDIUM", "Execution",
                      f"Headcount grows {growth:.0f}%: a significant scaling load.",
                      "Make sure onboarding capacity scales; assign a buddy to every hire."))

    counts = {}
    for h in plan.hires:
        counts[h.quarter] = counts.get(h.quarter, 0) + 1
    if counts:
        heavy_q, max_q = max(counts.items(), key=lambda kv: kv[1])
        if max_q > len(plan.hires) * 0.5 and max_q > 4:
            risks.append(("MEDIUM", "Hiring execution",
                          f"More than half of the hires ({max_q}) start in {heavy_q}; recruiting and onboarding bandwidth may not cover it.",
                          "Spread hires across quarters; open each pipeline 60-90 days before the target start date."))

    if totals["revenue_per_employee_now"] and totals["revenue_per_employee_target"]:
        now, tgt = totals["revenue_per_employee_now"], totals["revenue_per_employee_target"]
        if tgt < now * 0.7:
            risks.append(("HIGH", "Financial",
                          f"Revenue per employee falls from {fmt(now, plan.currency)} to {fmt(tgt, plan.currency)} ({(tgt / now - 1) * 100:.0f}%).",
                          "Check that the revenue model supports this headcount and that the target revenue is reachable with this team."))

    low = [h for h in plan.hires if str(h.priority).lower() == "low"]
    if low:
        lp_cost = sum(compute_hire_costs(h, plan)["cash_first_year"] for h in low)
        risks.append(("MEDIUM", "Prioritization",
                      f"{len(low)} low-priority hires cost {fmt(lp_cost, plan.currency)} in the first year.",
                      "Defer low-priority hires to protect runway; cut them first if the budget tightens."))

    no_case = [h.role for h in plan.hires if not str(h.business_case).strip()]
    if no_case:
        shown = ", ".join(no_case[:5]) + ("..." if len(no_case) > 5 else "")
        risks.append(("MEDIUM", "Governance",
                      f"{len(no_case)} hires have no written business case: {shown}.",
                      "Write one or two sentences per role: what revenue or risk it addresses and what happens if it stays unfilled."))

    fees = totals["recruiter_fees"]
    agency_hires = sum(1 for h in plan.hires if h.recruiter_fee_pct > 0)
    if plan.internal_recruiter_cost and fees > plan.internal_recruiter_cost:
        risks.append(("LOW", "Cost",
                      f"Agency fees ({fmt(fees, plan.currency)}) exceed the cost of an internal recruiter ({fmt(plan.internal_recruiter_cost, plan.currency)}).",
                      "Move volume roles to an internal recruiter; keep agencies for executive or niche searches."))
    elif not plan.internal_recruiter_cost and agency_hires >= 3:
        risks.append(("LOW", "Cost",
                      f"{agency_hires} hires use an agency ({fmt(fees, plan.currency)} in fees).",
                      "Compare with the fully loaded cost of an internal recruiter (set internal_recruiter_cost to test)."))

    if not risks:
        risks.append(("INFO", "General", "No major risk flagged.",
                      "Still validate time-to-fill estimates, the revenue model and the first-quarter pipeline."))
    return risks


def collect_assumptions(plan, raw=None):
    notes = []
    raw = raw or {}
    for key, note in PLAN_DEFAULT_NOTES.items():
        if key not in raw:
            notes.append(note)
    for key, note in HIRE_DEFAULT_NOTES.items():
        missing = [h.get("role", "?") for h in raw.get("hires", []) if key not in h]
        if missing:
            notes.append(f"{len(missing)} hires: {note}.")
    notes.append("Ramp productivity gap is an economic cost already paid inside salary, not extra cash.")
    return notes


# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------

def fmt(n, cur):
    return f"{n:,.0f} {cur}"


def build_result(plan, raw=None):
    totals = compute_totals(plan)
    return {
        "company": plan.company,
        "plan_period": plan.plan_period,
        "currency": plan.currency,
        "totals": totals,
        "budget_by_year": budget_by_year(plan),
        "by_quarter": summarize_by_quarter(plan),
        "by_function": summarize_by_function(plan),
        "hires": [dict(role=h.role, function=h.function, level=h.level, quarter=h.quarter,
                       priority=h.priority, **compute_hire_costs(h, plan)) for h in plan.hires],
        "risks": [dict(severity=s, category=c, finding=f, action=a) for s, c, f, a in assess_risks(plan, totals)],
        "assumptions": collect_assumptions(plan, raw) if raw is not None else
        ["Built-in anonymous sample: all values are placeholders."],
    }


def print_report(res):
    cur = res["currency"]
    t = res["totals"]
    width = 76
    print("=" * width)
    print(f"  HIRING PLAN: {res['company']}  |  {res['plan_period']}  |  currency {cur}")
    print("=" * width)
    print("\n[ SUMMARY ]")
    growth = f"(+{t['headcount_growth_pct']:.0f}%)" if t["headcount_growth_pct"] is not None else ""
    print(f"  Planned hires:                 {t['total_hires']}")
    print(f"  Final headcount:               {t['final_headcount']} {growth}")
    if t["revenue_per_employee_now"]:
        print(f"  Revenue per employee now:      {fmt(t['revenue_per_employee_now'], cur)}")
    if t["revenue_per_employee_target"]:
        print(f"  Revenue per employee target:   {fmt(t['revenue_per_employee_target'], cur)}")
    print(f"  Total comp added (annual):     {fmt(t['total_comp_added'], cur)}")
    print(f"  Fully loaded added (annual):   {fmt(t['fully_loaded_annual_added'], cur)}")
    print(f"  Cash first-year cost:          {fmt(t['cash_first_year'], cur)}")
    print(f"  Agency fees:                   {fmt(t['recruiter_fees'], cur)}")
    print(f"  Ramp productivity gap:         {fmt(t['ramp_productivity_gap'], cur)}  (economic, not extra cash)")
    print(f"  Avg fully loaded per hire:     {fmt(t['avg_fully_loaded_per_hire'], cur)}")

    print("\n[ HEADCOUNT BUDGET BY YEAR ]  (fully loaded x share of year employed + agency fees)")
    for y, v in res["budget_by_year"].items():
        print(f"  {y}: {fmt(v, cur)}")

    print("\n[ QUARTERLY PLAN ]")
    print(f"  {'Quarter':<9} {'Hires':>6} {'HC end':>7} {'Fully loaded added':>22} {'Agency fees':>16}")
    for q, d in res["by_quarter"].items():
        print(f"  {q:<9} {d['new_hires']:>6} {d['headcount_end_of_quarter']:>7} "
              f"{fmt(d['fully_loaded_annual_added'], cur):>22} {fmt(d['recruiter_fees'], cur):>16}")

    print("\n[ BY FUNCTION ]")
    for fn, d in sorted(res["by_function"].items(), key=lambda kv: -kv[1]["count"]):
        print(f"  {fn:<18} {d['count']:>3} hires  {fmt(d['fully_loaded_annual'], cur):>18} fully loaded/yr")

    print("\n[ HIRE DETAIL ]")
    for h in sorted(res["hires"], key=lambda x: parse_quarter(x["quarter"])):
        print(f"  {h['quarter']:<8} {h['role'][:34]:<34} {h['level']:<4} {h['priority']:<7} "
              f"{fmt(h['fully_loaded_annual'], cur):>16}")

    print("\n[ RISKS ]")
    order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2, "INFO": 3}
    for r in sorted(res["risks"], key=lambda r: order.get(r["severity"], 9)):
        print(f"  [{r['severity']}] {r['category']}: {r['finding']}")
        print(f"         Action: {r['action']}")

    print("\n[ ASSUMPTIONS ]")
    for a in res["assumptions"]:
        print(f"  - {a}")
    print("=" * width)


def export_csv(res):
    out = io.StringIO()
    keys = ["role", "function", "level", "quarter", "priority", "base_salary", "target_bonus", "equity_annual",
            "benefits", "total_comp", "employer_payroll_tax", "overhead", "recruiter_fee", "fully_loaded_annual",
            "cash_first_year", "ramp_productivity_gap", "start_year_budget"]
    w = csv.writer(out)
    w.writerow(keys)
    for h in res["hires"]:
        w.writerow([h[k] for k in keys])
    return out.getvalue()


# ---------------------------------------------------------------------------
# Sample and loading
# ---------------------------------------------------------------------------

def build_sample_plan():
    plan = HiringPlan(company="Acme (sample)", plan_period="2027 annual", current_headcount=32,
                      current_revenue=3_500_000, target_revenue=8_000_000, currency="USD",
                      employer_tax_rate=0.08, overhead_rate=0.25, ramp_productivity=0.5,
                      internal_recruiter_cost=140_000)
    H = HireTarget
    plan.hires = [
        H("Staff Software Engineer (Backend)", "L4", "Engineering", "Q1-2027", 185_000, 0.0, 25_000, 18_000, 0.0, 2,
          "High", "Core API team blocks three roadmap items; a staff-level engineer leads the architecture.", True),
        H("Account Executive (Mid-Market)", "L3", "Sales", "Q1-2027", 95_000, 0.50, 10_000, 15_000, 0.18, 4,
          "High", "Pipeline coverage is 1.8x quota; target is 2.5x by Q2."),
        H("Senior Product Designer", "L3", "Product", "Q1-2027", 145_000, 0.0, 18_000, 18_000, 0.0, 2,
          "High", "One designer serves four squads; UX debt slows larger deals."),
        H("Engineering Manager (Frontend)", "M1", "Engineering", "Q2-2027", 175_000, 0.10, 22_000, 18_000, 0.20, 3,
          "High", "Frontend team has 7 ICs and no dedicated manager; review backlog is growing."),
        H("Account Executive (Mid-Market)", "L2", "Sales", "Q2-2027", 85_000, 0.50, 8_000, 15_000, 0.18, 4,
          "High", "Second AE to reach the 2.5x coverage target."),
        H("Customer Success Manager", "L2", "Customer Success", "Q2-2027", 90_000, 0.15, 8_000, 15_000, 0.0, 2,
          "Medium", "Accounts per CSM are double the team's own target; net retention dipped two quarters in a row."),
        H("Data Engineer", "L2", "Engineering", "Q2-2027", 155_000, 0.0, 18_000, 18_000, 0.0, 3,
          "Medium", "Analytics infrastructure blocks product analytics, customer dashboards and board metrics."),
        H("Senior Software Engineer (Backend)", "L3", "Engineering", "Q3-2027", 165_000, 0.0, 20_000, 18_000, 0.0, 2,
          "High", "Backend capacity for the Q3 roadmap without delaying Q4."),
        H("Head of Marketing", "M3", "Marketing", "Q3-2027", 180_000, 0.15, 30_000, 18_000, 0.20, 3,
          "High", "No marketing function; all pipeline is outbound."),
        H("People Operations Manager", "M1", "G&A", "Q3-2027", 120_000, 0.10, 12_000, 16_000, 0.0, 2,
          "Medium", "Founders spend a day a week on HR operations at 40 people."),
        H("Senior Software Engineer (Frontend)", "L3", "Engineering", "Q4-2027", 160_000, 0.0, 18_000, 18_000, 0.0, 2,
          "Medium", "Conditional on the Q3 revenue milestone."),
        H("Account Executive (Enterprise)", "L4", "Sales", "Q4-2027", 120_000, 0.60, 15_000, 15_000, 0.20, 6,
          "Low", "Exploratory enterprise motion; needs customer-profile validation first."),
        H("Platform Engineer", "L3", "Engineering", "Q4-2027", 150_000, 0.0, 18_000, 18_000, 0.0, 3,
          "Low", "Conditional on reliability incidents continuing in Q3."),
    ]
    return plan


def load_plan(path):
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    plan_keys = {f.name for f in fields(HiringPlan)}
    hire_keys = {f.name for f in fields(HireTarget)}
    unknown = set(raw) - plan_keys
    if unknown:
        raise ValueError(f"unknown plan fields: {sorted(unknown)}")
    hires = []
    for i, h in enumerate(raw.get("hires", [])):
        bad = set(h) - hire_keys
        if bad:
            raise ValueError(f"hire {i}: unknown fields {sorted(bad)}")
        hires.append(HireTarget(**h))
    data = {k: v for k, v in raw.items() if k != "hires"}
    plan = HiringPlan(**data)
    plan.hires = hires
    for h in plan.hires:
        parse_quarter(h.quarter)
    if not 0 <= plan.ramp_productivity <= 1:
        raise ValueError("ramp_productivity must be between 0 and 1")
    return plan, raw


def main(argv=None):
    p = argparse.ArgumentParser(description="Hiring plan modeler: headcount plan, fully loaded cost, budget and risks.")
    p.add_argument("--config", help="JSON plan file (see --export-template)")
    p.add_argument("--currency", help="override the plan currency label, e.g. EUR")
    p.add_argument("--json", action="store_true", help="print the full result as JSON")
    p.add_argument("--export-csv", action="store_true", help="print hire detail as CSV")
    p.add_argument("--export-template", action="store_true", help="print the sample plan as a JSON template")
    a = p.parse_args(argv)

    try:
        if a.config:
            plan, raw = load_plan(a.config)
        else:
            plan, raw = build_sample_plan(), None
    except (OSError, ValueError, TypeError, json.JSONDecodeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if a.currency:
        plan.currency = a.currency

    if a.export_template:
        print(json.dumps(asdict(plan), indent=2))
        return 0
    res = build_result(plan, raw)
    if a.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    elif a.export_csv:
        print(export_csv(res), end="")
    else:
        print_report(res)
    return 0


if __name__ == "__main__":
    sys.exit(main())
