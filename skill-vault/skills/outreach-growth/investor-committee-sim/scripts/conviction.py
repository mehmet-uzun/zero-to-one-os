#!/usr/bin/env python3
"""Score a simulated investment committee: 28 dimension statuses in, conviction score and capped verdict out.

The verdict comes from code, never from the model or from partner stances:
  conviction = (strong * 1.0 + moderate * 0.5) / applicable * 100
  applicable excludes not_applicable and to_confirm
  >= 75 invest, >= 50 more_diligence, < 50 pass
  startup-side dealbreaker -> hard_pass
  fund-fit dealbreaker (the fund is illustrative) -> at most more_diligence
  more than 6 to_confirm -> held at more_diligence (cap from invest, floor from pass)

Input is refused (exit 2) when it carries a real person or fund name: closed key sets,
partners only as the role labels visionary, operator, analyst, portfolio holdings only as
anonymous ids (P1, P2), and a text scan for fund-like names, honorifics, handles, emails and
person profile URLs. A refusal names where the value was, never the value.

Usage:
  python3 conviction.py --input committee.json            # markdown report
  python3 conviction.py --input committee.json --json     # JSON result
  cat committee.json | python3 conviction.py --json --output result.json
"""
import argparse
import json
import re
import sys

SCHEMA = "investor-committee-sim/1"
LABEL = ("Simulated investment committee with illustrative partner roles. "
         "Not an investor decision, not a term sheet signal and not customer evidence.")

ROLES = ("visionary", "operator", "analyst")
STAGES = ("pre-seed", "seed", "series-a")
STATUSES = ("strong_conviction", "moderate_conviction", "concern", "dealbreaker",
            "not_applicable", "to_confirm")
EVIDENCE_STATUSES = ("strong_conviction", "moderate_conviction", "concern", "dealbreaker")
VERDICTS = ("invest", "more_diligence", "pass", "hard_pass")
STANCES = ("invest", "more_diligence", "pass")
DECISION_MODELS = ("unanimous", "majority", "champion")
CURRENCIES = ("TRY", "USD")

INVEST_AT = 75.0
DILIGENCE_AT = 50.0
MAX_TO_CONFIRM = 6
MIN_APPLICABLE = 8
FUND_FIT = "Fund Fit"

_CATS = [
    ("Team", ["team_founder_market_fit", "team_complementary_skills", "team_execution_speed",
              "team_coachability"]),
    ("Market", ["market_size_credibility", "market_timing", "market_growth_trajectory",
                "market_entry_barriers"]),
    ("Product", ["product_differentiation", "product_traction_evidence", "product_technical_moat",
                 "product_user_love"]),
    ("Business Model", ["biz_unit_economics", "biz_pricing_power", "biz_scalability",
                        "biz_gross_margins"]),
    ("Financials", ["fin_capital_efficiency", "fin_runway_plan", "fin_path_to_next_round",
                    "fin_revenue_quality"]),
    ("Risk", ["risk_single_point_failure", "risk_regulatory", "risk_competitive_response",
              "risk_customer_concentration"]),
    (FUND_FIT, ["fit_thesis_alignment", "fit_portfolio_conflict", "fit_stage_match", "fit_value_add"]),
]
DIMENSIONS = [{"id": i, "category": cat} for cat, ids in _CATS for i in ids]
CATEGORY = {d["id"]: d["category"] for d in DIMENSIONS}

# When this data is missing at this stage, the absence is the finding: to_confirm becomes concern.
ABSENCE_IS_FINDING = {
    "pre-seed": (),
    "seed": ("product_traction_evidence",),
    "series-a": ("product_traction_evidence", "biz_unit_economics", "biz_gross_margins",
                 "fin_revenue_quality"),
}

