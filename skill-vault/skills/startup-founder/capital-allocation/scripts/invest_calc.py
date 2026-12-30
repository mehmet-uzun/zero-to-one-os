#!/usr/bin/env python3
"""
invest_calc.py - show the math for spend and investment decisions.

Subcommands (all read one JSON file; `house` also reads YAML if PyYAML is installed):
  evaluate  one investment: ROI, simple and discounted payback, NPV, IRR, base / upside /
            conservative downside, break-even benefit level, probability-weighted NPV,
            computed score dimensions and flags
  compare   options under a fixed budget: quick wins (payback < 6 months) first, then by IRR;
            negative NPV is skipped unless a strategic reason is named; equivalent annual
            value normalizes different horizons
  tco       cost streams over one horizon (lease vs buy, build vs buy, hire vs automate vs
            outsource): nominal total, present value, equivalent monthly cost, break-even month
  house     household purchase + rental scenarios: net monthly cost, horizon totals, equity,
            comparison with renting, sensitivities
  refi      refinance: payment change, monthly saving, break-even months, remaining interest

Conventions: cash flows are monthly; the annual discount rate is converted to a monthly rate
(1+r)^(1/12)-1; IRR is reported annualized. Conservative downside defaults: benefits start
6 months later, costs +30%, benefits -20%. Upside default: benefits +20%.

Usage:
  python3 invest_calc.py evaluate --input investment.json [--format md|json]
  python3 invest_calc.py compare  --input options.json
  python3 invest_calc.py tco      --input tco.json
  python3 invest_calc.py house    --input inputs.json
  python3 invest_calc.py refi     --input refi.json
  python3 invest_calc.py <subcommand> --example     # print an input example
Stdlib only (PyYAML optional for house).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

DOWNSIDE = {"delay_months": 6, "cost_pct": 30.0, "benefit_pct": -20.0}
UPSIDE = {"benefit_pct": 20.0}
WEIGHTS = {"downside": 0.3, "base": 0.5, "upside": 0.2}


# ---------------------------------------------------------------- core math

def monthly_rate(annual_pct: float) -> float:
    return (1 + annual_pct / 100.0) ** (1 / 12) - 1


def npv(rate_m: float, flows: list[float]) -> float:
    return sum(cf / (1 + rate_m) ** t for t, cf in enumerate(flows))


def irr_annual(flows: list[float]) -> float | None:
    """Annualized IRR by bisection on the monthly rate; None if no sign change."""
    if not (any(f < 0 for f in flows) and any(f > 0 for f in flows)):
        return None
    lo, hi = -0.99, 1.0
    f_lo, f_hi = npv(lo, flows), npv(hi, flows)
    while f_lo * f_hi > 0 and hi < 1e6:
        hi *= 2
        f_hi = npv(hi, flows)
    if f_lo * f_hi > 0:
        return None
    for _ in range(200):
        mid = (lo + hi) / 2
        f_mid = npv(mid, flows)
        if abs(f_mid) < 1e-9:
            break
        if f_lo * f_mid < 0:
            hi, f_hi = mid, f_mid
        else:
            lo, f_lo = mid, f_mid
    m = (lo + hi) / 2
    return ((1 + m) ** 12 - 1) * 100


def payback_month(flows: list[float], rate_m: float = 0.0) -> float | None:
    cum = 0.0
    for t, cf in enumerate(flows):
        d = cf / (1 + rate_m) ** t
        if cum < 0 <= cum + d and t > 0:
            return t - 1 + (-cum / d if d else 0)
        cum += d
    return None if cum < 0 else 0.0


def annuity_factor(rate_m: float, n: int) -> float:
    return n if rate_m == 0 else (1 - (1 + rate_m) ** -n) / rate_m


def mortgage_payment(principal: float, annual_pct: float, years: float) -> float:
    n = int(round(years * 12))
    r = annual_pct / 100 / 12
    if principal <= 0:
        return 0.0
    if r == 0:
        return principal / n
    return principal * r * (1 + r) ** n / ((1 + r) ** n - 1)


def mortgage_balance(principal: float, annual_pct: float, years: float, after_months: int) -> float:
    r = annual_pct / 100 / 12
    pay = mortgage_payment(principal, annual_pct, years)
    if r == 0:
        return max(0.0, principal - pay * after_months)
    bal = principal * (1 + r) ** after_months - pay * ((1 + r) ** after_months - 1) / r
    return max(0.0, bal)


# ---------------------------------------------------------------- evaluate

def build_flows(inv: dict, delay=0, cost_pct=0.0, benefit_pct=0.0, benefit_factor=1.0) -> list[float]:
    months = int(round(float(inv["horizon_years"]) * 12))
    cost_m = 1 + cost_pct / 100.0
    ben_m = (1 + benefit_pct / 100.0) * benefit_factor
    flows = [0.0] * (months + 1)
    flows[0] -= float(inv.get("upfront", 0)) * cost_m
    start = int(inv.get("ramp_months", 0)) + delay
    benefits = inv.get("benefits")  # optional per-year list
    costs = inv.get("costs")
    for t in range(1, months + 1):
        year = (t - 1) // 12
        b = (benefits[year] if benefits and year < len(benefits) else float(inv.get("annual_benefit", 0))) / 12
        c = (costs[year] if costs and year < len(costs) else float(inv.get("annual_cost", 0))) / 12
        if t > start:
            flows[t] += b * ben_m
        flows[t] -= c * cost_m
    flows[months] += float(inv.get("salvage", 0))
    return flows


def metrics(inv: dict, flows: list[float], rate_m: float) -> dict:
    outflow = -sum(f for f in flows if f < 0)
    inflow = sum(f for f in flows if f > 0)
    return {"npv": npv(rate_m, flows), "irr_pct": irr_annual(flows),
            "roi_pct": (inflow - outflow) / outflow * 100 if outflow else None,
            "payback_months": payback_month(flows), "discounted_payback_months": payback_month(flows, rate_m),
            "total_in": inflow, "total_out": outflow}


def score_roi(roi):
    if roi is None:
        return None
    for limit, s in ((10, 1), (20, 2), (35, 3), (50, 4)):
        if roi < limit:
            return s
    return 5


def score_payback(months):
    if months is None:
        return 1
    years = months / 12
    for limit, s in ((1, 5), (2, 4), (3, 3), (5, 2)):
        if years < limit:
            return s
    return 1


def break_even_factor(inv: dict, rate_m: float) -> float | None:
    lo, hi = 0.0, 10.0
    if npv(rate_m, build_flows(inv, benefit_factor=hi)) < 0:
        return None
    if npv(rate_m, build_flows(inv, benefit_factor=lo)) >= 0:
        return 0.0
    for _ in range(100):
        mid = (lo + hi) / 2
        if npv(rate_m, build_flows(inv, benefit_factor=mid)) >= 0:
            hi = mid
        else:
            lo = mid
    return hi


def evaluate(inv: dict) -> dict:
    rate = float(inv.get("discount_rate_pct", 10))
    rate_m = monthly_rate(rate)
    hurdle = float(inv.get("hurdle_rate_pct", rate))
    down = {**DOWNSIDE, **inv.get("downside", {})}
    up = {**UPSIDE, **inv.get("upside", {})}
    w = {**WEIGHTS, **inv.get("weights", {})}
    cases = {
        "base": metrics(inv, build_flows(inv), rate_m),
        "upside": metrics(inv, build_flows(inv, benefit_pct=up["benefit_pct"]), rate_m),
        "downside": metrics(inv, build_flows(inv, delay=down["delay_months"], cost_pct=down["cost_pct"],
                                             benefit_pct=down["benefit_pct"]), rate_m),
    }
    exp_npv = sum(w[k] * cases[k]["npv"] for k in cases) / sum(w.values())
    base = cases["base"]
    flags = []
    life = inv.get("useful_life_years")
    pb = base["payback_months"]
    if pb is None:
        flags.append("never pays back within the horizon")
    if life:
        if pb is not None and pb / 12 > float(life):
            flags.append("payback is longer than the useful life: recommend against")
        elif pb is not None and pb / 12 >= 0.8 * float(life):
            flags.append("payback uses 80%+ of the useful life: marginal at best")
        if float(inv["horizon_years"]) > float(life):
            flags.append("horizon is longer than the useful life: shorten it or add a replacement cost")
    if inv.get("debt_rate_pct") is not None and float(inv["debt_rate_pct"]) > rate:
        flags.append("discount rate is below the debt rate: use at least the borrowing cost")
    if inv.get("single_customer_revenue"):
        flags.append("benefit depends on one customer or contract: concentration risk")
    dims = {"roi": score_roi(base["roi_pct"]), "payback": score_payback(pb)}
    judged = inv.get("scores", {})
    for k in ("strategic_fit", "risk", "reversibility", "cash_flow_impact"):
        dims[k] = judged.get(k)
    missing = [k for k, v in dims.items() if v is None]
    total = sum(v for v in dims.values() if v is not None)
    band = None
    if not missing:
        band = "do not do it" if total <= 12 else ("needs more analysis" if total <= 20 else "strong investment")
    irr = base["irr_pct"]
    if base["npv"] < 0:
        verdict = "Do not proceed" + (" (unless the named strategic reason outweighs the loss)"
                                      if inv.get("strategic_reason") else "")
    elif cases["downside"]["npv"] >= 0 and (irr is None or irr >= hurdle):
        verdict = "Proceed"
    else:
        verdict = "Proceed with conditions"
    return {"name": inv.get("name", "investment"), "currency": inv.get("currency", "USD"),
            "discount_rate_pct": rate, "hurdle_rate_pct": hurdle, "cases": cases,
            "assumptions": {"downside": down, "upside": up, "weights": w},
            "expected_npv": exp_npv, "break_even_benefit_factor": break_even_factor(inv, rate_m),
            "score": {"dimensions": dims, "total": total, "missing": missing, "band": band},
            "flags": flags, "verdict": verdict}


def fmt(v, d=0):
    return "-" if v is None else f"{v:,.{d}f}"


def months_text(m):
    return "never" if m is None else f"{m:.1f} mo ({m / 12:.1f} y)"


def render_evaluate(r: dict) -> str:
    cur = r["currency"]
    b, u, d = r["cases"]["base"], r["cases"]["upside"], r["cases"]["downside"]
    a = r["assumptions"]
    L = [f"# {r['name']}: {r['verdict']}\n",
         f"Discount rate {r['discount_rate_pct']:g}%, hurdle {r['hurdle_rate_pct']:g}%, amounts in {cur}.\n",
         "| Metric | Downside | Base | Upside |", "|---|---:|---:|---:|"]
    for label, key, dec in (("NPV", "npv", 0), ("IRR %", "irr_pct", 1), ("ROI over horizon %", "roi_pct", 1)):
        L.append(f"| {label} | {fmt(d[key], dec)} | {fmt(b[key], dec)} | {fmt(u[key], dec)} |")
    L.append(f"| Payback | {months_text(d['payback_months'])} | {months_text(b['payback_months'])} | "
             f"{months_text(u['payback_months'])} |")
    L.append(f"| Discounted payback | {months_text(d['discounted_payback_months'])} | "
             f"{months_text(b['discounted_payback_months'])} | {months_text(u['discounted_payback_months'])} |")
    L.append(f"| Total in / out | {fmt(d['total_in'])} / {fmt(d['total_out'])} | {fmt(b['total_in'])} / "
             f"{fmt(b['total_out'])} | {fmt(u['total_in'])} / {fmt(u['total_out'])} |")
    w = a["weights"]
    L.append(f"\nDownside = benefits start {a['downside']['delay_months']} months later, costs "
             f"{a['downside']['cost_pct']:+g}%, benefits {a['downside']['benefit_pct']:+g}%. "
             f"Upside = benefits {a['upside']['benefit_pct']:+g}%.")
    L.append(f"Probability-weighted NPV (assumed weights {w['downside']:g}/{w['base']:g}/{w['upside']:g}): "
             f"**{fmt(r['expected_npv'])}**. Replace the weights if you have better ones.")
    be = r["break_even_benefit_factor"]
    if be is not None:
        L.append(f"Break-even: NPV stays at or above 0 until benefits fall to **{be * 100:.0f}%** of plan.")
    else:
        L.append("Break-even: no benefit level up to 10x plan makes NPV positive.")
    s = r["score"]
    L.append("\n## Score (1-5 each, /30)\n")
    L.append("| Dimension | Score |")
    L.append("|---|---:|")
    for k, v in s["dimensions"].items():
        L.append(f"| {k.replace('_', ' ')} | {v if v is not None else 'needs your judgment'} |")
    if s["band"]:
        L.append(f"\nTotal **{s['total']}/30**: {s['band']} (6-12 do not, 13-20 more analysis, 21-30 strong).")
    else:
        L.append(f"\nPartial total {s['total']}; missing judgment: {', '.join(s['missing'])}.")
    if r["flags"]:
        L.append("\n## Flags\n")
        L += [f"- {f}" for f in r["flags"]]
    L.append("\nRule-based verdict: Proceed needs NPV >= 0 in the downside and IRR >= hurdle; Proceed with "
             "conditions means the base case works but the downside does not; Do not proceed means base NPV < 0.")
    return "\n".join(L)


# ---------------------------------------------------------------- compare

def compare(cfg: dict) -> dict:
    rate = float(cfg.get("discount_rate_pct", 10))
    rate_m = monthly_rate(rate)
    budget = float(cfg["budget"])
    rows = []
    for o in cfg["options"]:
        o = {"discount_rate_pct": rate, **o}
        m = metrics(o, build_flows(o), rate_m)
        n = int(round(float(o["horizon_years"]) * 12))
        rows.append({"name": o["name"], "upfront": float(o.get("upfront", 0)), **m,
                     "eav_annual": m["npv"] / annuity_factor(rate_m, n) * 12,
                     "horizon_years": float(o["horizon_years"]),
                     "strategic_reason": o.get("strategic_reason")})
    quick = sorted([r for r in rows if r["payback_months"] is not None and r["payback_months"] < 6],
                   key=lambda r: r["payback_months"])
    quick_ids = {id(r) for r in quick}
    rest = sorted([r for r in rows if id(r) not in quick_ids],
                  key=lambda r: -(r["irr_pct"] if r["irr_pct"] is not None else -1e9))
    remaining, plan = budget, []
    for r in quick + rest:
        if r["npv"] < 0 and not r["strategic_reason"]:
            decision = "skip: negative NPV"
        elif r["upfront"] > remaining:
            decision = "skip: over remaining budget"
        else:
            remaining -= r["upfront"]
            decision = "fund" + (" (quick win)" if id(r) in quick_ids else "") + \
                       (f" (strategic: {r['strategic_reason']})" if r["npv"] < 0 else "")
        plan.append({**r, "decision": decision})
    horizons = {r["horizon_years"] for r in rows}
    return {"currency": cfg.get("currency", "USD"), "budget": budget, "remaining": remaining,
            "discount_rate_pct": rate, "plan": plan, "mixed_horizons": len(horizons) > 1}


def render_compare(r: dict) -> str:
    cur = r["currency"]
    L = [f"# Budget allocation: {fmt(r['budget'])} {cur} at {r['discount_rate_pct']:g}%\n",
         "| Order | Option | Upfront | NPV | IRR % | Payback | Equivalent annual value | Decision |",
         "|---:|---|---:|---:|---:|---|---:|---|"]
    for i, p in enumerate(r["plan"], 1):
        L.append(f"| {i} | {p['name']} | {fmt(p['upfront'])} | {fmt(p['npv'])} | {fmt(p['irr_pct'], 1)} | "
                 f"{months_text(p['payback_months'])} | {fmt(p['eav_annual'])} | {p['decision']} |")
    L.append(f"\nUnallocated: {fmt(r['remaining'])} {cur}. Rule: quick wins (payback under 6 months) first, "
             "then by IRR; never fund negative NPV without a named strategic reason and a review date.")
    if r["mixed_horizons"]:
        L.append("Horizons differ: compare on equivalent annual value, not raw NPV.")
    L.append("Include the best alternative use (for example paying down debt at its interest rate) as an option.")
    return "\n".join(L)


# ---------------------------------------------------------------- tco

def tco(cfg: dict) -> dict:
    rate_m = monthly_rate(float(cfg.get("discount_rate_pct", 8)))
    n = int(round(float(cfg["horizon_years"]) * 12))
    out = []
    for o in cfg["options"]:
        flows = [0.0] * (n + 1)
        flows[0] += float(o.get("upfront", 0))
        for t in range(1, n + 1):
            flows[t] += float(o.get("monthly_cost", 0)) + float(o.get("annual_cost", 0)) / 12
            if o.get("cost_growth_pct"):
                flows[t] *= (1 + float(o["cost_growth_pct"]) / 100) ** ((t - 1) // 12)
        for x in o.get("one_time", []):
            if 0 <= int(x["month"]) <= n:
                flows[int(x["month"])] += float(x["amount"])
        flows[n] -= float(o.get("residual_value", 0))
        pv = npv(rate_m, flows)
        cum, c = [], 0.0
        for f in flows:
            c += f
            cum.append(c)
        out.append({"name": o["name"], "nominal_total": sum(flows), "pv_cost": pv,
                    "equivalent_monthly": pv / annuity_factor(rate_m, n), "cumulative": cum,
                    "notes": o.get("notes", "")})
    out.sort(key=lambda x: x["pv_cost"])
    best = out[0]
    for o in out[1:]:
        starts_cheaper = o["cumulative"][0] < best["cumulative"][0]
        cross = next((t for t in range(1, n + 1)
                      if (o["cumulative"][t] < best["cumulative"][t]) != starts_cheaper), None)
        o["starts_cheaper"], o["cross_month"] = starts_cheaper, cross
    return {"currency": cfg.get("currency", "USD"), "horizon_years": float(cfg["horizon_years"]),
            "discount_rate_pct": float(cfg.get("discount_rate_pct", 8)), "options": out}


def render_tco(r: dict) -> str:
    L = [f"# Total cost of ownership over {r['horizon_years']:g} years at {r['discount_rate_pct']:g}% "
         f"({r['currency']})\n",
         "| Rank | Option | Nominal total | Present value | Equivalent monthly | Notes |",
         "|---:|---|---:|---:|---:|---|"]
    for i, o in enumerate(r["options"], 1):
        L.append(f"| {i} | {o['name']} | {fmt(o['nominal_total'])} | {fmt(o['pv_cost'])} | "
                 f"{fmt(o['equivalent_monthly'])} | {o['notes']} |")
    best = r["options"][0]["name"]
    for o in r["options"][1:]:
        c = o.get("cross_month")
        if c is None:
            continue
        if o["starts_cheaper"]:
            L.append(f"- {o['name']} needs less cash until month {c}; after that {best} is cheaper cumulatively.")
        else:
            L.append(f"- {o['name']} costs more early and is cheaper cumulatively from month {c}; present "
                     f"value still favors {best}.")
    L.append("\nCosts only: add any difference in benefits (speed, control, quality) in the decision memo.")
    return "\n".join(L)


# ---------------------------------------------------------------- house

def house_scenario(h: dict, units: list[str], over: dict | None = None) -> dict:
    over = over or {}
    p = h["property"]
    fin = h["financing"]
    hold = h.get("holding", {})
    rate = float(fin["rate_pct"]) + over.get("rate_add", 0.0)
    price = float(p["purchase_price"])
    down = price * float(p.get("down_payment_pct", 20)) / 100
    loan = price - down
    years = int(h["personal"].get("time_horizon_years", 10))
    n = years * 12
    pi = mortgage_payment(loan, rate, float(fin.get("term_years", 30)))
    maint = h.get("maintenance", {})
    owner = (pi + float(fin.get("pmi_monthly", 0)) + float(hold.get("property_tax_annual", 0)) / 12
             + float(hold.get("insurance_annual", 0)) / 12 + float(hold.get("hoa_monthly", 0))
             + float(hold.get("utilities_owner_monthly", 0)) + float(hold.get("other_monthly", 0))
             + price * float(maint.get("annual_pct_of_price", 1.0)) / 100 / 12)
    reno = sum(float(x["cost"]) for x in h.get("renovations", {}).get("items", []))
    reno *= 1 + over.get("reno_pct", 0.0) / 100
    upfront = down + price * float(p.get("closing_costs_pct", 3)) / 100 + reno + float(maint.get("year_1_repairs", 0))
    rentals = h.get("rental", {})
    pm = float(rentals.get("property_management_pct", 0)) / 100
    rent_growth = float(h.get("assumptions", {}).get("rent_growth_pct", 0)) / 100
    total_net, year1 = 0.0, 0.0
    for t in range(1, n + 1):
        rent = 0.0
        for u in units:
            unit = rentals["units"][u]
            if t >= int(unit.get("ready_month", 1)):
                vac = min(1.0, float(unit.get("vacancy_pct", 8)) / 100 * over.get("vacancy_mult", 1.0))
                gross = float(unit["monthly_rent"]) * (1 + over.get("rent_pct", 0.0) / 100)
                rent += gross * (1 + rent_growth) ** ((t - 1) // 12) * (1 - vac) * (1 - pm)
        net = owner - rent - float(h.get("tax", {}).get("adjustment_monthly", 0))
        total_net += net
        if t <= 12:
            year1 += net
    appr = over.get("appr_set", float(h.get("assumptions", {}).get("appreciation_pct", 3.0)))
    value_n = price * (1 + appr / 100) ** years
    balance_n = mortgage_balance(loan, rate, float(fin.get("term_years", 30)), n)
    sell_pct = float(h.get("assumptions", {}).get("selling_cost_pct", 6.0))
    equity_n = value_n - balance_n
    own_wealth = equity_n - value_n * sell_pct / 100 - upfront - total_net
    alt = float(h.get("assumptions", {}).get("alternative_return_pct", 4.0)) / 100
    cur_rent = float(h["personal"].get("current_housing_monthly", 0))
    rent_total = sum(cur_rent * (1 + rent_growth) ** ((t - 1) // 12) for t in range(1, n + 1))
    rent_wealth = upfront * ((1 + alt) ** years - 1) - rent_total
    return {"units": units, "owner_monthly": owner, "pi_monthly": pi, "net_monthly_year1_avg": year1 / 12,
            "horizon_total_cost": total_net + upfront, "upfront_cash": upfront,
            "equity_at_horizon": equity_n, "own_net_wealth": own_wealth, "rent_net_wealth": rent_wealth,
            "own_minus_rent": own_wealth - rent_wealth, "years": years}


SENSITIVITIES = [("rate +1 pt", {"rate_add": 1.0}), ("rents -20%", {"rent_pct": -20.0}),
                 ("vacancy x2", {"vacancy_mult": 2.0}), ("renovation +30%", {"reno_pct": 30.0}),
                 ("appreciation 0%", {"appr_set": 0.0})]


def find_nulls(d, path=""):
    if isinstance(d, dict):
        for k, v in d.items():
            yield from find_nulls(v, f"{path}.{k}" if path else str(k))
    elif isinstance(d, list):
        for i, v in enumerate(d):
            yield from find_nulls(v, f"{path}[{i}]")
    elif d is None:
        yield path


def house(h: dict) -> dict:
    nulls = list(find_nulls(h))
    if nulls:
        raise ValueError("inputs incomplete, fill or state an explicit assumption for: " + ", ".join(nulls))
    units = list(h.get("rental", {}).get("units", {}))
    scen = h.get("scenarios") or ([{"name": "Baseline (no rental)", "rent_units": []}]
                                  + [{"name": f"Rent {u}", "rent_units": [u]} for u in units]
                                  + ([{"name": "Rent all", "rent_units": units}] if len(units) > 1 else []))
    rows = []
    for s in scen:
        r = house_scenario(h, s["rent_units"])
        r["name"] = s["name"]
        sens = []
        for label, over in SENSITIVITIES:
            sens.append((label, house_scenario(h, s["rent_units"], over)["own_minus_rent"] - r["own_minus_rent"]))
        r["sensitivity"] = sorted(sens, key=lambda x: x[1])
        rows.append(r)
    return {"nickname": h["property"].get("nickname", "property"), "currency": h.get("currency", "USD"),
            "rows": rows, "assumptions": h.get("assumptions", {})}


def render_house(r: dict) -> str:
    cur = r["currency"]
    years = r["rows"][0]["years"] if r["rows"] else 0
    a = r["assumptions"]
    L = [f"# {r['nickname']}: scenario comparison ({cur})\n",
         f"Horizon {years} years; appreciation {a.get('appreciation_pct', 3.0)}%/yr; alternative return on "
         f"the upfront cash {a.get('alternative_return_pct', 4.0)}%/yr; selling cost "
         f"{a.get('selling_cost_pct', 6.0)}%; rent growth {a.get('rent_growth_pct', 0)}%/yr.\n",
         f"| Scenario | Net monthly cost (yr-1 avg) | {years}-yr cash out incl. upfront | Equity @ {years}y | Own vs keep renting |",
         "|---|---:|---:|---:|---:|"]
    for x in r["rows"]:
        L.append(f"| {x['name']} | {fmt(x['net_monthly_year1_avg'])} | {fmt(x['horizon_total_cost'])} | "
                 f"{fmt(x['equity_at_horizon'])} | {x['own_minus_rent']:+,.0f} |")
    L.append("\nNet monthly cost = mortgage P&I + PMI + tax + insurance + HOA + owner utilities + maintenance "
             "reserve - vacancy- and management-adjusted rent. Negative = positive cash flow.")
    L.append("Own vs keep renting = (equity after selling costs - upfront cash - cumulative net cost) - "
             "(growth of the upfront cash at the alternative return - cumulative current housing cost). "
             "Monthly cost differences are not reinvested; tax effects are excluded unless `tax.adjustment_monthly` is set.")
    L.append("\n## Sensitivity (change in own vs renting)\n")
    for x in r["rows"]:
        top = ", ".join(f"{lab} {d:+,.0f}" for lab, d in x["sensitivity"][:3])
        L.append(f"- {x['name']}: {top}")
    L.append("\nThis is the model, not the decision. Lifestyle factors (sharing the home, commute, exit plan) "
             "belong in the report next to the numbers.")
    return "\n".join(L)


# ---------------------------------------------------------------- refi

def refi(c: dict) -> dict:
    bal = float(c["balance"])
    cur_pay = mortgage_payment(bal, float(c["current_rate_pct"]), float(c["remaining_years"]))
    new_principal = bal + (float(c.get("closing_costs", 0)) if c.get("roll_costs_into_loan") else 0)
    new_pay = mortgage_payment(new_principal, float(c["new_rate_pct"]), float(c["new_years"]))
    saving = cur_pay - new_pay
    costs = float(c.get("closing_costs", 0))
    be = (costs / saving) if saving > 0 else None
    return {"current_payment": cur_pay, "new_payment": new_pay, "monthly_saving": saving,
            "closing_costs": costs, "break_even_months": be,
            "remaining_interest_current": cur_pay * float(c["remaining_years"]) * 12 - bal,
            "interest_new": new_pay * float(c["new_years"]) * 12 - new_principal,
            "expected_stay_years": c.get("expected_stay_years"), "currency": c.get("currency", "USD")}


def render_refi(r: dict) -> str:
    L = [f"# Refinance check ({r['currency']})\n", "| | Current | New |", "|---|---:|---:|",
         f"| Monthly payment | {fmt(r['current_payment'])} | {fmt(r['new_payment'])} |",
         f"| Interest still to pay | {fmt(r['remaining_interest_current'])} | {fmt(r['interest_new'])} |",
         f"\nMonthly saving {r['monthly_saving']:+,.0f}; closing costs {fmt(r['closing_costs'])}; "
         f"break-even {months_text(r['break_even_months'])}."]
    stay = r.get("expected_stay_years")
    if stay is not None and r["break_even_months"] is not None:
        ok = r["break_even_months"] / 12 < float(stay)
        L.append(f"Expected stay {stay} years: {'pays off' if ok else 'does not pay off before you leave'}.")
    L.append("A longer new term can lower the payment while raising total interest; compare both rows.")
    return "\n".join(L)


# ---------------------------------------------------------------- CLI

EXAMPLES = {
    "evaluate": {"name": "Packaging machine", "currency": "USD", "upfront": 120000, "horizon_years": 5,
                 "useful_life_years": 7, "discount_rate_pct": 12, "hurdle_rate_pct": 15,
                 "annual_benefit": 48000, "annual_cost": 6000, "ramp_months": 2, "salvage": 15000,
                 "scores": {"strategic_fit": 4, "risk": 3, "reversibility": 2, "cash_flow_impact": 3}},
    "compare": {"currency": "USD", "budget": 150000, "discount_rate_pct": 12, "options": [
        {"name": "Automate invoicing", "upfront": 20000, "annual_benefit": 60000, "annual_cost": 6000, "horizon_years": 3},
        {"name": "New machine", "upfront": 120000, "annual_benefit": 48000, "annual_cost": 6000, "horizon_years": 5,
         "salvage": 15000},
        {"name": "Showroom refresh", "upfront": 40000, "annual_benefit": 6000, "horizon_years": 5,
         "strategic_reason": "brand repositioning, review in 12 months"},
        {"name": "Pay down 9% loan", "upfront": 50000, "annual_benefit": 4500, "horizon_years": 5, "salvage": 50000}]},
    "tco": {"currency": "USD", "horizon_years": 4, "discount_rate_pct": 8, "options": [
        {"name": "Buy", "upfront": 60000, "annual_cost": 3000, "residual_value": 18000, "notes": "maintenance on us"},
        {"name": "Lease", "monthly_cost": 1450, "notes": "maintenance included"}]},
    "house": {"currency": "USD",
              "property": {"nickname": "Elm Street", "purchase_price": 850000, "down_payment_pct": 20,
                           "closing_costs_pct": 3},
              "financing": {"rate_pct": 6.5, "term_years": 30, "pmi_monthly": 0},
              "holding": {"property_tax_annual": 12000, "insurance_annual": 1800, "hoa_monthly": 0,
                          "utilities_owner_monthly": 250},
              "renovations": {"items": [{"item": "Kitchen", "cost": 25000}, {"item": "Annex buildout", "cost": 65000},
                                        {"item": "Buffer 20%", "cost": 18000}], "timeline_months": 4},
              "maintenance": {"year_1_repairs": 8000, "annual_pct_of_price": 1.0},
              "rental": {"property_management_pct": 0, "units": {
                  "annex": {"monthly_rent": 2200, "vacancy_pct": 8, "ready_month": 5},
                  "bedroom_1": {"monthly_rent": 1100, "vacancy_pct": 12}}},
              "assumptions": {"appreciation_pct": 3.0, "alternative_return_pct": 4.0, "selling_cost_pct": 6.0,
                              "rent_growth_pct": 2.0},
              "personal": {"current_housing_monthly": 3500, "time_horizon_years": 10}},
    "refi": {"currency": "USD", "balance": 420000, "current_rate_pct": 7.1, "remaining_years": 27,
             "new_rate_pct": 6.2, "new_years": 30, "closing_costs": 7500, "expected_stay_years": 6},
}

RUN = {"evaluate": (evaluate, render_evaluate), "compare": (compare, render_compare),
       "tco": (tco, render_tco), "house": (house, render_house), "refi": (refi, render_refi)}


def load(path: str) -> dict:
    p = Path(path)
    text = p.read_text()
    if p.suffix.lower() in (".yaml", ".yml"):
        try:
            import yaml  # type: ignore
        except ImportError as e:
            raise ValueError("reading YAML needs PyYAML; install it or save inputs as JSON") from e
        return yaml.safe_load(text)
    return json.loads(text)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", choices=sorted(RUN))
    p.add_argument("--input")
    p.add_argument("--example", action="store_true", help="print an example input and exit")
    p.add_argument("--sample", action="store_true", help="run on the example input")
    p.add_argument("--format", choices=["md", "json"], default="md")
    p.add_argument("--output")
    a = p.parse_args(argv)
    if a.example:
        print(json.dumps(EXAMPLES[a.command], indent=2))
        return 0
    try:
        data = EXAMPLES[a.command] if a.sample else load(a.input) if a.input else None
        if data is None:
            p.error("give --input FILE, --sample or --example")
        fn, render = RUN[a.command]
        res = fn(data)
    except (OSError, ValueError, KeyError, TypeError, ZeroDivisionError) as e:
        print(f"error: {e!r}", file=sys.stderr)
        return 2
    if a.format == "json":
        if a.command == "tco":
            for o in res["options"]:
                o.pop("cumulative", None)
        out = json.dumps(res, indent=2, default=str)
    else:
        out = render(res)
    if a.output:
        Path(a.output).write_text(out)
    else:
        print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
