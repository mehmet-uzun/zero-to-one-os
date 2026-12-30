#!/usr/bin/env python3
"""EU AI Act Article 43 conformity route and Annex IV technical documentation checklist.

Standard library only. Route rules (text as adopted, verify before use):
  - Annex I product (Art. 6(1))            -> sectoral procedure (Art. 43(3))
  - Annex III point 1 (biometrics):
      harmonised standards or common specifications applied in full
                                           -> provider may choose Annex VI or Annex VII
      not applied, applied in part, none exist
                                           -> Annex VII (notified body) (Art. 43(1))
  - Annex III points 2-8                   -> Annex VI internal control, no notified body (Art. 43(2))
  - not high-risk                          -> no conformity assessment under Art. 43
A substantial modification triggers a new assessment (Art. 43(4)).

Input JSON:
{
  "system_name": "CV screening assistant",
  "annex_iii_category": "employment",
  "annex_i_product": false,
  "annex_i_sectoral_law": null,
  "harmonised_standards_applied": "full",      # "full" | "partial" | "none"
  "common_specifications_applied": false,
  "existing_iso_42001": false,
  "existing_iso_27001": true
}

Usage:
    python3 conformity_assessment_planner.py               # embedded sample
    python3 conformity_assessment_planner.py system.json --output json
"""

import argparse
import json
import sys
from typing import Any, Dict, List

ANNEX_IV = [
    ("IV.1", "General description: intended purpose, provider, version; interaction with hardware/software and other AI systems; software/firmware versions; forms of placing on the market; hardware; product photos where a component; deployer user interface; instructions for use"),
    ("IV.2", "Development elements and process: methods and steps incl. pre-trained or third-party tools; design specifications, logic, key choices and assumptions, optimisation goals, trade-offs; architecture and compute; datasheets for training data (provenance, scope, collection, labelling, cleaning); Art. 14 oversight assessment; pre-determined changes; validation and testing procedures, metrics incl. discriminatory impact, dated and signed test logs; cybersecurity measures"),
    ("IV.3", "Monitoring, functioning and control: capabilities and limitations, accuracy for specific persons or groups and overall; foreseeable unintended outcomes and risk sources; human oversight measures incl. aids to interpret outputs; input data specifications"),
    ("IV.4", "Appropriateness of the performance metrics for this system"),
    ("IV.5", "Risk management system per Art. 9"),
    ("IV.6", "Relevant changes made by the provider through the lifecycle"),
    ("IV.7", "Harmonised standards applied in full or in part; otherwise the solutions adopted to meet Chapter III Section 2 and other standards or specifications used"),
    ("IV.8", "Copy of the EU declaration of conformity (Art. 47)"),
    ("IV.9", "Post-market performance evaluation system per Art. 72, incl. the post-market monitoring plan (Art. 72(3))"),
]

REUSE = {
    "iso_42001": [
        ("IV.2", "ISO/IEC 42001 A.6.2.2-A.6.2.4 (requirements, design documentation, verification and validation) and A.7.2-A.7.6 (data)"),
        ("IV.3", "ISO/IEC 42001 A.6.2.6 (operation and monitoring), A.6.2.8 (event logs), A.8.2 (information for users)"),
        ("IV.5", "ISO/IEC 42001 clauses 6.1, 8.2, 8.3 and the AI risk register"),
        ("IV.9", "ISO/IEC 42001 A.6.2.6 monitoring records and clause 9.1"),
    ],
    "iso_27001": [
        ("IV.2(h)", "ISO/IEC 27001 Annex A technological controls for the Art. 15 cybersecurity evidence"),
        ("IV.3", "ISO/IEC 27001 A.8.15 logging for Art. 12 record-keeping evidence"),
        ("IV.6", "ISO/IEC 27001 A.8.32 change management records"),
    ],
}


