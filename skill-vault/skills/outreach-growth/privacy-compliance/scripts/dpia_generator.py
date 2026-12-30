#!/usr/bin/env python3
"""DPIA screening, privacy risk matrix and report draft (GDPR Art. 35 and other regimes).

Standard library only.
Screening:
  - Art. 35(3)(a) systematic and extensive evaluation incl. profiling with legal or similar effects
  - Art. 35(3)(b) large-scale special-category or criminal-offence data
  - Art. 35(3)(c) systematic large-scale monitoring of publicly accessible areas
  - the supervisory authority's published list (Art. 35(4)), entered by hand
  - the nine EDPB-endorsed criteria (WP248 rev.01): two or more -> DPIA required in most cases
Risk matrix: ten privacy risk categories, likelihood x impact 1-5 (score 1-25),
raised by the facts in the input; add your own risks in "additional_risks".
Residual high risk after measures -> prior consultation (Art. 36).
The regimes listed in "regimes" get their own assessment notes.

Usage:
    python3 dpia_generator.py --template > dpia-input.json
    python3 dpia_generator.py --input dpia-input.json [--output dpia.md] [--json]
Exit code: 0 always for report generation; screening result is in the output.
"""

import argparse
import json
import sys
from typing import Any, Dict, List

WP248 = {
    "evaluation_or_scoring": "Evaluation or scoring, incl. profiling and predicting",
    "automated_decision_legal_effect": "Automated decision-making with legal or similarly significant effect",
    "systematic_monitoring": "Systematic monitoring",
    "sensitive_or_highly_personal_data": "Sensitive or highly personal data",
    "large_scale": "Data processed on a large scale",
    "matching_or_combining": "Matching or combining datasets",
    "vulnerable_subjects": "Data concerning vulnerable data subjects (children, employees, patients, ...)",
    "innovative_technology": "Innovative use or new technological or organisational solutions",
    "prevents_rights_or_service": "Processing that prevents exercising a right or using a service or contract",
}
ART_35_3 = {
    "art35_3_a": "Art. 35(3)(a): systematic and extensive evaluation based on automated processing incl. profiling, with legal or similarly significant effects",
    "art35_3_b": "Art. 35(3)(b): large-scale processing of special categories (Art. 9) or criminal convictions and offences (Art. 10)",
    "art35_3_c": "Art. 35(3)(c): systematic monitoring of a publicly accessible area on a large scale",
}
# id, category, trigger (facts key or callable), base likelihood, base impact, measure
RISKS = [
    ("PR-01", "Data minimisation", lambda f: f.get("data_categories_count", 0) > 5 and not f.get("minimisation_justified"), 4, 3,
     "Justify each data element against the purpose; drop the rest; document the review."),
    ("PR-02", "Purpose limitation", lambda f: bool(f.get("secondary_purposes")), 3, 4,
     "Compatibility test (Art. 6(4)) or a separate lawful basis for each secondary purpose; technical purpose tags."),
    ("PR-03", "International transfer", lambda f: bool(f.get("third_country_transfers")) and not f.get("transfer_mechanisms_documented"), 3, 5,
     "Mechanism per destination (adequacy, SCCs, BCRs; KVKK Art. 9 route) plus a transfer impact assessment and supplementary measures."),
    ("PR-04", "Automated decisions", lambda f: f.get("automated_decisions") and not f.get("human_review"), 4, 5,
     "Meaningful human review, explanation of the logic, contest route (Art. 22(3)); bias testing."),
    ("PR-05", "Data subject rights", lambda f: not f.get("dsr_process"), 3, 4,
     "Tested request workflow covering access, erasure, portability and objection across all systems and processors."),
    ("PR-06", "Processors and sub-processors", lambda f: bool(f.get("processors")) and not f.get("dpa_signed"), 3, 4,
     "Art. 28(3) agreement with every processor; sub-processor approval and flow-down; audit rights."),
    ("PR-07", "Security", lambda f: not (f.get("encryption_at_rest") and f.get("encryption_in_transit") and f.get("access_control")), 4, 5,
     "Encryption at rest and in transit, least-privilege access, logging and breach detection (Art. 32)."),
    ("PR-08", "Retention", lambda f: not f.get("retention_defined"), 3, 3,
     "Retention schedule per category with automated deletion or anonymisation and a deletion log."),
    ("PR-09", "Consent and transparency", lambda f: (f.get("lawful_basis") == "consent" and not f.get("consent_records")) or not f.get("privacy_notice"), 4, 4,
     "Granular, logged, withdrawable consent; layered notice at collection with all Art. 13/14 items."),
    ("PR-10", "Special categories and vulnerable people", lambda f: bool(f.get("special_categories")) or f.get("vulnerable_subjects"), 3, 5,
     "Art. 9(2) condition (KVKK Art. 6 and Board measures), extra access restriction and logging, age or guardian checks."),
]
REGIME_NOTES = {
    "gdpr": "GDPR: Art. 35 DPIA before processing; DPO advice (Art. 35(2)); prior consultation if residual risk stays high (Art. 36).",
    "uk_gdpr": "UK GDPR: Art. 35 DPIA; check the regulator's list of high-risk processing; prior consultation under Art. 36.",
    "kvkk": "KVKK: no statutory DPIA; record the risk analysis as part of the Art. 12 technical and administrative measures and the Board's personal data security guide; special categories need the Board's adequate-measures decision applied.",
    "ccpa": "CCPA/CPRA: check whether the processing needs a risk assessment or cybersecurity audit under the current CPPA regulations; quote the applicability tests and dates from the regulation text.",
    "nist_privacy_framework": "Voluntary privacy framework: map the activity to Identify-P, Govern-P, Control-P, Communicate-P, Protect-P outcomes for a programme view.",
    "ai_act": "AI system involved: run ai-governance; a deployer FRIA (AI Act Art. 27) complements this DPIA where it applies.",
}

