#!/usr/bin/env python3
"""Total compensation and weighted decision matrix for job offers.

Usage:
  python3 offer_calc.py offers.json [--json]

Input (one currency, gross, annual; every field except "name" is optional, default 0;
the "#" notes below explain fields and are not valid JSON):
{
  "working_days_per_year": 260,      # used to value extra leave days
  "baseline_leave_days": 10,         # leave days treated as standard
  "offers": [
    {"name": "Offer A",
     "base": 150000, "signing_bonus": 25000, "target_bonus_pct": 15,
     "commission": 0, "relocation": 0,
     "equity_grant_total": 200000, "vesting_years": 4,
     "equity_risk_discount_pct": 0, "equity_refresh_annual": 0,
     "retirement_match_pct": 4, "health_employer": 15000, "other_benefits": 1000,
     "leave_days": 20, "remote_savings": 3000, "learning_budget": 2000, "other_perks": 0}
  ],
  "weights": {"Compensation": 25, "Career growth": 25},       # optional, should sum to 100
  "scores": {"Offer A": {"Compensation": 7, "Career growth": 7}}  # optional, 1-10
}

Year 1 includes signing bonus and relocation; ongoing excludes them and adds the
equity refresh. Equity is shown at face value and risk-adjusted by the stated
discount. Standard library only; reads one local file, prints a report.
Exit code 0 on success, 2 on input error. Not tax, legal or investment advice.
"""
import argparse
import json
import sys

NUM_FIELDS = (
    "base", "signing_bonus", "target_bonus_pct", "commission", "relocation",
    "equity_grant_total", "vesting_years", "equity_risk_discount_pct", "equity_refresh_annual",
    "retirement_match_pct", "health_employer", "other_benefits", "leave_days",
    "remote_savings", "learning_budget", "other_perks",
)


class InputError(ValueError):
    pass


def num(offer, key):
    value = offer.get(key, 0)
    if value is None:
        return 0.0
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise InputError("%s: %s must be a number" % (offer.get("name", "?"), key))
    if value < 0:
        raise InputError("%s: %s must not be negative" % (offer.get("name", "?"), key))
    return float(value)


def compute(offer, working_days=260.0, baseline_leave=10.0):
    v = {k: num(offer, k) for k in NUM_FIELDS}
    if v["equity_risk_discount_pct"] > 100:
        raise InputError("%s: equity_risk_discount_pct must be 0-100" % offer.get("name", "?"))
    base = v["base"]
    bonus = base * v["target_bonus_pct"] / 100.0
    equity_face = v["equity_grant_total"] / v["vesting_years"] if v["vesting_years"] else 0.0
    equity_adj = equity_face * (1 - v["equity_risk_discount_pct"] / 100.0)
    retirement = base * v["retirement_match_pct"] / 100.0
    benefits = retirement + v["health_employer"] + v["other_benefits"]
    day_rate = base / working_days if working_days else 0.0
    extra_leave_days = max(v["leave_days"] - baseline_leave, 0.0) if v["leave_days"] else 0.0
    leave_value = extra_leave_days * day_rate
    perks = leave_value + v["remote_savings"] + v["learning_budget"] + v["other_perks"]
    cash_ongoing = base + bonus + v["commission"]
    cash_year1 = cash_ongoing + v["signing_bonus"] + v["relocation"]
    year1 = cash_year1 + equity_adj + benefits + perks
    ongoing = cash_ongoing + equity_adj + v["equity_refresh_annual"] + benefits + perks
    year1_face = cash_year1 + equity_face + benefits + perks
    ongoing_face = cash_ongoing + equity_face + v["equity_refresh_annual"] + benefits + perks
    return {
        "name": offer.get("name", "?"),
        "base": base, "target_bonus": bonus, "commission": v["commission"],
        "signing_bonus": v["signing_bonus"], "relocation": v["relocation"],
        "cash_year1": cash_year1, "cash_ongoing": cash_ongoing,
        "equity_annual_face": equity_face, "equity_annual_risk_adjusted": equity_adj,
        "equity_risk_discount_pct": v["equity_risk_discount_pct"],
        "equity_refresh_annual": v["equity_refresh_annual"],
        "retirement_match": retirement, "benefits": benefits,
        "day_rate": day_rate, "extra_leave_days": extra_leave_days, "extra_leave_value": leave_value,
        "perks": perks,
        "total_year1": year1, "total_ongoing": ongoing,
        "total_year1_face": year1_face, "total_ongoing_face": ongoing_face,
    }


