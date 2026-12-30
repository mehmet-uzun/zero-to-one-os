#!/usr/bin/env python3
"""EU AI Act per-role obligation matrix driven by a dated source ledger.

Standard library only. Application dates are NOT hard-coded: every obligation
points to an entry id in the ledger (default: ../references/ai-act-ledger.json),
which records the date, the legal basis, the official source and when a person
last verified it. The tool warns when an entry used by the matrix is unverified
or older than the ledger's max_age_days; --strict turns that into exit code 2.

Input JSON:
{
  "organization": "Acme",
  "establishment": "non_eu",                       # eu | non_eu
  "roles": [
    {"role": "provider", "tier": "high_risk", "annex_i": false},
    {"role": "deployer", "tier": "high_risk", "public_body_or_public_service": false,
     "annex_iii_point": "5b", "employer_workplace_use": true},
    {"role": "provider", "tier": "limited_risk", "transparency": ["50(1)", "50(2)"]},
    {"role": "deployer", "tier": "limited_risk", "transparency": ["50(4)"]},
    {"role": "importer"}, {"role": "distributor"}
  ],
  "gpai": {"provider": true, "systemic_risk": false, "placed_before_2025_08_02": false,
           "open_source_exemption_claimed": false}
}

Usage:
    python3 ai_act_obligation_tracker.py                      # embedded sample
    python3 ai_act_obligation_tracker.py roles.json --as-of 2026-10-01 --output json
    python3 ai_act_obligation_tracker.py roles.json --ledger my-ledger.json --strict
"""

import argparse
import datetime as dt
import json
import os
import sys
from typing import Any, Dict, List, Optional, Tuple

DEFAULT_LEDGER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "references", "ai-act-ledger.json")

UNIVERSAL = [
    ("Art. 4: ensure a sufficient level of AI literacy of staff dealing with AI systems", "chapters_i_ii"),
    ("Art. 5: no prohibited AI practice", "chapters_i_ii"),
]
PROVIDER_HIGH_RISK = [
    "Art. 9: risk management system across the lifecycle",
    "Art. 10: data and data governance (training, validation, testing data; bias examination)",
    "Art. 11 + Annex IV: technical documentation before placing on the market",
    "Art. 12: automatic recording of events (logging capability)",
    "Art. 13: transparency and instructions for use for deployers",
    "Art. 14: design for effective human oversight",
    "Art. 15: accuracy, robustness and cybersecurity",
    "Art. 16: provider obligations (name and contact on the system, compliance with Section 2)",
    "Art. 17: quality management system",
    "Art. 18-19: keep documentation and the automatically generated logs under provider control (retention periods in the articles)",
    "Art. 20-21: corrective actions, duty of information, cooperation with authorities",
    "Art. 43: conformity assessment before placing on the market",
    "Art. 47-48: EU declaration of conformity and CE marking",
    "Art. 49: registration where required",
    "Art. 72: post-market monitoring system and plan",
    "Art. 73: report serious incidents within the Art. 73 time limits (quote them from the official text; the incident-reporting-obligations method runs the clock)",
]
DEPLOYER_HIGH_RISK = [
    "Art. 26(1): technical and organisational measures to use the system per the instructions for use",
    "Art. 26(2): assign human oversight to competent, trained persons with authority and support",
    "Art. 26(4): input data relevant and sufficiently representative, where the deployer controls it",
    "Art. 26(5): monitor operation; inform the provider; suspend use on an Art. 79(1) risk; report serious incidents",
    "Art. 26(6): keep the logs under deployer control for the period in the article",
    "Art. 26(9): use the Art. 13 information for the GDPR Art. 35 DPIA where applicable",
    "Art. 26(11): inform natural persons subject to Annex III decisions",
    "Art. 26(12): cooperate with competent authorities",
    "Art. 86: give an explanation on request for decisions based on Annex III output with legal or similarly significant effects",
]
DEPLOYER_WORKPLACE = ["Art. 26(7): employers inform workers' representatives and affected workers before workplace use"]
DEPLOYER_PUBLIC_REGISTRATION = ["Art. 26(8) + Art. 49: public-authority deployers register the use"]
DEPLOYER_FRIA = ["Art. 27: fundamental rights impact assessment before first use; notify the market surveillance authority of the results"]
TRANSPARENCY = {
    "50(1)": "Art. 50(1) provider: people are informed they interact with an AI system",
    "50(2)": "Art. 50(2) provider: machine-readable marking of synthetic output",
    "50(3)": "Art. 50(3) deployer: inform persons exposed to emotion recognition or biometric categorisation",
    "50(4)": "Art. 50(4) deployer: disclose deep fakes and AI-generated public-interest text",
}
IMPORTER = ["Art. 23: verify conformity assessment, technical documentation, CE marking and authorised representative before placing on the market; indicate own name and contact"]
DISTRIBUTOR = ["Art. 24: verify CE marking, declaration of conformity and instructions before making available"]
AUTH_REP = ["Art. 22: non-EU provider of a high-risk system appoints an authorised representative in the Union by written mandate"]
VALUE_CHAIN = ["Art. 25(1): rebranding, substantial modification or changing the intended purpose to high-risk makes this operator a provider (legal review)"]
GPAI_ALL = [
    "Art. 53(1)(a): technical documentation of the model (Annex XI)",
    "Art. 53(1)(b): information and documentation for downstream providers (Annex XII)",
    "Art. 53(1)(c): policy to comply with Union copyright law incl. reservations of rights",
    "Art. 53(1)(d): publish a sufficiently detailed summary of training content (AI Office template)",
]
GPAI_NON_EU = ["Art. 54: non-EU GPAI provider appoints an authorised representative"]
GPAI_SYSTEMIC = [
    "Art. 52(1): notify the Commission when the Art. 51 threshold is met or known to be met (time limit in the article)",
    "Art. 55(1)(a): model evaluation incl. adversarial testing",
    "Art. 55(1)(b): assess and mitigate possible systemic risks at Union level",
    "Art. 55(1)(c): track, document and report serious incidents to the AI Office without undue delay",
    "Art. 55(1)(d): adequate cybersecurity protection for the model and its physical infrastructure",
]


