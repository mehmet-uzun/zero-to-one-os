#!/usr/bin/env python3
"""Compound-scenario cascade modeler (up to 3 variables).

Usage:
    python3 cascade_modeler.py --sample > scenario.json     # print an editable example
    python3 cascade_modeler.py --file scenario.json         # text report
    python3 cascade_modeler.py --file scenario.json --json  # machine-readable
    cat scenario.json | python3 cascade_modeler.py --file -
    python3 cascade_modeler.py --interactive                # answer prompts

Input JSON:
  baseline: annual_revenue, cash, monthly_net_burn   (monthly_net_burn = spend minus current revenue)
            optional existential_runway_months (default 6), escalation_runway_months (default 9)
  variables (1 to 3): name, description, probability (0..1, subjective), revenue_loss_pct (of annual
            revenue), extra_monthly_burn, one_time_cash_hit, timeline_days, domains [..], signals [..]
  cascades: from (domain), to (domain), mechanism, multiplier (>1). Applied to the losses when both
            domains are active in the severity level.
  hedges:   action, cost, impact, owner, deadline_days, probability_reduction (0..1)

Severity levels: base = the single most damaging variable alone, stress = the two most damaging,
severe = all. The combined probability multiplies independent probabilities, so it understates
correlated risks: treat it as a lower bound. All probabilities are subjective estimates.
Standard library only. Exit 0 on success, 2 on invalid input.
"""
import argparse
import json
import sys

SAMPLE = {
    "name": "Acme: key customer loss + funding delay + lead engineer exit",
    "baseline": {"annual_revenue": 2000000, "cash": 1960000, "monthly_net_burn": 140000,
                 "existential_runway_months": 6, "escalation_runway_months": 9},
    "variables": [
        {"name": "Key customer terminates", "description": "Largest customer (28% of revenue) gives 60 days notice",
         "probability": 0.15, "revenue_loss_pct": 28, "extra_monthly_burn": 0, "one_time_cash_hit": 0,
         "timeline_days": 60, "domains": ["cash", "revenue", "operations"],
         "signals": ["Executive sponsor silent for more than 3 weeks",
                     "Usage down more than 25% month on month",
                     "No review meeting booked 90 days before renewal"]},
        {"name": "Funding delayed 6 months", "description": "Round slips; bridge needed on worse terms",
         "probability": 0.25, "revenue_loss_pct": 0, "extra_monthly_burn": 10000, "one_time_cash_hit": 60000,
         "timeline_days": 120, "domains": ["cash", "people", "operations"],
         "signals": ["Fewer than 3 offers after 60 days of process",
                     "Lead investor asks for a 30+ day diligence extension"]},
        {"name": "Lead engineer resigns", "description": "Engineering lead and one senior leave",
         "probability": 0.20, "revenue_loss_pct": 5, "extra_monthly_burn": 15000, "one_time_cash_hit": 40000,
         "timeline_days": 30, "domains": ["engineering", "product", "revenue"],
         "signals": ["Two or more counter-offers required in 90 days",
                     "Unexpected career conversation requested"]},
    ],
    "cascades": [
        {"from": "revenue", "to": "cash", "mechanism": "Revenue loss raises net burn; runway compresses", "multiplier": 1.3},
        {"from": "cash", "to": "people", "mechanism": "Hiring freeze and uncertainty raise attrition", "multiplier": 1.2},
        {"from": "people", "to": "product", "mechanism": "Attrition slips the roadmap; customer value drops", "multiplier": 1.15},
    ],
    "hedges": [
        {"action": "Open a revolving credit line", "cost": 7500, "impact": "Buys about 4 months if loss hits before funding",
         "owner": "finance", "deadline_days": 45, "probability_reduction": 0.4},
        {"action": "12-month retention bonuses for 3 key engineers", "cost": 90000,
         "impact": "Locks critical people through the uncertainty", "owner": "people", "deadline_days": 30,
         "probability_reduction": 0.6},
        {"action": "Start a parallel funding process", "cost": 15000, "impact": "Closes before risks compound",
         "owner": "founder", "deadline_days": 7, "probability_reduction": 0.35},
    ],
}


class InputError(Exception):
    pass


def num(d, key, default=None):
    v = d.get(key, default)
    if not isinstance(v, (int, float)) or isinstance(v, bool):
        raise InputError("'%s' must be a number" % key)
    return v