def weighted(weights, scores, names):
    if not weights:
        return None, []
    warnings = []
    for factor, w in weights.items():
        if isinstance(w, bool) or not isinstance(w, (int, float)) or w < 0:
            raise InputError("weight for %s must be a non-negative number" % factor)
    total_w = float(sum(weights.values()))
    if total_w <= 0:
        raise InputError("weights sum to 0")
    if abs(total_w - 100.0) > 1e-6:
        warnings.append("weights sum to %g, normalized to 100" % total_w)
    result = {}
    for name in names:
        row = (scores or {}).get(name)
        if row is None:
            raise InputError("no scores for %s" % name)
        s = 0.0
        for factor, w in weights.items():
            if factor not in row:
                raise InputError("%s: missing score for %s" % (name, factor))
            sc = row[factor]
            if isinstance(sc, bool) or not isinstance(sc, (int, float)):
                raise InputError("%s: score for %s must be a number" % (name, factor))
            if not 1 <= sc <= 10:
                warnings.append("%s: score for %s is %g, outside 1-10" % (name, factor, sc))
            s += sc * w / total_w
        result[name] = round(s, 2)
    ranked = sorted(result.items(), key=lambda kv: kv[1], reverse=True)
    if len(ranked) > 1 and ranked[0][1] - ranked[1][1] < 0.5:
        warnings.append("close call: %s and %s are within 0.5; check which weight flips the order"
                        % (ranked[0][0], ranked[1][0]))
    return result, warnings


def run(data, working_days=None, baseline=None):
    if not isinstance(data, dict) or not isinstance(data.get("offers"), list) or not data["offers"]:
        raise InputError("input needs a non-empty 'offers' list")
    wd = float(working_days if working_days is not None else data.get("working_days_per_year", 260))
    bl = float(baseline if baseline is not None else data.get("baseline_leave_days", 10))
    offers = [compute(o, wd, bl) for o in data["offers"]]
    names = [o["name"] for o in offers]
    if len(set(names)) != len(names):
        raise InputError("offer names must be unique")
    matrix, warnings = weighted(data.get("weights"), data.get("scores"), names)
    return {"offers": offers, "weighted_scores": matrix, "warnings": warnings}


def money(x):
    return "{:,.0f}".format(x)


ROWS = [
    ("Base", "base"), ("Target bonus", "target_bonus"), ("Commission", "commission"),
    ("Signing bonus (year 1)", "signing_bonus"), ("Relocation (year 1)", "relocation"),
    ("Equity per year, face", "equity_annual_face"),
    ("Equity per year, risk-adjusted", "equity_annual_risk_adjusted"),
    ("Equity refresh (ongoing)", "equity_refresh_annual"),
    ("Benefits", "benefits"), ("Perks (incl. extra leave)", "perks"),
    ("Year 1 total (risk-adjusted)", "total_year1"), ("Ongoing total (risk-adjusted)", "total_ongoing"),
    ("Year 1 total (equity at face)", "total_year1_face"), ("Ongoing total (equity at face)", "total_ongoing_face"),
]


def render(res):
    offers = res["offers"]
    first = offers[0]
    head = "| Component | " + " | ".join(o["name"] for o in offers)
    sep = "|---|" + "---|" * len(offers)
    if len(offers) > 1:
        head += " | " + " | ".join("%s vs %s" % (o["name"], first["name"]) for o in offers[1:])
        sep += "---|" * (len(offers) - 1)
    out = [head + " |", sep]
    for label, key in ROWS:
        cells = [money(o[key]) for o in offers]
        diffs = ["{:+,.0f}".format(o[key] - first[key]) for o in offers[1:]]
        out.append("| %s | %s |" % (label, " | ".join(cells + diffs)))
    out.append("")
    for o in offers:
        out.append("%s: extra leave %g days x %s per day = %s; equity discount %g%%" % (
            o["name"], o["extra_leave_days"], money(o["day_rate"]), money(o["extra_leave_value"]),
            o["equity_risk_discount_pct"]))
    if res["weighted_scores"]:
        out.append("")
        out.append("Weighted scores: " + ", ".join(
            "%s %.2f" % (k, v) for k, v in sorted(res["weighted_scores"].items(), key=lambda kv: -kv[1])))
    for w in res["warnings"]:
        out.append("Warning: " + w)
    out.append("")
    out.append("Pre-tax figures. Not tax, legal or investment advice.")
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("input", help="JSON file with offers, optional weights and scores")
    ap.add_argument("--json", action="store_true", help="print JSON instead of a Markdown table")
    args = ap.parse_args(argv)
    try:
        with open(args.input, encoding="utf-8") as f:
            data = json.load(f)
        res = run(data)
    except (OSError, ValueError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(render(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