# Short form of the dealbreaker table (references/dimensions.md).
DEALBREAKER_RULES = {
    "team_founder_market_fit": "no domain experience and no credible reason this team should win",
    "team_coachability": "repeated, documented hostility to feedback",
    "market_size_credibility": "reachable market provably too small for a fund-returning outcome",
    "product_traction_evidence": "seed or later: no paying customer and no pipeline after 6+ months",
    "biz_unit_economics": "series-a: negative unit economics with no trend and no structural fix",
    "fin_runway_plan": "under 6 months runway, no funding pipeline, milestones out of reach",
    "risk_single_point_failure": "one customer above 80% of revenue, or one platform with no exit path",
    "risk_regulatory": "core activity illegal or about to be banned in key markets, no pivot",
    "fit_portfolio_conflict": "the fund already holds a direct competitor in the same segment",
}

# --- named-entity guard -------------------------------------------------------------------------

NAMED_KEYS = {"name", "names", "fund_name", "firm", "firm_name", "partner", "partner_name",
              "partner_names", "person", "people", "investor", "investor_name", "investors", "gp",
              "lp", "bio", "background", "linkedin", "email", "author", "founder_name",
              "company_name", "full_name", "contact"}
KEYS = {
    "": {"schema", "stage", "startup", "fund", "portfolio", "partners", "dimensions"},
    "startup": {"sector", "segment", "customer_segments", "ask_amount", "currency"},
    "fund": {"thesis_sectors", "stages", "check_min", "check_max", "currency", "decision_model"},
    "portfolio": {"id", "sector", "segment", "customer_segments", "status"},
    "partners": {"role", "stance", "focus_areas"},
    "dimensions": {"id", "status", "evidence", "question", "raised_by"},
}
_UP = "A-ZÇĞİÖŞÜ"
_FUND_SUFFIX = (r"(?:Ventures|Venture\s+Partners|Capital|Partners|VC|Fund|Funds|Investments|"
                r"Holdings|Girişim\s+Sermayesi|Fonu|GSYF)")
_FUND_RE = re.compile(r"(?<![\w-])([" + _UP + r"][\w&'.-]*)\s+" + _FUND_SUFFIX + r"(?![\w])")
_GENERIC_BEFORE_SUFFIX = {
    "the", "a", "an", "our", "their", "its", "this", "that", "no", "any", "other", "key", "some",
    "working", "venture", "human", "growth", "seed", "series", "pre-seed", "preseed", "social",
    "intellectual", "risk", "private", "public", "debt", "equity", "early", "late", "corporate",
    "sovereign", "index", "mutual", "hedge", "pension", "emergency", "startup", "innovation",
    "limited", "general", "managing", "junior", "senior", "founding", "co", "analyst", "operator",
    "visionary", "bu", "şu", "bir", "her", "seri", "tohum", "melek",
}
_HONORIFIC_RE = re.compile(r"(?<![\w])(?:Mr|Mrs|Ms|Mx|Dr|Prof|Sayın)\.?\s+[" + _UP + r"]")
_HANDLE_RE = re.compile(r"(?<![\w.@])@[A-Za-z0-9_]{2,}")
_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_PERSON_URL_RE = re.compile(
    r"(?:linkedin\.com/(?:mwlite/)?(?:in|pub)/|crunchbase\.com/person/|(?:^|[/.])x\.com/|"
    r"twitter\.com/|instagram\.com/|facebook\.com/)", re.IGNORECASE)
_PORTFOLIO_ID_RE = re.compile(r"^P\d{1,3}$")

NAMED_MESSAGE = ("names of real people or funds are not accepted: partners are the role labels "
                 "visionary, operator and analyst, portfolio holdings are anonymous ids (P1, P2), and "
                 "the fund is described only by thesis sectors, stages, check size and decision model")


