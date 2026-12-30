#!/usr/bin/env python3
"""Records of processing activities: template, draft parse, validate, report.

Standard library only. One register format serves GDPR / UK GDPR Art. 30
(controller and processor records) and the KVKK personal data processing
inventory (envanter). Subcommands:

  template                      print an empty register skeleton
  parse    --input PATH         DRAFT from policies or contracts (.md .txt .json); keyword extraction only
  validate --ropa FILE [--regime gdpr|kvkk] [--strict] [--today YYYY-MM-DD]
  report   --ropa FILE [--output FILE.md]

Validation errors (exit 1): a required Art. 30 field missing, no lawful basis
per purpose, special-category data without an Art. 9 condition (KVKK Art. 6),
a transfer without a mechanism, no retention period, a high-risk activity
without a DPIA reference. Warnings: vague purposes, indefinite retention,
transfers without an impact assessment reference, records not reviewed for
12 months, missing DPO or representative details. --strict makes warnings errors.

Usage:
    python3 ropa.py template > ropa.json
    python3 ropa.py validate --ropa ropa.json --regime gdpr
    python3 ropa.py report --ropa ropa.json --output register.md
"""

import argparse
import datetime as dt
import json
import os
import re
import sys
from typing import Any, Dict, List, Tuple

LAWFUL_BASES = {"consent", "contract", "legal_obligation", "vital_interests", "public_task", "legitimate_interests",
                # KVKK Art. 5 conditions
                "explicit_consent", "expressly_provided_by_law", "physical_impossibility", "contract_performance",
                "legal_obligation_kvkk", "made_public_by_subject", "establish_exercise_protect_right", "legitimate_interest_kvkk"}
SPECIAL = {"health", "biometric", "genetic", "racial_or_ethnic_origin", "political_opinions", "religious_or_philosophical_beliefs",
           "trade_union_membership", "sex_life_or_sexual_orientation", "criminal_convictions", "appearance_and_dress",
           "association_or_foundation_membership"}
MECHANISMS = {"eea_or_adequacy", "adequacy_decision", "scc_2021", "bcr", "art49_derogation", "uk_idta", "uk_addendum",
              "uk_adequacy_regulations", "kvkk_adequacy", "kvkk_standard_contract", "kvkk_bcr", "kvkk_written_undertaking",
              "kvkk_incidental_derogation", "contract_only_non_gdpr"}
NEEDS_TIA = {"scc_2021", "bcr", "uk_idta", "uk_addendum", "kvkk_standard_contract", "kvkk_bcr", "kvkk_written_undertaking"}
VAGUE = re.compile(r"^(business (operations|purposes)|general|operations|various|marketing|improving (our )?services?|legitimate business)$", re.I)
INDEFINITE = re.compile(r"\b(indefinite(ly)?|forever|permanent(ly)?|unlimited|never)\b", re.I)

TEMPLATE = {
    "organization": {"name": "", "contact": "", "dpo": {"designated": False, "contact": ""},
                     "eu_representative": "", "kvkk": {"verbis_registered": None, "data_controller_representative": ""}},
    "activities": [{
        "id": "PA-001", "name": "", "role": "controller", "joint_controllers": [], "controllers_served": [],
        "purposes": [{"purpose": "", "lawful_basis": "", "lia_ref": ""}],
        "data_subjects": [], "data_categories": [], "special_categories": [], "special_category_condition": "",
        "source": "", "recipients": [], "transfers": [{"destination": "", "recipient": "", "mechanism": "", "tia_ref": ""}],
        "retention": "", "security_measures": [], "systems": [], "high_risk": False, "dpia_ref": "",
        "last_reviewed": "YYYY-MM-DD"}],
}

KEYWORDS = {
    "purposes": ["purpose", "we use", "in order to", "amacıyla", "amaç"],
    "recipients": ["share with", "disclose to", "processor", "third part", "aktar", "alıcı"],
    "retention": ["retain", "retention", "keep for", "delete after", "saklama", "imha"],
    "transfers": ["outside the", "international transfer", "third countr", "yurt dışı"],
    "security_measures": ["encrypt", "access control", "pseudonym", "şifrele", "erişim"],
}