def validate(data):
    if not isinstance(data, dict):
        raise InputError("top level must be an object")
    b = data.get("baseline")
    if not isinstance(b, dict):
        raise InputError("missing baseline")
    for k in ("annual_revenue", "cash", "monthly_net_burn"):
        if num(b, k) < 0:
            raise InputError("baseline.%s must be >= 0" % k)
    vs = data.get("variables")
    if not isinstance(vs, list) or not 1 <= len(vs) <= 3:
        raise InputError("need 1 to 3 variables (more than 3 is noise)")
    for v in vs:
        if not v.get("name"):
            raise InputError("every variable needs a name")
        p = num(v, "probability", 0.2)
        if not 0 <= p <= 1:
            raise InputError("variable '%s': probability must be 0..1" % v["name"])
        if not 0 <= num(v, "revenue_loss_pct", 0) <= 100:
            raise InputError("variable '%s': revenue_loss_pct must be 0..100" % v["name"])
        for k in ("extra_monthly_burn", "one_time_cash_hit", "timeline_days"):
            num(v, k, 0)
    for c in data.get("cascades", []):
        if not (c.get("from") and c.get("to")) or num(c, "multiplier", 1.0) < 1:
            raise InputError("cascade needs from, to and multiplier >= 1")


def active_domains(vs):
    return {d for v in vs for d in v.get("domains", [])}


def impact(data, vs):
    b = data["baseline"]
    rev = b["annual_revenue"]
    pct = min(100.0, sum(v.get("revenue_loss_pct", 0) for v in vs))
    doms = active_domains(vs)
    mult = 1.0
    applied = []
    if len(vs) > 1:
        for c in data.get("cascades", []):
            if c["from"] in doms and c["to"] in doms:
                mult *= c.get("multiplier", 1.0)
                applied.append(c)
    rev_lost = min(rev, rev * pct / 100 * mult)
    extra = sum(v.get("extra_monthly_burn", 0) for v in vs) * mult
    one_time = sum(v.get("one_time_cash_hit", 0) for v in vs)
    burn = b["monthly_net_burn"] + rev_lost / 12 + extra
    cash = max(0.0, b["cash"] - one_time)
    runway = cash / burn if burn > 0 else float("inf")
    exist = b.get("existential_runway_months", 6)
    esc = b.get("escalation_runway_months", 9)
    return {
        "variables": [v["name"] for v in vs],
        "revenue_lost": round(rev_lost),
        "revenue_lost_pct": round(rev_lost / rev * 100, 1) if rev else 0.0,
        "remaining_revenue": round(rev - rev_lost),
        "monthly_net_burn": round(burn),
        "cash_after": round(cash),
        "runway_months": None if runway == float("inf") else round(runway, 1),
        "cascade_multiplier": round(mult, 2),
        "cascades_applied": [c.get("mechanism", "%s -> %s" % (c["from"], c["to"])) for c in applied],
        "affected_domains": sorted(doms),
        "escalate": runway < esc,
        "existential": runway < exist,
    }


def severity_levels(data):
    vs = list(data["variables"])
    b = data["baseline"]

    def standalone(v):
        return (b["annual_revenue"] * v.get("revenue_loss_pct", 0) / 100 / 12
                + v.get("extra_monthly_burn", 0) + v.get("one_time_cash_hit", 0) / 12)

    vs.sort(key=standalone, reverse=True)
    levels = {"base": impact(data, vs[:1])}
    if len(vs) >= 2:
        levels["stress"] = impact(data, vs[:2])
    if len(vs) >= 3:
        levels["severe"] = impact(data, vs)
    return levels


def analyze(data):
    validate(data)
    b = data["baseline"]
    base_runway = b["cash"] / b["monthly_net_burn"] if b["monthly_net_burn"] > 0 else None
    combined = 1.0
    for v in data["variables"]:
        combined *= v.get("probability", 0.2)
    signals = []
    for v in data["variables"]:
        sig = v.get("signals") or [
            "Leading indicator for '%s' is 20%% or more worse than baseline" % v["name"],
            "Weekly review shows a 3-week trend in the wrong direction"]
        signals.append({"variable": v["name"], "timeline_days": v.get("timeline_days", 0),
                        "domains": v.get("domains", []), "signals": sig})
    hedges = sorted(data.get("hedges", []), key=lambda h: h.get("deadline_days", 9999))
    return {
        "name": data.get("name", "scenario"),
        "baseline_runway_months": None if base_runway is None else round(base_runway, 1),
        "combined_probability_lower_bound": round(combined, 4),
        "levels": severity_levels(data),
        "cascades": data.get("cascades", []),
        "early_warning": signals,
        "hedges": hedges,
    }


