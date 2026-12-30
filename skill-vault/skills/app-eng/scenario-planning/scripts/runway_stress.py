#!/usr/bin/env python3
"""runway_stress.py -- month-by-month runway under base, slow and crisis scenarios.

Two ways in:

  Direct inputs (--input FILE, see --example):
    {"currency": "TRY"|"USD", "cash": .., "monthly_revenue": .., "monthly_costs": ..,
     "growth_monthly": 0.0-0.99, "growth_decay": 0.97, "fx_cost_share": 0.0-1.0,
     "horizon": 36, "lead_months": 12, "scenarios": [optional overrides]}
    Month t: revenue_t = revenue_(t-1) x (1 + g x decay^(t-1)); costs are held at the
    current level times (1 + cost_change), with the FX-exposed share of costs raised by
    fx_shock; net burn = costs - revenue; cash falls by net burn.

  A launch-unit-economics numbers.json (--numbers FILE --cash AVAILABLE):
    starting cash = available cash - startup_cost; month t inflow = contribution_t,
    outflow = fixed_t. Months after 12 repeat month 12. "Slower ramp" scales the
    ramp above month 1: c_t = c_1 + growth_factor x (c_t - c_1).

Default scenarios (each overridable):
    base    growth x1.0, costs +0%,  FX shock 0%
    slow    growth x0.5, costs +10%, FX shock +5% on the FX-exposed share
    crisis  growth x0.0, costs +20%, FX shock +10% on the FX-exposed share

Per scenario: runway (first month cash is at or below zero; none if it lasts the
horizon), static runway (cash / first-month net burn, no growth), decision month
(runway minus fundraising lead time), breakeven month, default alive (breakeven
reached before cash runs out), lowest cash, risk label.

Standard library only. Exit 0 on success, 2 on unusable input.
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any, Dict, List, Optional

SCHEMA = "runway-stress/1"
CURRENCIES = ("TRY", "USD")
MAX_HORIZON = 60
DEFAULT_SCENARIOS = [
    {"name": "base", "growth_factor": 1.0, "cost_change": 0.0, "fx_shock": 0.0},
    {"name": "slow", "growth_factor": 0.5, "cost_change": 0.10, "fx_shock": 0.05},
    {"name": "crisis", "growth_factor": 0.0, "cost_change": 0.20, "fx_shock": 0.10},
]
EXAMPLE = {
    "currency": "USD", "cash": 1800000, "monthly_revenue": 40000, "monthly_costs": 150000,
    "growth_monthly": 0.08, "growth_decay": 0.97, "fx_cost_share": 0.0, "horizon": 36, "lead_months": 12,
}


class InputError(ValueError):
    """Unusable input."""


def _num(spec: Dict[str, Any], key: str, default: Any = None, lo: Optional[float] = None,
         hi: Optional[float] = None, hi_open: bool = False) -> float:
    v = spec.get(key, default)
    if v is None or isinstance(v, bool) or not isinstance(v, (int, float)):
        raise InputError("%s must be a number, got %r" % (key, v))
    if lo is not None and v < lo:
        raise InputError("%s must be at least %g, got %r" % (key, lo, v))
    if hi is not None and (v >= hi if hi_open else v > hi):
        raise InputError("%s must be %s %g, got %r" % (key, "below" if hi_open else "at most", hi, v))
    return float(v)


def fmt(value: float, currency: str, decimals: int = 2) -> str:
    """TRY: ₺12.345,67; USD: $12,345.67."""
    sign = "-" if value < 0 else ""
    body = "{:,.{d}f}".format(abs(value), d=decimals)
    if currency == "TRY":
        body = body.replace(",", "\x00").replace(".", ",").replace("\x00", ".")
        return "%s₺%s" % (sign, body)
    if currency == "USD":
        return "%s$%s" % (sign, body)
    return "%s%s" % (sign, body)


def risk_label(runway: Optional[int], default_alive: bool) -> str:
    if default_alive or runway is None:
        return "low"
    if runway < 6:
        return "critical"
    if runway < 12:
        return "high"
    if runway < 18:
        return "elevated"
    return "low"


def _scenarios(spec: Dict[str, Any]) -> List[Dict[str, Any]]:
    raw = spec.get("scenarios")
    if raw is None:
        return [dict(s) for s in DEFAULT_SCENARIOS]
    if not isinstance(raw, list) or not raw:
        raise InputError("'scenarios' must be a non-empty list")
    defaults = {s["name"]: s for s in DEFAULT_SCENARIOS}
    out = []
    for i, s in enumerate(raw):
        if not isinstance(s, dict) or not s.get("name"):
            raise InputError("scenarios[%d] needs a name" % i)
        base = dict(defaults.get(s["name"], {"growth_factor": 1.0, "cost_change": 0.0, "fx_shock": 0.0}))
        base.update(s)
        _num(base, "growth_factor", lo=0.0)
        _num(base, "cost_change", lo=-0.9)
        _num(base, "fx_shock", lo=-0.9)
        out.append(base)
    return out


def _project(name: str, cash0: float, inflows: List[float], costs: List[float], lead: int) -> Dict[str, Any]:
    cash = cash0
    months = []
    runway: Optional[int] = 0 if cash0 <= 0 else None
    breakeven: Optional[int] = None
    low, low_month = cash0, 0
    for t, (inflow, cost) in enumerate(zip(inflows, costs), start=1):
        if runway is not None:
            break
        net = cost - inflow
        cash -= net
        months.append({"month": t, "inflow": round(inflow, 2), "costs": round(cost, 2),
                       "net_burn": round(net, 2), "cash": round(cash, 2)})
        if net <= 0 and breakeven is None:
            breakeven = t
        if cash < low:
            low, low_month = cash, t
        if cash <= 0:
            runway = t
    first_net = costs[0] - inflows[0] if costs else 0.0
    static = cash0 / first_net if (first_net > 0 and cash0 > 0) else None
    alive = breakeven is not None and (runway is None or breakeven < runway)
    return {"name": name, "runway_months": runway, "static_runway_months": static,
            "decision_month": None if runway is None else max(runway - lead, 0),
            "breakeven_month": breakeven, "default_alive": alive, "lowest_cash": round(low, 2),
            "lowest_cash_month": low_month, "risk": risk_label(runway, alive), "monthly": months}


def _common(spec: Dict[str, Any]) -> Dict[str, Any]:
    horizon = int(_num(spec, "horizon", 36, lo=1, hi=MAX_HORIZON))
    lead = int(_num(spec, "lead_months", 12, lo=0, hi=36))
    share = _num(spec, "fx_cost_share", 0.0, lo=0.0, hi=1.0)
    return {"horizon": horizon, "lead": lead, "share": share}


def _cost(base_cost: float, sc: Dict[str, Any], share: float) -> float:
    return base_cost * (1.0 + sc["cost_change"]) * ((1.0 - share) + share * (1.0 + sc["fx_shock"]))


def direct(spec: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(spec, dict):
        raise InputError("input must be a JSON object")
    currency = spec.get("currency") or ""
    if currency and currency not in CURRENCIES:
        raise InputError("currency must be TRY or USD, got %r" % currency)
    cash = _num(spec, "cash", lo=0.0)
    rev0 = _num(spec, "monthly_revenue", lo=0.0)
    cost0 = _num(spec, "monthly_costs", lo=0.0)
    g = _num(spec, "growth_monthly", lo=-0.5, hi=1.0, hi_open=True)
    decay = _num(spec, "growth_decay", 0.97, lo=0.0, hi=1.0)
    c = _common(spec)
    results = []
    for sc in _scenarios(spec):
        rev, inflows, costs = rev0, [], []
        for t in range(1, c["horizon"] + 1):
            rev = rev * (1.0 + g * sc["growth_factor"] * decay ** (t - 1))
            inflows.append(rev)
            costs.append(_cost(cost0, sc, c["share"]))
        res = _project(sc["name"], cash, inflows, costs, c["lead"])
        res.update({"growth_factor": sc["growth_factor"], "cost_change": sc["cost_change"],
                    "fx_shock": sc["fx_shock"] if c["share"] else 0.0})
        results.append(res)
    warnings = []
    if g >= 0.2:
        warnings.append("Monthly growth of %.0f%% held for years is rare; the base case may be optimistic." % (g * 100))
    warnings.append("Costs are held at today's level: a hiring plan raises them; model it as a cost_change "
                    "scenario or in the full model.")
    return {"schema": SCHEMA, "mode": "direct", "currency": currency, "starting_cash": cash,
            "horizon": c["horizon"], "lead_months": c["lead"], "scenarios": results, "warnings": warnings,
            "label": "Scenario projection, not a forecast."}


def from_numbers(numbers: Dict[str, Any], cash: Any, currency: Optional[str] = None,
                 spec: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    spec = dict(spec or {})
    if not isinstance(numbers, dict) or not str(numbers.get("schema", "")).startswith("launch-unit-economics/"):
        raise InputError("numbers file must have schema launch-unit-economics/1")
    cur = numbers.get("currency") or ""
    if currency and cur and currency != cur:
        raise InputError("--currency %s does not match numbers.json currency %s" % (currency, cur))
    monthly = numbers.get("monthly")
    if not isinstance(monthly, list) or not monthly:
        raise InputError("numbers.json has no monthly rows")
    try:
        contrib = [float(m["contribution"]) for m in monthly]
        fixed = [float(m["fixed"]) for m in monthly]
    except (KeyError, TypeError, ValueError):
        raise InputError("each numbers.json monthly row needs numeric contribution and fixed")
    available = _num({"cash": cash}, "cash", lo=0.0)
    startup = float(numbers.get("startup_cost") or 0.0)
    cash0 = available - startup
    c = _common(spec)
    warnings = []
    if cash0 <= 0:
        warnings.append("Available cash %s does not cover the startup cost %s." % (fmt(available, cur, 0),
                                                                                  fmt(startup, cur, 0)))
    if c["horizon"] > len(monthly):
        warnings.append("Months after month %d repeat month %d: numbers.json covers year 1 only."
                        % (len(monthly), len(monthly)))
    results = []
    for sc in _scenarios(spec):
        inflows, costs = [], []
        for t in range(c["horizon"]):
            i = min(t, len(monthly) - 1)
            inflows.append(contrib[0] + sc["growth_factor"] * (contrib[i] - contrib[0]))
            costs.append(_cost(fixed[i], sc, c["share"]))
        res = _project(sc["name"], cash0, inflows, costs, c["lead"])
        res.update({"growth_factor": sc["growth_factor"], "cost_change": sc["cost_change"],
                    "fx_shock": sc["fx_shock"] if c["share"] else 0.0})
        results.append(res)
    return {"schema": SCHEMA, "mode": "numbers", "currency": cur, "available_cash": available,
            "startup_cost": startup, "starting_cash": cash0, "horizon": c["horizon"], "lead_months": c["lead"],
            "scenarios": results, "warnings": warnings, "label": "Scenario projection, not a forecast."}


def render(res: Dict[str, Any]) -> str:
    cur = res["currency"]
    out = ["RUNWAY STRESS (%s, %s)" % (res["mode"], cur or "no currency"),
           "Starting cash %s, horizon %d months, fundraising lead %d months"
           % (fmt(res["starting_cash"], cur, 0), res["horizon"], res["lead_months"]), ""]
    out.append("%-14s %8s %8s %9s %10s %7s %16s %9s" % ("Scenario", "Runway", "Static", "Decide by",
                                                        "Breakeven", "Alive", "Lowest cash", "Risk"))
    for s in res["scenarios"]:
        out.append("%-14.14s %8s %8s %9s %10s %7s %16s %9s" % (
            s["name"],
            "none" if s["runway_months"] is None else "m%d" % s["runway_months"],
            "-" if s["static_runway_months"] is None else "%.1f" % s["static_runway_months"],
            "-" if s["decision_month"] is None else "m%d" % s["decision_month"],
            "-" if s["breakeven_month"] is None else "m%d" % s["breakeven_month"],
            "yes" if s["default_alive"] else "no", fmt(s["lowest_cash"], cur, 0), s["risk"]))
    for w in res["warnings"]:
        out.append("note: " + w)
    out.append(res["label"])
    return "\n".join(out)


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="runway_stress.py",
                                 description="Runway under base, slow and crisis scenarios, from direct inputs "
                                             "or a launch-unit-economics numbers.json.")
    ap.add_argument("--input", help="direct-input JSON (see --example)")
    ap.add_argument("--numbers", help="launch-unit-economics numbers.json")
    ap.add_argument("--cash", type=float, help="available cash before the startup spend (with --numbers)")
    ap.add_argument("--currency", choices=CURRENCIES, help="expected currency (checked against --numbers)")
    ap.add_argument("--horizon", type=int, help="months to project (default 36, max 60)")
    ap.add_argument("--lead", type=int, help="fundraising lead time in months (default 12)")
    ap.add_argument("--example", action="store_true", help="print a sample direct-input file and exit")
    ap.add_argument("--json", action="store_true", help="emit JSON")
    args = ap.parse_args(argv)
    if args.example:
        print(json.dumps(EXAMPLE, indent=2))
        return 0
    try:
        overrides: Dict[str, Any] = {}
        if args.horizon is not None:
            overrides["horizon"] = args.horizon
        if args.lead is not None:
            overrides["lead_months"] = args.lead
        if args.numbers:
            if args.cash is None:
                raise InputError("--numbers needs --cash (available cash before the startup spend)")
            with open(args.numbers, "r", encoding="utf-8") as fh:
                res = from_numbers(json.load(fh), args.cash, args.currency, overrides)
        elif args.input:
            with open(args.input, "r", encoding="utf-8") as fh:
                spec = json.load(fh)
            if not isinstance(spec, dict):
                raise InputError("input must be a JSON object")
            spec.update(overrides)
            if args.currency and spec.get("currency") and spec["currency"] != args.currency:
                raise InputError("--currency does not match the input file")
            if args.currency:
                spec.setdefault("currency", args.currency)
            res = direct(spec)
        else:
            ap.error("--input or --numbers is required (or use --example)")
            return 2
    except (OSError, json.JSONDecodeError, InputError) as err:
        sys.stderr.write("runway_stress.py: %s\n" % err)
        return 2
    print(json.dumps(res, indent=2, ensure_ascii=False) if args.json else render(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