def parse_draft(path: str) -> Dict[str, Any]:
    files = []
    if os.path.isdir(path):
        for root, _, names in os.walk(path):
            files += [os.path.join(root, n) for n in names if n.lower().endswith((".md", ".txt", ".json"))]
    else:
        files = [path]
    acts = []
    for i, fp in enumerate(sorted(files), 1):
        with open(fp, encoding="utf-8", errors="ignore") as f:
            text = f.read()
        found: Dict[str, List[str]] = {k: [] for k in KEYWORDS}
        for sent in re.split(r"(?<=[.!?])\s+|\n+", text):
            s = sent.strip()
            if not s or len(s) > 240:
                continue
            for field, kws in KEYWORDS.items():
                if any(k in s.lower() for k in kws) and len(found[field]) < 5:
                    found[field].append(s)
        acts.append({"id": f"DRAFT-{i:03d}", "name": os.path.basename(fp), "role": "controller",
                     "purposes": [{"purpose": s, "lawful_basis": "", "lia_ref": ""} for s in found["purposes"]],
                     "data_subjects": [], "data_categories": [], "special_categories": [], "recipients": found["recipients"],
                     "transfers": [{"destination": "", "recipient": s, "mechanism": "", "tia_ref": ""} for s in found["transfers"]],
                     "retention": " | ".join(found["retention"]), "security_measures": found["security_measures"],
                     "draft_source": fp})
    return {"draft": True, "note": "Keyword extraction only. Every field must be confirmed with the process owner before use.",
            "organization": TEMPLATE["organization"], "activities": acts}


def validate(ropa: Dict[str, Any], regime: str, today: dt.date) -> Tuple[List[str], List[str]]:
    errors: List[str] = []
    warns: List[str] = []
    org = ropa.get("organization", {})
    if not org.get("name") or not org.get("contact"):
        errors.append("organization: name and contact details required (Art. 30(1)(a) / 30(2)(a))")
    dpo = org.get("dpo", {})
    if dpo.get("designated") and not dpo.get("contact"):
        warns.append("organization: DPO designated but contact missing")
    if regime == "kvkk" and org.get("kvkk", {}).get("verbis_registered") is None:
        warns.append("organization: VERBIS registration status not recorded (KVKK Art. 16; check exemption criteria)")
    if ropa.get("draft"):
        warns.append("register is marked draft: confirm every field with the process owner")
    acts = ropa.get("activities", [])
    if not acts:
        errors.append("no processing activities")
    for a in acts:
        aid = a.get("id") or a.get("name") or "?"
        role = a.get("role", "controller")
        if role == "processor":
            if not a.get("controllers_served"):
                errors.append(f"{aid}: processor record needs the controllers it acts for (Art. 30(2)(a))")
            if not a.get("name"):
                errors.append(f"{aid}: categories of processing missing (Art. 30(2)(b))")
        else:
            purposes = a.get("purposes", [])
            if not purposes:
                errors.append(f"{aid}: purposes missing (Art. 30(1)(b))")
            for p in purposes:
                text = (p.get("purpose") or "").strip()
                if not text:
                    errors.append(f"{aid}: empty purpose")
                elif VAGUE.match(text):
                    warns.append(f"{aid}: purpose '{text}' too vague to be specific and explicit (Art. 5(1)(b))")
                basis = p.get("lawful_basis")
                if basis not in LAWFUL_BASES:
                    errors.append(f"{aid}: purpose '{text or '?'}' has no valid lawful basis (GDPR Art. 6 / KVKK Art. 5)")
                if basis in ("legitimate_interests", "legitimate_interest_kvkk") and not p.get("lia_ref"):
                    warns.append(f"{aid}: legitimate interests without a balancing test reference")
            for field, art in (("data_subjects", "30(1)(c)"), ("data_categories", "30(1)(c)"), ("recipients", "30(1)(d)")):
                if not a.get(field):
                    errors.append(f"{aid}: {field} missing (Art. {art})")
            special = [s for s in a.get("special_categories", []) if s]
            unknown = [s for s in special if s not in SPECIAL]
            if unknown:
                warns.append(f"{aid}: unrecognised special category labels {unknown}")
            if special and not a.get("special_category_condition"):
                errors.append(f"{aid}: special-category data without a condition (GDPR Art. 9(2) / KVKK Art. 6)")
            retention = (a.get("retention") or "").strip()
            if not retention:
                errors.append(f"{aid}: retention period or criteria missing (Art. 30(1)(f); KVKK inventory)")
            elif INDEFINITE.search(retention):
                warns.append(f"{aid}: retention '{retention}' is indefinite (storage limitation, Art. 5(1)(e))")
        for t in a.get("transfers", []) or []:
            if not any(t.get(k) for k in ("destination", "recipient", "mechanism")):
                continue
            mech = t.get("mechanism")
            if mech not in MECHANISMS:
                errors.append(f"{aid}: transfer to {t.get('destination') or '?'} without a recognised mechanism (GDPR Chapter V / KVKK Art. 9)")
            elif mech in NEEDS_TIA and not t.get("tia_ref"):
                warns.append(f"{aid}: transfer to {t.get('destination') or '?'} on {mech} without a transfer impact assessment reference")
            if mech == "art49_derogation":
                warns.append(f"{aid}: Art. 49 derogation must be occasional and documented (Art. 30(1)(e), 49(6))")
        if not a.get("security_measures"):
            warns.append(f"{aid}: no description of technical and organisational measures (Art. 30(1)(g))")
        if a.get("high_risk") and not a.get("dpia_ref"):
            errors.append(f"{aid}: marked high risk but no DPIA reference (Art. 35)")
        lr = a.get("last_reviewed")
        try:
            if not lr or (today - dt.date.fromisoformat(lr)).days > 365:
                warns.append(f"{aid}: not reviewed in the last 12 months")
        except ValueError:
            warns.append(f"{aid}: last_reviewed '{lr}' not YYYY-MM-DD")
    return errors, warns