def load_ledger(path: str) -> Dict[str, Any]:
    with open(path, encoding="utf-8") as f:
        ledger = json.load(f)
    ids = [e["id"] for e in ledger.get("entries", [])]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate ids in ledger")
    return ledger


def entry_status(entry: Dict[str, Any], as_of: dt.date, max_age: int) -> Tuple[str, Optional[str]]:
    lv = entry.get("last_verified")
    if not lv:
        return "unverified", f"{entry['id']}: never verified against {entry.get('basis')}"
    try:
        d = dt.date.fromisoformat(lv)
    except ValueError:
        return "unverified", f"{entry['id']}: last_verified '{lv}' is not YYYY-MM-DD"
    age = (as_of - d).days
    if age > max_age:
        return "stale", f"{entry['id']}: last verified {lv}, {age} days ago (limit {max_age})"
    return "verified", None


def gather(payload: Dict[str, Any]) -> List[Tuple[str, str, str]]:
    """Return (role_label, obligation, ledger_entry_id)."""
    obs: List[Tuple[str, str, str]] = [("any operator", o, e) for o, e in UNIVERSAL]
    roles = payload.get("roles", [])
    for r in roles:
        role, tier = r.get("role"), r.get("tier")
        hr_entry = "article_6_1" if r.get("annex_i") else "general_application"
        if role == "provider" and tier == "high_risk":
            obs += [("provider/high-risk", o, hr_entry) for o in PROVIDER_HIGH_RISK]
        elif role == "deployer" and tier == "high_risk":
            obs += [("deployer/high-risk", o, hr_entry) for o in DEPLOYER_HIGH_RISK]
            if r.get("employer_workplace_use"):
                obs += [("deployer/high-risk", o, hr_entry) for o in DEPLOYER_WORKPLACE]
            if r.get("public_body_or_public_service"):
                obs += [("deployer/public", o, hr_entry) for o in DEPLOYER_PUBLIC_REGISTRATION + DEPLOYER_FRIA]
            elif str(r.get("annex_iii_point", "")).lower() in ("5b", "5c"):
                obs += [("deployer/credit-or-insurance", o, hr_entry) for o in DEPLOYER_FRIA]
        elif role == "importer":
            obs += [("importer", o, "general_application") for o in IMPORTER]
        elif role == "distributor":
            obs += [("distributor", o, "general_application") for o in DISTRIBUTOR]
        if role in ("deployer", "importer", "distributor"):
            obs += [(role, o, "general_application") for o in VALUE_CHAIN]
        for key in r.get("transparency", []) or []:
            if key in TRANSPARENCY:
                obs.append((f"{role}/transparency", TRANSPARENCY[key], "general_application"))
    if payload.get("establishment") == "non_eu" and any(
            r.get("role") == "provider" and r.get("tier") == "high_risk" for r in roles):
        obs += [("non-EU provider", o, "general_application") for o in AUTH_REP]
    g = payload.get("gpai") or {}
    if g.get("provider"):
        entry = "gpai_legacy_models" if g.get("placed_before_2025_08_02") else "gpai_governance_penalties"
        items = list(GPAI_ALL)
        if g.get("open_source_exemption_claimed") and not g.get("systemic_risk"):
            items = [i for i in items if not i.startswith(("Art. 53(1)(a)", "Art. 53(1)(b)"))]
            items.append("Art. 53(2): open-source exemption claimed for 53(1)(a)-(b); confirm licence and access conditions (legal review)")
        obs += [("GPAI provider", o, entry) for o in items]
        if payload.get("establishment") == "non_eu":
            obs += [("GPAI provider", o, entry) for o in GPAI_NON_EU]
        if g.get("systemic_risk"):
            obs += [("GPAI systemic risk", o, entry) for o in GPAI_SYSTEMIC]
    return obs