def money(x):
    return "{:,.0f}".format(x)


def render(r):
    out = ["SCENARIO: %s" % r["name"], "Baseline runway: %s months" % r["baseline_runway_months"],
           "Combined probability if all variables hit and are independent: %.1f%% (lower bound for correlated risks; subjective inputs)"
           % (r["combined_probability_lower_bound"] * 100), ""]
    for name, lv in r["levels"].items():
        out.append("%s: %s" % (name.upper(), ", ".join(lv["variables"])))
        out.append("  Revenue lost: %s (%.1f%%), remaining %s" % (money(lv["revenue_lost"]), lv["revenue_lost_pct"], money(lv["remaining_revenue"])))
        out.append("  Net burn per month: %s, cash after one-time hits: %s" % (money(lv["monthly_net_burn"]), money(lv["cash_after"])))
        out.append("  Runway: %s months" % lv["runway_months"])
        if lv["cascade_multiplier"] > 1:
            out.append("  Cascade amplifier %.2fx: %s" % (lv["cascade_multiplier"], "; ".join(lv["cascades_applied"])))
        out.append("  Escalate: %s | Existential: %s" % ("YES" if lv["escalate"] else "no", "YES" if lv["existential"] else "no"))
        out.append("")
    if r["cascades"]:
        out.append("CASCADE MAP")
        for i, c in enumerate(r["cascades"], 1):
            out.append("  [%d] %s -> %s (x%.2f): %s" % (i, c["from"], c["to"], c.get("multiplier", 1.0), c.get("mechanism", "")))
        out.append("")
    out.append("EARLY WARNING")
    for s in r["early_warning"]:
        out.append("  %s (impact within about %s days)" % (s["variable"], s["timeline_days"]))
        for sig in s["signals"]:
            out.append("    - " + sig)
    out.append("")
    if r["hedges"]:
        out.append("HEDGES (act now)")
        for h in r["hedges"]:
            out.append("  - %s | cost %s | %s | owner %s | within %s days" % (
                h.get("action"), money(h.get("cost", 0)), h.get("impact", ""), h.get("owner", "?"), h.get("deadline_days", "?")))
    return "\n".join(out)


def interactive():
    def ask(prompt, default, cast=float):
        raw = input("%s [%s]: " % (prompt, default)).strip()
        return cast(raw) if raw else default

    data = {"name": input("Scenario name: ").strip() or "scenario", "baseline": {}, "variables": [], "cascades": [], "hedges": []}
    data["baseline"] = {"annual_revenue": ask("Annual revenue", 2000000), "cash": ask("Cash", 1000000),
                        "monthly_net_burn": ask("Monthly net burn", 100000)}
    for i in range(1, 4):
        name = input("Variable %d name (empty to stop): " % i).strip()
        if not name:
            break
        data["variables"].append({
            "name": name, "probability": ask("  probability 0..1", 0.2),
            "revenue_loss_pct": ask("  revenue loss % of annual", 10), "extra_monthly_burn": ask("  extra monthly burn", 0),
            "one_time_cash_hit": ask("  one-time cash hit", 0), "timeline_days": ask("  timeline days", 90, int),
            "domains": [d.strip() for d in input("  domains (comma separated)\n  ").split(",") if d.strip()]})
    return data


def main():
    p = argparse.ArgumentParser(description="Compound scenario cascade modeler")
    p.add_argument("--file", help="JSON path, or - for stdin")
    p.add_argument("--sample", action="store_true")
    p.add_argument("--interactive", action="store_true")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    if a.sample:
        print(json.dumps(SAMPLE, indent=2))
        return 0
    try:
        if a.interactive:
            data = interactive()
        elif a.file:
            data = json.loads(sys.stdin.read() if a.file == "-" else open(a.file, encoding="utf-8").read())
        else:
            p.print_usage(sys.stderr)
            return 2
        res = analyze(data)
    except (OSError, ValueError, InputError, EOFError) as e:
        print("error: %s" % e, file=sys.stderr)
        return 2
    print(json.dumps(res, indent=2) if a.json else render(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