TEMPLATE = {
    "project": "", "controller": "", "dpo_contact": "", "version": "1.0", "date": "YYYY-MM-DD",
    "regimes": ["gdpr"],
    "description": {"nature": "", "scope": "", "context": "", "purposes": [], "data_flow_summary": ""},
    "screening": {"art35_3_a": False, "art35_3_b": False, "art35_3_c": False, "on_authority_list": False,
                  **{k: False for k in WP248}},
    "facts": {"lawful_basis": "", "data_categories_count": 0, "minimisation_justified": False, "secondary_purposes": [],
              "third_country_transfers": [], "transfer_mechanisms_documented": False, "automated_decisions": False,
              "human_review": False, "dsr_process": False, "processors": [], "dpa_signed": False,
              "encryption_at_rest": False, "encryption_in_transit": False, "access_control": False,
              "retention_defined": False, "consent_records": False, "privacy_notice": False,
              "special_categories": [], "vulnerable_subjects": False},
    "measures": [{"risk_id": "PR-07", "measure": "", "owner": "", "due": "", "residual_likelihood": None, "residual_impact": None}],
    "additional_risks": [{"id": "PR-X1", "category": "", "description": "", "likelihood": 1, "impact": 1}],
    "necessity_and_proportionality": {"less_intrusive_alternatives": "", "data_minimisation": "", "retention_justification": ""},
}


def band(score: int) -> str:
    return "critical" if score >= 20 else "high" if score >= 15 else "medium" if score >= 10 else "low" if score >= 5 else "minimal"


def screen(s: Dict[str, Any]) -> Dict[str, Any]:
    mandatory = [ART_35_3[k] for k in ART_35_3 if s.get(k)]
    criteria = [WP248[k] for k in WP248 if s.get(k)]
    if mandatory or s.get("on_authority_list"):
        decision = "required"
    elif len(criteria) >= 2:
        decision = "required"
    elif len(criteria) == 1:
        decision = "consider: one criterion met; document the reasoning either way"
    else:
        decision = "not required on these facts: document the screening and re-screen on change"
    return {"decision": decision, "art35_3": mandatory, "authority_list": bool(s.get("on_authority_list")),
            "wp248_criteria": criteria, "wp248_count": len(criteria)}


def assess(doc: Dict[str, Any]) -> List[Dict[str, Any]]:
    f = doc.get("facts", {})
    measures = {m.get("risk_id"): m for m in doc.get("measures", []) if m.get("risk_id")}
    sens = 1 if (f.get("special_categories") or f.get("vulnerable_subjects")) else 0
    out = []
    for rid, cat, trig, li, im, measure in RISKS:
        try:
            hit = bool(trig(f))
        except Exception:
            hit = False
        if not hit:
            continue
        li2, im2 = li, min(5, im + sens)
        m = measures.get(rid, {})
        rl, ri = m.get("residual_likelihood"), m.get("residual_impact")
        residual = rl * ri if isinstance(rl, int) and isinstance(ri, int) else None
        out.append({"id": rid, "category": cat, "likelihood": li2, "impact": im2, "score": li2 * im2, "band": band(li2 * im2),
                    "suggested_measure": measure, "planned_measure": m.get("measure", ""), "owner": m.get("owner", ""),
                    "residual_score": residual, "residual_band": band(residual) if residual else "not assessed"})
    for r in doc.get("additional_risks", []):
        if not r.get("category"):
            continue
        li, im = int(r.get("likelihood", 1)), int(r.get("impact", 1))
        out.append({"id": r.get("id"), "category": r["category"], "description": r.get("description", ""),
                    "likelihood": li, "impact": im, "score": li * im, "band": band(li * im), "suggested_measure": "",
                    "planned_measure": "", "owner": "", "residual_score": None, "residual_band": "not assessed"})
    return sorted(out, key=lambda x: -x["score"])