def select_route(p: Dict[str, Any]) -> Dict[str, Any]:
    cat = p.get("annex_iii_category")
    std = (p.get("harmonised_standards_applied") or "none").lower()
    common = bool(p.get("common_specifications_applied"))
    if p.get("annex_i_product"):
        return {"route": "sectoral", "citation": "Art. 43(3)",
                "notified_body": "as required by the sectoral law",
                "rationale": f"Follow the conformity procedure of {p.get('annex_i_sectoral_law') or 'the applicable Annex I law'}; Chapter III Section 2 requirements are assessed within it."}
    if cat == "biometrics":
        if std == "full" or common:
            return {"route": "choice_annex_vi_or_vii", "citation": "Art. 43(1)",
                    "notified_body": "optional (provider choice)",
                    "rationale": "Biometrics with harmonised standards or common specifications applied in full: internal control (Annex VI) or notified body (Annex VII)."}
        return {"route": "annex_vii", "citation": "Art. 43(1)",
                "notified_body": "required",
                "rationale": "Biometrics without full application of harmonised standards or common specifications: Annex VII with a notified body."}
    if cat:
        note = "" if std == "full" else " Without full harmonised standards there is no presumption of conformity (Art. 40); document alternative solutions under Annex IV point 7."
        return {"route": "annex_vi", "citation": "Art. 43(2)", "notified_body": "no",
                "rationale": "Annex III points 2-8: internal control (Annex VI)." + note}
    return {"route": "not_applicable", "citation": "Art. 43 applies to high-risk systems only",
            "notified_body": "no", "rationale": "Confirm the tier with ai_system_risk_classifier.py."}


def next_steps(route: str) -> List[str]:
    steps = [
        "Run the Art. 9 risk management process and record it (Annex IV point 5).",
        "Build the Annex IV pack item by item; mark each item done, partial or missing with the evidence path.",
        "Implement Art. 12 logging and Art. 14 human oversight before testing.",
        "Plan post-market monitoring (Art. 72) and the serious incident procedure (Art. 73).",
    ]
    if route in ("annex_vi", "choice_annex_vi_or_vii"):
        steps.append("Check each referenced standard is cited as harmonised on the decision date (Art. 40).")
    if route in ("annex_vii", "choice_annex_vi_or_vii"):
        steps.append("Select a notified body designated for this scope; plan the QMS and technical documentation assessment (Annex VII).")
    if route != "not_applicable":
        steps += [
            "Sign the EU declaration of conformity (Art. 47) only after the assessment passes; affix CE marking (Art. 48).",
            "Register before placing on the market where Art. 49 requires it.",
            "Re-run this planner on any substantial modification (Art. 43(4)).",
        ]
    return steps


def plan(p: Dict[str, Any]) -> Dict[str, Any]:
    route = select_route(p)
    reuse = []
    if p.get("existing_iso_42001"):
        reuse += [{"annex_iv": k, "evidence": v} for k, v in REUSE["iso_42001"]]
    if p.get("existing_iso_27001"):
        reuse += [{"annex_iv": k, "evidence": v} for k, v in REUSE["iso_27001"]]
    return {
        "system_name": p.get("system_name"),
        "annex_iii_category": p.get("annex_iii_category"),
        "conformity_assessment": route,
        "annex_iv_checklist": [{"item": k, "content": v, "status": "todo"} for k, v in ANNEX_IV],
        "reuse_from_existing_certifications": reuse or [{"annex_iv": "-", "evidence": "No certification declared; build all evidence."}],
        "next_steps": next_steps(route["route"]),
        "verify": "Route rules and Annex IV items encode the text as adopted; check the consolidated text on EUR-Lex before relying on them.",
    }


SAMPLE = {"system_name": "CV screening assistant", "annex_iii_category": "employment",
          "harmonised_standards_applied": "none", "existing_iso_27001": True}


def render_text(r: Dict[str, Any], source: str) -> str:
    c = r["conformity_assessment"]
    out = ["EU AI ACT CONFORMITY PLAN", f"Source: {source}", f"System: {r['system_name']}",
           f"Route: {c['route']} ({c['citation']}); notified body: {c['notified_body']}", f"Why: {c['rationale']}", "",
           "Annex IV checklist:"]
    out += [f"  [ ] {i['item']}: {i['content']}" for i in r["annex_iv_checklist"]]
    out.append("Reuse:")
    out += [f"  - {x['annex_iv']}: {x['evidence']}" for x in r["reuse_from_existing_certifications"]]
    out.append("Next steps:")
    out += [f"  - {s}" for s in r["next_steps"]]
    out.append(r["verify"])
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser(description="Art. 43 route and Annex IV checklist for a high-risk AI system.")
    ap.add_argument("path", nargs="?")
    ap.add_argument("--output", choices=("text", "json"), default="text")
    a = ap.parse_args()
    if a.path:
        try:
            with open(a.path, encoding="utf-8") as f:
                payload = json.load(f)
        except (OSError, json.JSONDecodeError) as e:
            print(f"error: cannot read {a.path}: {e}", file=sys.stderr)
            return 1
        source = a.path
    else:
        payload, source = SAMPLE, "<embedded sample>"
    r = plan(payload)
    print(json.dumps(r, indent=2) if a.output == "json" else render_text(r, source))
    return 0


if __name__ == "__main__":
    sys.exit(main())