class InputError(Exception):
    def __init__(self, code, message, where=None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.where = list(where or [])


def _norm_role(value):
    if not isinstance(value, str):
        return None
    v = value.strip().lower()
    if v.startswith("the "):
        v = v[4:].strip()
    return v if v in ROLES else None


def _text_names_entity(text):
    for m in _FUND_RE.finditer(text):
        if m.group(1).lower() not in _GENERIC_BEFORE_SUFFIX:
            return True
    return bool(_HONORIFIC_RE.search(text) or _HANDLE_RE.search(text) or _EMAIL_RE.search(text)
                or _PERSON_URL_RE.search(text))


def _scan_strings(value, path, out):
    if isinstance(value, str):
        if _text_names_entity(value):
            out.append(path)
    elif isinstance(value, dict):
        for k, v in value.items():
            _scan_strings(v, "%s.%s" % (path, k) if path else str(k), out)
    elif isinstance(value, list):
        for i, v in enumerate(value):
            _scan_strings(v, "%s[%d]" % (path, i), out)


def guard_named_entities(data):
    """Return (named_paths, unknown_key_paths). Paths only, never values."""
    named, unknown = [], []

    def check_keys(obj, level, path):
        for k in obj:
            p = "%s.%s" % (path, k) if path else str(k)
            if str(k).strip().lower() in NAMED_KEYS:
                named.append(p)
            elif k not in KEYS[level]:
                unknown.append(p)

    if not isinstance(data, dict):
        return named, unknown
    check_keys(data, "", "")
    for level in ("startup", "fund"):
        if isinstance(data.get(level), dict):
            check_keys(data[level], level, level)
    for level in ("portfolio", "partners", "dimensions"):
        items = data.get(level)
        if isinstance(items, list):
            for i, item in enumerate(items):
                if isinstance(item, dict):
                    check_keys(item, level, "%s[%d]" % (level, i))
    for i, p in enumerate(data.get("partners") or [] if isinstance(data.get("partners"), list) else []):
        if isinstance(p, dict) and "role" in p and _norm_role(p["role"]) is None:
            named.append("partners[%d].role" % i)
    for i, d in enumerate(data.get("dimensions") or [] if isinstance(data.get("dimensions"), list) else []):
        if isinstance(d, dict) and d.get("raised_by") is not None and _norm_role(d["raised_by"]) is None:
            named.append("dimensions[%d].raised_by" % i)
    for i, h in enumerate(data.get("portfolio") or [] if isinstance(data.get("portfolio"), list) else []):
        if isinstance(h, dict) and not (isinstance(h.get("id"), str) and _PORTFOLIO_ID_RE.match(h["id"])):
            named.append("portfolio[%d].id" % i)
    _scan_strings(data, "", named)
    seen, dedup = set(), []
    for p in named:
        if p not in seen:
            seen.add(p)
            dedup.append(p)
    return dedup, unknown


# --- validation ---------------------------------------------------------------------------------

def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _str_list(v):
    return isinstance(v, list) and all(isinstance(x, str) for x in v)


def validate(data):
    named, unknown = guard_named_entities(data)
    if named:
        raise InputError("NAMED_ENTITY", NAMED_MESSAGE, named)
    errors = []
    if not isinstance(data, dict):
        raise InputError("INVALID_INPUT", "input must be a JSON object", ["$"])
    errors += ["%s: field not allowed" % p for p in unknown]
    if "schema" in data and data["schema"] != SCHEMA:
        errors.append("schema: must be %s" % SCHEMA)
    if data.get("stage") not in STAGES:
        errors.append("stage: must be one of %s" % ", ".join(STAGES))

    dims = data.get("dimensions")
    if not isinstance(dims, list):
        errors.append("dimensions: must be a list of 28 items")
        dims = []
    seen = set()
    for i, d in enumerate(dims):
        if not isinstance(d, dict):
            errors.append("dimensions[%d]: must be an object" % i)
            continue
        did = d.get("id")
        if did not in CATEGORY:
            errors.append("dimensions[%d].id: unknown dimension" % i)
            continue
        if did in seen:
            errors.append("dimensions[%d].id: duplicate %s" % (i, did))
        seen.add(did)
        st = d.get("status")
        if st not in STATUSES:
            errors.append("dimensions[%d].status: must be one of %s" % (i, ", ".join(STATUSES)))
        elif st in EVIDENCE_STATUSES:
            ev = d.get("evidence")
            if not isinstance(ev, str) or not ev.strip():
                errors.append("dimensions[%d].evidence: required for %s" % (i, st))
        for f in ("evidence", "question"):
            if f in d and not isinstance(d[f], str):
                errors.append("dimensions[%d].%s: must be text" % (i, f))
    missing = [x["id"] for x in DIMENSIONS if x["id"] not in seen]
    if missing:
        errors.append("dimensions: missing %s" % ", ".join(missing))

    st_up = data.get("startup")
    if st_up is not None:
        if not isinstance(st_up, dict):
            errors.append("startup: must be an object")
        else:
            if "customer_segments" in st_up and not _str_list(st_up["customer_segments"]):
                errors.append("startup.customer_segments: must be a list of text")
            if "ask_amount" in st_up and (not _num(st_up["ask_amount"]) or st_up["ask_amount"] < 0):
                errors.append("startup.ask_amount: must be a non-negative number")
            if "currency" in st_up and st_up["currency"] not in CURRENCIES:
                errors.append("startup.currency: must be TRY or USD")
            if "ask_amount" in st_up and "currency" not in st_up:
                errors.append("startup.currency: required with ask_amount")

    fund = data.get("fund")
    if fund is not None:
        if not isinstance(fund, dict):
            errors.append("fund: must be an object")
        else:
            for f in ("thesis_sectors", "stages"):
                if f in fund and not _str_list(fund[f]):
                    errors.append("fund.%s: must be a list of text" % f)
            if "stages" in fund and _str_list(fund["stages"]):
                bad = [s for s in fund["stages"] if s not in STAGES]
                if bad:
                    errors.append("fund.stages: each must be one of %s" % ", ".join(STAGES))
            for f in ("check_min", "check_max"):
                if f in fund and (not _num(fund[f]) or fund[f] < 0):
                    errors.append("fund.%s: must be a non-negative number" % f)
            if _num(fund.get("check_min")) and _num(fund.get("check_max")) and fund["check_min"] > fund["check_max"]:
                errors.append("fund.check_min: larger than check_max")
            if ("check_min" in fund or "check_max" in fund) and fund.get("currency") not in CURRENCIES:
                errors.append("fund.currency: must be TRY or USD")
            elif "currency" in fund and fund["currency"] not in CURRENCIES:
                errors.append("fund.currency: must be TRY or USD")
            if "decision_model" in fund and fund["decision_model"] not in DECISION_MODELS:
                errors.append("fund.decision_model: must be one of %s" % ", ".join(DECISION_MODELS))

    port = data.get("portfolio")
    if port is not None:
        if not isinstance(port, list):
            errors.append("portfolio: must be a list")
        else:
            for i, h in enumerate(port):
                if not isinstance(h, dict):
                    errors.append("portfolio[%d]: must be an object" % i)
                    continue
                if "status" in h and h["status"] not in ("active", "exited"):
                    errors.append("portfolio[%d].status: must be active or exited" % i)
                if "customer_segments" in h and not _str_list(h["customer_segments"]):
                    errors.append("portfolio[%d].customer_segments: must be a list of text" % i)

    partners = data.get("partners")
    if partners is not None:
        if not isinstance(partners, list):
            errors.append("partners: must be a list")
        else:
            roles = []
            for i, p in enumerate(partners):
                if not isinstance(p, dict):
                    errors.append("partners[%d]: must be an object" % i)
                    continue
                roles.append(_norm_role(p.get("role")))
                if "stance" in p and p["stance"] not in STANCES:
                    errors.append("partners[%d].stance: must be one of %s" % (i, ", ".join(STANCES)))
                if "focus_areas" in p and not _str_list(p["focus_areas"]):
                    errors.append("partners[%d].focus_areas: must be a list of text" % i)
            if len(roles) != len(set(roles)):
                errors.append("partners: each role at most once")
    if errors:
        raise InputError("INVALID_INPUT", "input rejected, nothing computed", errors)


# --- portfolio conflicts ------------------------------------------------------------------------

def _k(v):
    return v.strip().lower() if isinstance(v, str) else ""


def portfolio_conflicts(startup, portfolio):
    """Deterministic overlap check against anonymous holdings. direct = same sector and segment
    (blocking); adjacent = same sector, other segment; customer_overlap = shared customer segment."""
    if not isinstance(startup, dict) or not isinstance(portfolio, list):
        return []
    s_sector, s_segment = _k(startup.get("sector")), _k(startup.get("segment"))
    s_customers = {_k(x) for x in startup.get("customer_segments") or [] if _k(x)}
    out = []
    for h in portfolio:
        if h.get("status", "active") != "active":
            continue
        sector, segment = _k(h.get("sector")), _k(h.get("segment"))
        shared = sorted(s_customers & {_k(x) for x in h.get("customer_segments") or [] if _k(x)})
        if s_sector and sector == s_sector and s_segment and segment == s_segment:
            out.append({"holding": h["id"], "type": "direct", "severity": "blocking",
                        "basis": "same sector and segment"})
        elif s_sector and sector == s_sector:
            out.append({"holding": h["id"], "type": "adjacent", "severity": "manageable",
                        "basis": "same sector, different segment"})
        elif shared:
            out.append({"holding": h["id"], "type": "customer_overlap", "severity": "manageable",
                        "basis": "shared customer segment: %s" % ", ".join(shared)})
    return out


# --- scoring ------------------------------------------------------------------------------------

def format_money(amount, currency):
    neg = amount < 0
    s = "{:,.2f}".format(abs(amount))
    if currency == "TRY":
        s = "₺" + s.replace(",", "\x00").replace(".", ",").replace("\x00", ".")
    else:
        s = "$" + s
    return ("-" + s) if neg else s


def _partners_summary(partners, fund, effective):
    raised = {r: [] for r in ROLES}
    for d in effective:
        role = _norm_role(d.get("raised_by"))
        if role and d["status"] in ("concern", "dealbreaker", "to_confirm"):
            raised[role].append(d["id"])
    stances = {}
    for p in partners or []:
        role = _norm_role(p.get("role"))
        if role and p.get("stance"):
            stances[role] = p["stance"]
    counts = {s: sum(1 for v in stances.values() if v == s) for s in STANCES}
    split = " / ".join("%d %s" % (counts[s], s) for s in STANCES if counts[s]) or None
    model = (fund or {}).get("decision_model")
    read = None
    if stances and model == "unanimous":
        read = "would proceed" if counts["invest"] == len(ROLES) else "held back by at least one partner"
    elif stances and model == "majority":
        read = "majority for invest" if counts["invest"] >= 2 else "no majority for invest"
    elif stances and model == "champion":
        read = "sponsor decides; the committee is a stress test"
    return {"stances": stances, "split": split, "decision_model": model, "committee_read": read,
            "raised": raised,
            "note": "Stances are descriptive. The verdict comes from the dimension score and caps."}


def evaluate(data):
    validate(data)
    stage = data["stage"]
    warnings, adjustments = [], []
    by_id = {d["id"]: d for d in data["dimensions"]}
    conflicts = portfolio_conflicts(data.get("startup"), data.get("portfolio"))
    has_direct = any(c["type"] == "direct" for c in conflicts)

    effective = []
    for meta in DIMENSIONS:
        src = by_id[meta["id"]]
        d = {"id": meta["id"], "category": meta["category"], "status": src["status"]}
        for f in ("evidence", "question", "raised_by"):
            if f in src:
                d[f] = src[f]
        if d["status"] == "to_confirm" and d["id"] in ABSENCE_IS_FINDING[stage]:
            adjustments.append({"id": d["id"], "from": "to_confirm", "to": "concern",
                                "reason": "at %s the missing data is itself the finding" % stage})
            warnings.append("ABSENCE_IS_FINDING:%s" % d["id"])
            d["status"] = "concern"
        if d["id"] == "fit_portfolio_conflict" and has_direct and d["status"] != "dealbreaker":
            adjustments.append({"id": d["id"], "from": d["status"], "to": "dealbreaker",
                                "reason": "direct overlap with an active holding"})
            warnings.append("CONFLICT_OVERRIDES_STATUS")
            d["status"] = "dealbreaker"
            d["evidence"] = "direct overlap with holding %s" % ", ".join(
                c["holding"] for c in conflicts if c["type"] == "direct")
        effective.append(d)

    counts = {s: sum(1 for d in effective if d["status"] == s) for s in STATUSES}
    applicable = len(DIMENSIONS) - counts["not_applicable"] - counts["to_confirm"]
    if applicable > 0:
        score = round((counts["strong_conviction"] + 0.5 * counts["moderate_conviction"]) / applicable * 100, 1)
    else:
        score = 0.0
        warnings.append("ZERO_APPLICABLE_DIMENSIONS")
    if 0 < applicable < MIN_APPLICABLE:
        warnings.append("LOW_CONVICTION_BASIS")

    dealbreakers = []
    for d in effective:
        if d["status"] == "dealbreaker":
            dealbreakers.append({"id": d["id"], "category": d["category"],
                                 "blocking": d["category"] != FUND_FIT,
                                 "evidence": d.get("evidence", ""),
                                 "rule": DEALBREAKER_RULES.get(d["id"], "")})
    blocking = any(x["blocking"] for x in dealbreakers)
    fund_fit_db = any(not x["blocking"] for x in dealbreakers)

    if blocking:
        verdict = "hard_pass"
    elif applicable == 0:
        verdict = "more_diligence"
    elif score >= INVEST_AT:
        verdict = "invest"
    elif score >= DILIGENCE_AT:
        verdict = "more_diligence"
    else:
        verdict = "pass"
    band = verdict

    if not blocking and fund_fit_db:
        warnings.append("FUND_FIT_DEALBREAKER_CAPPED")
        if verdict == "invest":
            verdict = "more_diligence"
    if not blocking and counts["to_confirm"] > MAX_TO_CONFIRM:
        if verdict == "invest":
            warnings.append("LOW_COVERAGE_CAP")
        elif verdict == "pass":
            warnings.append("LOW_COVERAGE_FLOOR")
        else:
            warnings.append("LOW_COVERAGE_HELD")
        verdict = "more_diligence"

    fund = data.get("fund") or {}
    fund_out = None
    if fund:
        fund_out = {"thesis_sectors": fund.get("thesis_sectors", []), "stages": fund.get("stages", []),
                    "decision_model": fund.get("decision_model"), "currency": fund.get("currency"),
                    "check_range": None, "illustrative": True}
        if _num(fund.get("check_min")) and _num(fund.get("check_max")):
            fund_out["check_range"] = "%s - %s" % (format_money(fund["check_min"], fund["currency"]),
                                                   format_money(fund["check_max"], fund["currency"]))
        if fund.get("stages") and stage not in fund["stages"]:
            warnings.append("STAGE_OUTSIDE_FUND_STAGES")

    ask = None
    st_up = data.get("startup") or {}
    if _num(st_up.get("ask_amount")):
        ask = format_money(st_up["ask_amount"], st_up["currency"])

    return {
        "schema": SCHEMA, "stage": stage, "label": LABEL,
        "conviction_score": score,
        "basis": {"applicable": applicable, "total": len(DIMENSIONS), "sufficient": applicable >= MIN_APPLICABLE},
        "counts": counts, "verdict_band": band, "verdict": verdict, "warnings": warnings,
        "adjustments": adjustments, "dealbreakers": dealbreakers,
        "to_confirm": [{"id": d["id"], "question": d.get("question", "")} for d in effective
                       if d["status"] == "to_confirm"],
        "concerns": [{"id": d["id"], "evidence": d.get("evidence", "")} for d in effective
                     if d["status"] == "concern"],
        "conflicts": conflicts, "fund": fund_out, "ask": ask,
        "partners": _partners_summary(data.get("partners"), fund, effective),
        "dimensions": effective,
    }


# --- output -------------------------------------------------------------------------------------

def render_md(r):
    lines = ["# Investment committee simulation", "", "> %s" % r["label"], "",
             "| Field | Value |", "|---|---|",
             "| Stage | %s |" % r["stage"],
             "| Verdict | **%s** (score band: %s) |" % (r["verdict"], r["verdict_band"]),
             "| Conviction | %.1f%% on %d of %d applicable dimensions%s |" % (
                 r["conviction_score"], r["basis"]["applicable"], r["basis"]["total"],
                 "" if r["basis"]["sufficient"] else ", thin basis"),
             "| To confirm | %d |" % r["counts"]["to_confirm"]]
    if r["ask"]:
        lines.append("| Ask | %s |" % r["ask"])
    if r["fund"] and r["fund"]["check_range"]:
        lines.append("| Illustrative check size | %s |" % r["fund"]["check_range"])
    if r["partners"]["split"]:
        lines.append("| Partner stances | %s |" % r["partners"]["split"])
    lines.append("")
    if r["warnings"]:
        lines += ["## Warnings", ""] + ["- %s" % w for w in r["warnings"]] + [""]
    if r["dealbreakers"]:
        lines += ["## Dealbreakers", "", "| Dimension | Blocking | Evidence | Rule |", "|---|---|---|---|"]
        lines += ["| %s | %s | %s | %s |" % (d["id"], "yes" if d["blocking"] else "no (illustrative fund)",
                                            d["evidence"], d["rule"]) for d in r["dealbreakers"]]
        lines.append("")
    if r["concerns"]:
        lines += ["## Concerns", ""] + ["- %s: %s" % (d["id"], d["evidence"]) for d in r["concerns"]] + [""]
    if r["to_confirm"]:
        lines += ["## To confirm with the founder", ""]
        lines += ["- %s: %s" % (d["id"], d["question"] or "data not disclosed") for d in r["to_confirm"]]
        lines.append("")
    if r["conflicts"]:
        lines += ["## Portfolio overlap", "", "| Holding | Type | Severity | Basis |", "|---|---|---|---|"]
        lines += ["| %s | %s | %s | %s |" % (c["holding"], c["type"], c["severity"], c["basis"])
                  for c in r["conflicts"]]
        lines.append("")
    if r["adjustments"]:
        lines += ["## Status adjustments by code", ""]
        lines += ["- %s: %s -> %s (%s)" % (a["id"], a["from"], a["to"], a["reason"]) for a in r["adjustments"]]
        lines.append("")
    lines.append("Simulated output. Confirm with real investor conversations before acting on it.")
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Score a simulated investment committee (28 dimensions) "
                                             "into a conviction score and a capped verdict.")
    ap.add_argument("--input", help="input JSON file (default: stdin)")
    ap.add_argument("--json", action="store_true", help="print the JSON result instead of markdown")
    ap.add_argument("--output", help="also write the JSON result to this file")
    args = ap.parse_args(argv)
    try:
        if args.input:
            with open(args.input, encoding="utf-8") as f:
                raw = f.read()
        else:
            raw = sys.stdin.read()
        data = json.loads(raw)
    except (OSError, UnicodeDecodeError) as e:
        print("Error: cannot read input: %s" % e.__class__.__name__, file=sys.stderr)
        return 2
    except json.JSONDecodeError as e:
        print("Error: input is not valid JSON (line %d, column %d)" % (e.lineno, e.colno), file=sys.stderr)
        return 2
    try:
        result = evaluate(data)
    except InputError as e:
        status = "rejected" if e.code == "NAMED_ENTITY" else "invalid"
        if args.json:
            print(json.dumps({"status": status, "code": e.code, "message": e.message, "where": e.where},
                             ensure_ascii=False, indent=2))
        print("Error: %s: %s (%s); nothing was written" % (e.code, e.message, "; ".join(e.where)),
              file=sys.stderr)
        return 2
    text = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(text + "\n")
    print(text if args.json else render_md(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