def build(doc: Dict[str, Any]) -> Dict[str, Any]:
    risks = assess(doc)
    high_residual = [r["id"] for r in risks if r["residual_band"] in ("high", "critical")]
    unassessed_high = [r["id"] for r in risks if r["band"] in ("high", "critical") and r["residual_score"] is None]
    return {"project": doc.get("project"), "screening": screen(doc.get("screening", {})), "risks": risks,
            "prior_consultation_needed": bool(high_residual), "high_residual": high_residual,
            "high_without_residual_assessment": unassessed_high,
            "regime_notes": [REGIME_NOTES[r] for r in doc.get("regimes", []) if r in REGIME_NOTES]}


def markdown(doc: Dict[str, Any], r: Dict[str, Any]) -> str:
    d = doc.get("description", {})
    s = r["screening"]
    lines = [f"# Data protection impact assessment: {doc.get('project', '')}", "",
             f"Controller: {doc.get('controller', '')} | DPO: {doc.get('dpo_contact', '')} | Version {doc.get('version', '')} | {doc.get('date', '')}", "",
             "## 1. Screening", f"Decision: **{s['decision']}**", ""]
    lines += [f"- {x}" for x in s["art35_3"]]
    if s["authority_list"]:
        lines.append("- On the supervisory authority's Art. 35(4) list")
    lines += [f"- WP248: {x}" for x in s["wp248_criteria"]] or ["- No criteria met"]
    lines += ["", "## 2. Systematic description (Art. 35(7)(a))",
              f"Nature: {d.get('nature', '')}", f"Scope: {d.get('scope', '')}", f"Context: {d.get('context', '')}",
              "Purposes: " + "; ".join(d.get("purposes", [])), f"Data flows: {d.get('data_flow_summary', '')}", "",
              "## 3. Necessity and proportionality (Art. 35(7)(b))"]
    for k, v in doc.get("necessity_and_proportionality", {}).items():
        lines.append(f"- {k.replace('_', ' ')}: {v or 'TO COMPLETE'}")
    lines += ["", "## 4. Risks to rights and freedoms (Art. 35(7)(c))", "",
              "| ID | Category | L | I | Score | Band | Residual |", "|---|---|---|---|---|---|---|"]
    lines += [f"| {x['id']} | {x['category']} | {x['likelihood']} | {x['impact']} | {x['score']} | {x['band']} | {x['residual_band']} |" for x in r["risks"]]
    lines += ["", "## 5. Measures (Art. 35(7)(d))", ""]
    for x in r["risks"]:
        lines.append(f"- {x['id']} {x['category']}: planned '{x['planned_measure'] or 'NONE'}' (owner {x['owner'] or '?'}); suggested: {x['suggested_measure']}")
    lines += ["", "## 6. Residual risk and consultation",
              f"Prior consultation with the supervisory authority (Art. 36): {'REQUIRED for ' + ', '.join(r['high_residual']) if r['prior_consultation_needed'] else 'not indicated'}"]
    if r["high_without_residual_assessment"]:
        lines.append(f"High risks without a residual assessment: {', '.join(r['high_without_residual_assessment'])}")
    lines += ["DPO advice (Art. 35(2)): TO RECORD", "Views of data subjects or representatives (Art. 35(9)): TO RECORD or reason for not seeking them", "",
              "## 7. Regime notes"] + [f"- {n}" for n in r["regime_notes"]]
    lines += ["", "## 8. Sign-off and review", "| Role | Name | Date |", "|---|---|---|", "| Project owner | | |", "| DPO | | |", "| Controller | | |", "",
              "Review on: change of purpose, new data categories, new processor or transfer, incident, complaint, legal change; at least yearly."]
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description="DPIA screening, risk matrix and report draft.")
    ap.add_argument("--template", action="store_true")
    ap.add_argument("--input")
    ap.add_argument("--output")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if a.template:
        print(json.dumps(TEMPLATE, indent=2))
        return 0
    if not a.input:
        ap.error("--input required (use --template first)")
    try:
        with open(a.input, encoding="utf-8") as f:
            doc = json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    r = build(doc)
    text = json.dumps(r, indent=2) if a.json else markdown(doc, r)
    if a.output:
        with open(a.output, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"written: {a.output}; screening: {r['screening']['decision']}")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
