#!/usr/bin/env python3
"""review_checks.py -- deterministic gates for reviewing a startup financial model.

Three checks, one JSON in, one JSON out:

1. Data sufficiency gate: which critical figures are missing for the revenue model.
   Three or more missing means the review switches to the qualitative path; nothing
   is estimated to fill the gap.
2. Implausibility guards: extracted figures that are probably an extraction error
   (scale, percent typed as a whole number, aggregate revenue read as ARPU, growth
   or burn far outside any normal range). Each flag asks for confirmation; none
   corrects a value silently.
3. Checklist score: the 46-item review checklist (references/model-review-checklist.md).
   Items whose gate does not match the company profile are set to not applicable
   by this script, never by the reviewer. pass = 1, warn = 0.5, fail = 0, n/a excluded.
   Bands: strong >= 85, solid >= 70, needs work >= 50, major revision below 50.

Input (see --example):
  {"currency": "TRY" | "USD",
   "profile": {"stage": "pre-seed|seed|series-a|series-b|later", "geography": "TR|US|EU|UK|other",
               "sector": "saas|ai-native|usage-based|marketplace|transactional|hardware|project|
                          consumer-subscription|services|retail|other",
               "traits": ["multi-currency", "multi-entity", "multi-market", "annual-contracts",
                          "ai-powered", "grants"],
               "format": "spreadsheet|partial|deck|conversational"},
   "headcount": 6,
   "figures": {"cash": .., "monthly_net_burn": .., "gross_margin": 0.0-1.0, "mrr": ..,
               "growth_rate_monthly": 0.0-1.0, "cac": .., "customers": .., "arpu_monthly": ..,
               "grr": .., "gmv": .., "take_rate": .., "unit_cost": .., "asp": ..,
               "subscribers": .., "monthly_revenue": .., "monthly_expenses_extracted": ..},
   "checklist": {"S01": "pass", "R11": "warn", ...}}

Usage:
  python3 review_checks.py --example > review.json
  python3 review_checks.py --input review.json [--json]

Standard library only. Exit 0 on success (flags are findings, not errors), 2 on unusable input.
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any, Dict, List, Optional

CURRENCIES = ("TRY", "USD")
STATUSES = ("pass", "warn", "fail", "na")
SEED_PLUS = ("seed", "series-a", "series-b", "later")
SERIES_A_PLUS = ("series-a", "series-b", "later")

# id, category, label, stage gate, geography/trait gate, sector/trait gate, spreadsheet only
_ITEMS = [
    ("S01", "structure", "Inputs live in one assumptions area", "all", None, None, True),
    ("S02", "structure", "A reader finds summary and detail in minutes", "all", None, None, True),
    ("S03", "structure", "Actuals and projections are visibly separated", "all", None, None, True),
    ("S04", "structure", "Scenario selector drives the key drivers", "all", None, None, True),
    ("S05", "structure", "Figures match the pitch deck", "all", None, None, True),
    ("S06", "structure", "Version and date are stated", "all", None, None, True),
    ("S07", "structure", "Monthly horizon fits the stage", "all", None, None, True),
    ("S08", "structure", "No circular references or error values", "all", None, None, True),
    ("S09", "structure", "Sign conventions and grouping are consistent", "all", None, None, True),
    ("R10", "revenue", "Revenue is built from drivers, not a curve", "all", None, None, False),
    ("R11", "revenue", "Churn is explicit and non-zero", "all", None, None, False),
    ("R12", "revenue", "Price points, ramps and discounts are documented", "all", None, None, False),
    ("R13", "revenue", "Expansion revenue has a mechanism", "all", None, None, False),
    ("R14", "revenue", "Cost of revenue matches the business model", "all", None, None, False),
    ("R15", "revenue", "CAC is fully loaded", "all", None, None, False),
    ("R16", "revenue", "CAC payback is computed with a stated method", "all", None, None, False),
    ("R17", "revenue", "LTV/CAC inputs shown, assumed vs observed labelled", "seed+", None, None, False),
    ("R18", "revenue", "Sales capacity limits revenue", "all", None, None, False),
    ("R19", "revenue", "Conversion rates are grounded", "all", None, None, False),
    ("C20", "cash", "A role-based hiring plan drives expenses", "all", None, None, True),
    ("C21", "cash", "Employer burden is loaded on salaries", "all", None, None, True),
    ("C22", "cash", "Working capital timing reaches cash", "all", None, None, True),
    ("C23", "cash", "Runway arithmetic is right and consistent", "all", None, None, True),
    ("C24", "cash", "Runway length fits the stage", "all", None, None, True),
    ("C25", "cash", "The cash-out month is explicit", "all", None, None, True),
    ("C26", "cash", "Step costs appear at their thresholds", "all", None, None, True),
    ("C27", "cash", "Operating cost grows with revenue", "all", None, None, True),
    ("C28", "cash", "FX and inflation sensitivity", "all", ["multi-currency", "TR"], None, True),
    ("C29", "cash", "Each legal entity stays solvent", "all", ["multi-entity"], None, True),
    ("C30", "cash", "Turkish employment costs itemised (SGK, severance provision)", "all", ["TR"], None, True),
    ("C31", "cash", "Grants and incentives modelled with reimbursement timing", "all", ["TR", "grants"], None, True),
    ("C32", "cash", "KDV (VAT) cash timing and refunds", "all", ["TR"], None, True),
    ("M33", "metrics", "KPI summary is visible", "all", None, None, False),
    ("M34", "metrics", "Burn multiple tracked and computed right", "seed+", None, None, False),
    ("M35", "metrics", "Benchmarks used as context, not proof", "all", None, None, False),
    ("B36", "bridge", "Raise, runway, milestones and next round link up", "all", None, None, False),
    ("B37", "bridge", "Next-round milestones are specific", "all", None, None, False),
    ("B38", "bridge", "Dilution of the raise is shown", "seed+", None, None, False),
    ("X39", "sector", "Marketplace: both sides modelled", "all", None, ["marketplace"], False),
    ("X40", "sector", "AI: inference cost in gross margin", "all", None, ["ai-native", "usage-based", "ai-powered"], False),
    ("X41", "sector", "Hardware or project: milestones, capex, working capital", "all", None,
     ["hardware", "hardware-subscription", "project"], False),
    ("X42", "sector", "Usage-based: cost scales with consumption", "all", None, ["usage-based"], False),
    ("X43", "sector", "Consumer subscription: cohort retention", "all", None, ["consumer-subscription"], False),
    ("X44", "sector", "Annual contracts: deferred revenue", "all", None, ["annual-contracts"], False),
    ("O45", "overall", "A five-minute audit is possible", "all", None, None, False),
    ("O46", "overall", "CAC, payback and NRR by market", "all", ["multi-market"], None, False),
]
CHECKLIST = [{"id": i, "category": c, "label": lbl, "stage": st, "geo": g, "sector": sec, "spreadsheet_only": so}
             for i, c, lbl, st, g, sec, so in _ITEMS]
_BY_ID = {i["id"]: i for i in CHECKLIST}

CORE_FIELDS = ("cash", "monthly_net_burn", "gross_margin")
# Each entry is a list of requirements; a tuple means any one of its fields is enough.
MODEL_FIELDS: Dict[str, List[Any]] = {
    "saas": ["mrr", "growth_rate_monthly", "cac"],
    "ai-native": ["mrr", "growth_rate_monthly", "cac"],
    "usage-based": ["mrr", "growth_rate_monthly", "cac"],
    "transactional": ["mrr", "growth_rate_monthly", "cac"],
    "marketplace": [("gmv", "take_rate"), "growth_rate_monthly"],
    "hardware": ["unit_cost", "asp", "growth_rate_monthly"],
    "hardware-subscription": ["unit_cost", "asp", "growth_rate_monthly"],
    "project": ["monthly_revenue"],
    "consumer-subscription": [("mrr", "subscribers"), "growth_rate_monthly", "cac"],
    "services": ["monthly_revenue"],
    "retail": ["monthly_revenue", "growth_rate_monthly"],
    "other": ["monthly_revenue"],
}

# Monthly net burn per head below which the figures are probably in thousands (as_of 2026-10, review yearly).
MIN_BURN_PER_HEAD = {"USD": 1000.0, "TRY": 25000.0}

EXAMPLE = {
    "currency": "TRY",
    "profile": {"stage": "seed", "geography": "TR", "sector": "saas", "traits": ["grants"], "format": "spreadsheet"},
    "headcount": 7,
    "figures": {"cash": 18000000, "monthly_net_burn": 1500000, "gross_margin": 0.78, "mrr": 420000,
                "growth_rate_monthly": 0.07, "cac": 9000, "customers": 140, "arpu_monthly": 3000,
                "grr": 0.88, "monthly_expenses_extracted": 1700000},
    "checklist": {"S01": "pass", "S04": "warn", "R10": "pass", "R11": "fail", "C21": "warn", "C30": "fail",
                  "C32": "warn", "B36": "pass"},
}


class InputError(ValueError):
    """Unusable input."""


def _present(figures: Dict[str, Any], key: str) -> bool:
    v = figures.get(key)
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _gate_matches(gate: Optional[List[str]], values: List[str]) -> bool:
    return gate is None or any(g in values for g in gate)


def applicable_ids(profile: Dict[str, Any]) -> List[str]:
    """Checklist ids whose stage, geography/trait, sector/trait and format gates match the profile."""
    stage = str(profile.get("stage") or "").lower()
    geo = str(profile.get("geography") or "").upper()
    sector = str(profile.get("sector") or "").lower()
    traits = [str(t).lower() for t in (profile.get("traits") or [])]
    fmt = str(profile.get("format") or "spreadsheet").lower()
    out = []
    for item in CHECKLIST:
        if item["stage"] == "seed+" and stage not in SEED_PLUS:
            continue
        if item["geo"] is not None and not _gate_matches(item["geo"], [geo] + traits):
            continue
        if item["sector"] is not None and not _gate_matches(item["sector"], [sector] + traits):
            continue
        if item["spreadsheet_only"] and fmt in ("deck", "conversational"):
            continue
        out.append(item["id"])
    return out


def _band(score: float) -> str:
    if score >= 85:
        return "strong"
    if score >= 70:
        return "solid"
    if score >= 50:
        return "needs work"
    return "major revision"


def score_checklist(statuses: Dict[str, Any], profile: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(statuses, dict):
        raise InputError("'checklist' must be an object of id -> status")
    for k, v in statuses.items():
        if k not in _BY_ID:
            raise InputError("unknown checklist id %r (expected S01..O46)" % k)
        if v not in STATUSES:
            raise InputError("checklist %s: status must be one of %s, got %r" % (k, ", ".join(STATUSES), v))
    applicable = set(applicable_ids(profile or {}))
    items: Dict[str, str] = {}
    overrides = []
    unassessed = []
    for item in CHECKLIST:
        i = item["id"]
        given = statuses.get(i)
        if i not in applicable:
            items[i] = "na"
            if given not in (None, "na"):
                overrides.append(i)
        elif given is None:
            unassessed.append(i)
        else:
            items[i] = given
    counted = [s for s in items.values() if s != "na"]
    points = sum(1.0 if s == "pass" else 0.5 if s == "warn" else 0.0 for s in counted)
    score = round(points / len(counted) * 100, 1) if counted else None
    by_cat: Dict[str, Dict[str, int]] = {}
    for item in CHECKLIST:
        s = items.get(item["id"])
        if s is None:
            continue
        cat = by_cat.setdefault(item["category"], {"pass": 0, "warn": 0, "fail": 0, "na": 0})
        cat[s] += 1
    return {"score_pct": score, "band": _band(score) if score is not None else "not scored",
            "counted": len(counted), "pass": counted.count("pass"), "warn": counted.count("warn"),
            "fail": counted.count("fail"), "na": sum(1 for s in items.values() if s == "na"),
            "unassessed": unassessed, "complete": not unassessed, "gated_overrides": overrides,
            "by_category": by_cat, "items": items}


def data_sufficiency(figures: Dict[str, Any], revenue_model: str) -> Dict[str, Any]:
    model = str(revenue_model or "").lower()
    if model not in MODEL_FIELDS:
        raise InputError("unknown sector %r; use one of %s" % (revenue_model, ", ".join(sorted(MODEL_FIELDS))))
    missing = [f for f in CORE_FIELDS if not _present(figures, f)]
    for req in MODEL_FIELDS[model]:
        if isinstance(req, tuple):
            if not any(_present(figures, f) for f in req):
                missing.append(" or ".join(req))
        elif not _present(figures, req):
            missing.append(req)
    if len(missing) >= 3:
        gate = "insufficient"
        action = ("Three or more critical figures are missing. Do not estimate them: ask the founder for the "
                  "numbers (mark them founder-provided), or run the qualitative path: checklist only, runway and "
                  "unit economics reported as not computed.")
    elif missing:
        gate = "partial"
        action = "Ask for the missing figures; compute only the metrics whose inputs are present."
    else:
        gate = "quantitative"
        action = "All critical figures present."
    return {"sector": model, "missing": missing, "count": len(missing), "gate": gate, "action": action}


def markup_to_margin(markup: float) -> float:
    """A margin quoted on cost is a markup: margin on revenue = markup / (1 + markup)."""
    return markup / (1.0 + markup)


def _flag(code: str, message: str) -> Dict[str, str]:
    return {"code": code, "message": message}


def implausibility(figures: Dict[str, Any], stage: str, currency: str,
                   headcount: Optional[float] = None) -> List[Dict[str, str]]:
    f = {k: v for k, v in figures.items() if _present(figures, k)}
    stage = str(stage or "").lower()
    flags: List[Dict[str, str]] = []
    pct_whole = set()
    for key in ("gross_margin", "growth_rate_monthly", "take_rate", "grr"):
        v = f.get(key)
        limit = 2.0 if key == "grr" else 1.0
        if v is not None and v >= limit and v <= 100:
            pct_whole.add(key)
            flags.append(_flag("PERCENT_AS_WHOLE_NUMBER",
                               "%s = %g looks like a percent typed as a whole number; ratios are 0-1." % (key, v)))
    mrr = f.get("mrr")
    revenue = mrr if mrr is not None else f.get("monthly_revenue")
    arpu, customers = f.get("arpu_monthly"), f.get("customers")
    if arpu is not None and mrr is not None and mrr > 0 and (customers or 0) > 1 and arpu >= mrr:
        flags.append(_flag("ARPU_ABOVE_MRR", "ARPU %g is not below total MRR %g with %g customers: probably "
                                             "aggregate revenue; divide by the customer count." % (arpu, mrr, customers)))
    g = f.get("growth_rate_monthly")
    if g is not None and "growth_rate_monthly" not in pct_whole:
        if g >= 0.5:
            flags.append(_flag("GROWTH_TOO_HIGH", "Monthly growth %.0f%% is far above any sustained rate; check "
                                                  "two adjacent lumpy months or a typo." % (g * 100)))
        if g == 0 and (mrr or 0) > 0 and (customers or 0) > 0:
            flags.append(_flag("GROWTH_ZERO_PLACEHOLDER", "Growth is exactly 0 with revenue and customers: "
                                                          "probably a placeholder; leave it empty if unknown."))
    burn = f.get("monthly_net_burn")
    if burn is not None and revenue is not None and revenue > 0:
        mult = 10.0 if stage in SERIES_A_PLUS else 20.0 if stage in SEED_PLUS else None
        if mult is not None and burn > mult * revenue:
            flags.append(_flag("BURN_VS_REVENUE", "Net burn %g is more than %gx monthly revenue %g at %s: check "
                                                  "scale and whether revenue is monthly." % (burn, mult, revenue, stage)))
    grr = f.get("grr")
    if grr is not None and "grr" not in pct_whole and grr > 1.0:
        flags.append(_flag("GRR_ABOVE_ONE", "Gross revenue retention %g is above 1: GRR excludes expansion; "
                                            "this is probably NRR." % grr))
    if burn is not None and burn > 0 and mrr and g and g > 0 and "growth_rate_monthly" not in pct_whole:
        net_new_arr = mrr * g * 12.0
        bm = burn / net_new_arr
        if bm > 10:
            flags.append(_flag("BURN_MULTIPLE_EXTREME", "Burn multiple %.1fx (net burn / net new ARR, monthly): "
                                                        "check burn, MRR and growth before grading it." % bm))
    spent = f.get("monthly_expenses_extracted")
    if spent is not None and burn is not None and (headcount or 0) > 0:
        implied = burn + (revenue or 0.0)
        if implied > 0 and spent < 0.5 * implied:
            flags.append(_flag("EXPENSE_COVERAGE_LOW", "Extracted expenses %g cover under half of burn plus revenue "
                                                       "%g: a department, commissions or contractors are probably "
                                                       "missing." % (spent, implied)))
    cash = f.get("cash")
    if cash is not None and cash == 0 and stage in SEED_PLUS:
        flags.append(_flag("CASH_ZERO", "Cash is exactly 0 for a %s company: confirm, or leave it empty if unknown."
                           % stage))
    floor = MIN_BURN_PER_HEAD.get(currency)
    if floor and burn is not None and burn > 0 and (headcount or 0) >= 3 and burn / headcount < floor:
        flags.append(_flag("SCALE_SUSPECT", "Net burn %g for %g people is under %g %s per head a month: the model "
                                            "is probably in thousands or millions; check its unit header."
                           % (burn, headcount, floor, currency)))
    return flags


def run(spec: Any) -> Dict[str, Any]:
    if not isinstance(spec, dict):
        raise InputError("input must be a JSON object")
    currency = spec.get("currency")
    if currency not in CURRENCIES:
        raise InputError("currency must be TRY or USD, got %r" % currency)
    profile = spec.get("profile") or {}
    if not isinstance(profile, dict):
        raise InputError("'profile' must be an object")
    figures = spec.get("figures") or {}
    if not isinstance(figures, dict):
        raise InputError("'figures' must be an object")
    headcount = spec.get("headcount")
    if headcount is not None and (isinstance(headcount, bool) or not isinstance(headcount, (int, float)) or headcount < 0):
        raise InputError("headcount must be a non-negative number")
    sector = profile.get("sector") or "other"
    return {"schema": "model-review-checks/1", "currency": currency, "profile": profile,
            "data_sufficiency": data_sufficiency(figures, sector),
            "flags": implausibility(figures, profile.get("stage", ""), currency, headcount),
            "checklist": score_checklist(spec.get("checklist") or {}, profile)}


def render(res: Dict[str, Any]) -> str:
    ds, ck = res["data_sufficiency"], res["checklist"]
    out = ["MODEL REVIEW CHECKS (%s)" % res["currency"], ""]
    out.append("Data sufficiency: %s (%d missing%s)" % (ds["gate"], ds["count"],
                                                        ": " + ", ".join(ds["missing"]) if ds["missing"] else ""))
    out.append("  " + ds["action"])
    out.append("")
    out.append("Implausibility flags: %d" % len(res["flags"]))
    for fl in res["flags"]:
        out.append("  [%s] %s" % (fl["code"], fl["message"]))
    out.append("")
    score = "-" if ck["score_pct"] is None else "%.1f%%" % ck["score_pct"]
    out.append("Checklist: %s (%s), %d scored: %d pass, %d warn, %d fail; %d not applicable"
               % (score, ck["band"], ck["counted"], ck["pass"], ck["warn"], ck["fail"], ck["na"]))
    if ck["unassessed"]:
        out.append("  Provisional: the score is final only when every applicable item is assessed.")
        out.append("  Not yet assessed (%d): %s" % (len(ck["unassessed"]), ", ".join(ck["unassessed"])))
    if ck["gated_overrides"]:
        out.append("  Set to n/a by gate: %s" % ", ".join(ck["gated_overrides"]))
    return "\n".join(out)


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="review_checks.py",
                                 description="Data sufficiency gate, implausibility guards and checklist score "
                                             "for a startup financial model review.")
    ap.add_argument("--input", help="review JSON (see --example)")
    ap.add_argument("--example", action="store_true", help="print a sample input and exit")
    ap.add_argument("--json", action="store_true", help="emit JSON instead of text")
    args = ap.parse_args(argv)
    if args.example:
        print(json.dumps(EXAMPLE, indent=2, ensure_ascii=False))
        return 0
    if not args.input:
        ap.error("--input is required (or use --example)")
    try:
        with open(args.input, "r", encoding="utf-8") as fh:
            res = run(json.load(fh))
    except (OSError, json.JSONDecodeError, InputError) as err:
        sys.stderr.write("review_checks.py: %s\n" % err)
        return 2
    print(json.dumps(res, indent=2, ensure_ascii=False) if args.json else render(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