def to_markdown(ropa: Dict[str, Any]) -> str:
    org = ropa.get("organization", {})
    out = ["# Record of processing activities", "", f"Controller or processor: {org.get('name', '')}  ", f"Contact: {org.get('contact', '')}  "]
    if org.get("dpo", {}).get("designated"):
        out.append(f"DPO: {org['dpo'].get('contact', '')}  ")
    if org.get("eu_representative"):
        out.append(f"EU representative: {org['eu_representative']}  ")
    out.append("")
    for a in ropa.get("activities", []):
        out += [f"## {a.get('id', '')} {a.get('name', '')}", "", f"Role: {a.get('role', 'controller')}", "",
                "| Field | Value |", "|---|---|"]
        purposes = "; ".join(f"{p.get('purpose', '')} [{p.get('lawful_basis', '')}]" for p in a.get("purposes", []))
        transfers = "; ".join(f"{t.get('destination', '')} via {t.get('mechanism', '')}" for t in a.get("transfers", []) if t.get("destination"))
        rows = [("Purposes and lawful basis", purposes), ("Data subjects", ", ".join(a.get("data_subjects", []))),
                ("Data categories", ", ".join(a.get("data_categories", []))),
                ("Special categories and condition", f"{', '.join(a.get('special_categories', []))} {a.get('special_category_condition', '')}".strip()),
                ("Recipients", ", ".join(a.get("recipients", []))), ("Transfers", transfers or "none"),
                ("Retention", a.get("retention", "")), ("Security measures", ", ".join(a.get("security_measures", []))),
                ("DPIA", a.get("dpia_ref", "") or "n/a"), ("Last reviewed", a.get("last_reviewed", ""))]
        out += [f"| {k} | {str(v).replace('|', '/')} |" for k, v in rows]
        out.append("")
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser(description="Records of processing: template, draft parse, validate, report.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("template")
    p = sub.add_parser("parse")
    p.add_argument("--input", required=True)
    p = sub.add_parser("validate")
    p.add_argument("--ropa", required=True)
    p.add_argument("--regime", choices=["gdpr", "uk_gdpr", "kvkk"], default="gdpr")
    p.add_argument("--strict", action="store_true")
    p.add_argument("--today")
    p = sub.add_parser("report")
    p.add_argument("--ropa", required=True)
    p.add_argument("--output")
    a = ap.parse_args()
    try:
        if a.cmd == "template":
            print(json.dumps(TEMPLATE, indent=2, ensure_ascii=False))
            return 0
        if a.cmd == "parse":
            print(json.dumps(parse_draft(a.input), indent=2, ensure_ascii=False))
            return 0
        with open(a.ropa, encoding="utf-8") as f:
            ropa = json.load(f)
        if a.cmd == "report":
            md = to_markdown(ropa)
            if a.output:
                with open(a.output, "w", encoding="utf-8") as f:
                    f.write(md)
            else:
                print(md)
            return 0
        today = dt.date.fromisoformat(a.today) if a.today else dt.date.today()
        errors, warns = validate(ropa, a.regime, today)
        if a.strict:
            errors, warns = errors + warns, []
        for e in errors:
            print(f"ERROR   {e}")
        for w in warns:
            print(f"WARNING {w}")
        print(f"{len(errors)} error(s), {len(warns)} warning(s)")
        return 1 if errors else 0
    except (OSError, ValueError, json.JSONDecodeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