def analyze(payload: Dict[str, Any], ledger: Dict[str, Any], as_of: dt.date) -> Dict[str, Any]:
    entries = {e["id"]: e for e in ledger.get("entries", [])}
    max_age = int(ledger.get("max_age_days", 90))
    rows, warnings, used, seen = [], [], set(), set()
    for role, ob, eid in gather(payload):
        if (role, ob) in seen:
            continue
        seen.add((role, ob))
        e = entries.get(eid)
        if not e:
            warnings.append(f"ledger has no entry '{eid}' for: {ob}")
            rows.append({"role": role, "obligation": ob, "ledger_entry": eid, "applies_from": None,
                         "basis": None, "verification": "missing", "in_effect_on_as_of": None})
            continue
        status, warn = entry_status(e, as_of, max_age)
        if warn and eid not in used:
            warnings.append(warn)
        used.add(eid)
        applies = e.get("applies_from")
        in_effect = None
        if applies:
            in_effect = dt.date.fromisoformat(applies) <= as_of
        rows.append({"role": role, "obligation": ob, "ledger_entry": eid, "applies_from": applies,
                     "basis": e.get("basis"), "verification": status, "in_effect_on_as_of": in_effect})
    rows.sort(key=lambda x: (x["applies_from"] or "9999", x["role"]))
    watch = [w for w in ledger.get("amendment_watch", []) if w.get("status") != "resolved"]
    return {"organization": payload.get("organization"), "as_of": as_of.isoformat(),
            "ledger_instrument": ledger.get("instrument"), "official_source": ledger.get("official_source"),
            "total_obligations": len(rows), "warnings": warnings, "amendment_watch": watch, "obligations": rows}


SAMPLE = {
    "organization": "Acme", "establishment": "non_eu",
    "roles": [{"role": "provider", "tier": "high_risk"},
              {"role": "deployer", "tier": "high_risk", "employer_workplace_use": True},
              {"role": "provider", "tier": "limited_risk", "transparency": ["50(1)"]}],
    "gpai": {"provider": False},
}


def render_text(r: Dict[str, Any]) -> str:
    out = ["EU AI ACT OBLIGATION MATRIX", f"Organization: {r['organization']}  as of: {r['as_of']}",
           f"Ledger: {r['ledger_instrument']}  source: {r['official_source']}", ""]
    if r["warnings"] or r["amendment_watch"]:
        out.append("VERIFY BEFORE CITING ANY DATE:")
        out += [f"  ! {w}" for w in r["warnings"]]
        out += [f"  ! amendment watch: {w['subject']} ({w['status']})" for w in r["amendment_watch"]]
        out.append("")
    current = object()
    for o in r["obligations"]:
        if o["applies_from"] != current:
            current = o["applies_from"]
            out.append(f">> applies from {current} ({o['basis']}) [{o['verification']}]")
        flag = "in effect" if o["in_effect_on_as_of"] else "upcoming"
        out.append(f"   [{o['role']}] {o['obligation']} ({flag})")
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser(description="EU AI Act obligation matrix from a dated source ledger.")
    ap.add_argument("path", nargs="?")
    ap.add_argument("--ledger", default=DEFAULT_LEDGER)
    ap.add_argument("--as-of", help="YYYY-MM-DD (default: today)")
    ap.add_argument("--strict", action="store_true", help="exit 2 if any used ledger entry is unverified or stale")
    ap.add_argument("--output", choices=("text", "json"), default="text")
    a = ap.parse_args()
    try:
        ledger = load_ledger(a.ledger)
        payload = SAMPLE
        if a.path:
            with open(a.path, encoding="utf-8") as f:
                payload = json.load(f)
        as_of = dt.date.fromisoformat(a.as_of) if a.as_of else dt.date.today()
    except (OSError, ValueError, json.JSONDecodeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    r = analyze(payload, ledger, as_of)
    print(json.dumps(r, indent=2) if a.output == "json" else render_text(r))
    if a.strict and (r["warnings"] or r["amendment_watch"]):
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
