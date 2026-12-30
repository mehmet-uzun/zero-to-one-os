#!/usr/bin/env python3
"""EU AI Act (Regulation (EU) 2024/1689) risk-tier classifier.

Standard library only. Deterministic decision order:
  1. Article 5 prohibited practice           -> prohibited
  2. Article 6(1) + Annex I product rule     -> high_risk
  3. Article 6(2) + Annex III category       -> high_risk, unless
  4. an Article 6(3) condition applies AND no profiling of natural persons
     (Article 6(3) second subparagraph: profiling always stays high-risk)
  5. Article 50 transparency trigger         -> limited_risk
  6. otherwise                               -> minimal_risk

Article 50 duties are reported for every non-prohibited tier because they
apply in addition to high-risk obligations. General-purpose AI models are a
separate model track (Articles 51-55) and are reported in their own block.

The tool encodes the text as adopted. It does not replace reading the
provisions: every flag in `legal_review` must go to a qualified reviewer.

Input JSON:
{
  "systems": [
    {
      "name": "CV screening assistant",
      "intended_purpose": "rank job applicants",
      "article_5_practice": null,
      "annex_i_product_or_safety_component": false,
      "annex_i_third_party_assessment_required": false,
      "annex_iii_category": "employment",
      "article_6_3_condition": null,          # "a" | "b" | "c" | "d" | null
      "performs_profiling": true,
      "interacts_with_natural_persons": false,
      "generates_synthetic_content": false,
      "emotion_recognition_or_biometric_categorisation": false,
      "deepfake_or_public_interest_text": false,
      "is_gpai_model": false,
      "training_compute_flops": null
    }
  ]
}

`article_5_practice` is the caller's legal pre-determination that a listed
practice applies in its prohibited context (for example emotion recognition
is prohibited only in workplace and education settings, Article 5(1)(f)).

Usage:
    python3 ai_system_risk_classifier.py                 # embedded sample
    python3 ai_system_risk_classifier.py systems.json
    python3 ai_system_risk_classifier.py systems.json --output json
"""

import argparse
import json
import sys
from typing import Any, Dict, List

ARTICLE_5_PRACTICES = {
    "manipulative_or_deceptive_techniques": "Art. 5(1)(a): subliminal, manipulative or deceptive techniques materially distorting behaviour and causing significant harm",
    "exploitation_of_vulnerabilities": "Art. 5(1)(b): exploiting vulnerabilities due to age, disability or a specific social or economic situation",
    "social_scoring": "Art. 5(1)(c): social scoring leading to detrimental or unfavourable treatment",
    "crime_prediction_by_profiling": "Art. 5(1)(d): predicting criminal offences based solely on profiling or personality traits",
    "untargeted_facial_scraping": "Art. 5(1)(e): untargeted scraping of facial images to build or expand facial recognition databases",
    "emotion_recognition_in_workplace_or_education": "Art. 5(1)(f): emotion recognition in the workplace or education institutions (medical or safety reasons excepted)",
    "biometric_categorisation_sensitive": "Art. 5(1)(g): biometric categorisation inferring race, political opinions, trade union membership, religious or philosophical beliefs, sex life or sexual orientation",
    "real_time_remote_biometric_id_law_enforcement": "Art. 5(1)(h): real-time remote biometric identification in publicly accessible spaces for law enforcement (narrow listed objectives excepted)",
}

ANNEX_III_CATEGORIES = {
    "biometrics": "Annex III point 1: biometrics",
    "critical_infrastructure": "Annex III point 2: critical infrastructure",
    "education": "Annex III point 3: education and vocational training",
    "employment": "Annex III point 4: employment, workers management, access to self-employment",
    "essential_services": "Annex III point 5: access to essential private and public services and benefits",
    "law_enforcement": "Annex III point 6: law enforcement",
    "migration_asylum_border": "Annex III point 7: migration, asylum and border control management",
    "justice_democratic_processes": "Annex III point 8: administration of justice and democratic processes",
}

ARTICLE_6_3_CONDITIONS = {
    "a": "Art. 6(3)(a): narrow procedural task",
    "b": "Art. 6(3)(b): improves the result of a previously completed human activity",
    "c": "Art. 6(3)(c): detects decision-making patterns or deviations without replacing or influencing the human assessment without proper human review",
    "d": "Art. 6(3)(d): preparatory task to an assessment relevant for Annex III purposes",
}

GPAI_SYSTEMIC_THRESHOLD_FLOPS = 1e25  # Art. 51(2): presumption when cumulative training compute is greater than 10^25


def transparency_duties(system: Dict[str, Any]) -> List[str]:
    duties = []
    if system.get("interacts_with_natural_persons"):
        duties.append("Art. 50(1) provider: design the system so people are informed they are interacting with AI")
    if system.get("generates_synthetic_content"):
        duties.append("Art. 50(2) provider: mark synthetic audio, image, video or text output in a machine-readable, detectable format")
    if system.get("emotion_recognition_or_biometric_categorisation"):
        duties.append("Art. 50(3) deployer: inform exposed persons about emotion recognition or biometric categorisation")
    if system.get("deepfake_or_public_interest_text"):
        duties.append("Art. 50(4) deployer: disclose deep fakes and AI-generated text published to inform the public on matters of public interest")
    return duties


def gpai_block(system: Dict[str, Any]) -> Dict[str, Any]:
    is_gpai = bool(system.get("is_gpai_model"))
    flops = system.get("training_compute_flops")
    systemic = bool(is_gpai and isinstance(flops, (int, float)) and flops > GPAI_SYSTEMIC_THRESHOLD_FLOPS)
    near = bool(is_gpai and isinstance(flops, (int, float)) and not systemic and flops >= GPAI_SYSTEMIC_THRESHOLD_FLOPS / 10)
    return {
        "is_gpai_model": is_gpai,
        "systemic_risk_presumed": systemic,
        "citation": "Art. 51(1)-(2) and Art. 53/55" if is_gpai else None,
        "near_threshold": near,
    }


def classify(system: Dict[str, Any]) -> Dict[str, Any]:
    name = system.get("name", "<unnamed>")
    review: List[str] = []
    art5 = system.get("article_5_practice")
    annex_iii = system.get("annex_iii_category")
    cond = system.get("article_6_3_condition")
    profiling = bool(system.get("performs_profiling"))
    annex_i = bool(system.get("annex_i_product_or_safety_component"))
    annex_i_tp = bool(system.get("annex_i_third_party_assessment_required"))
    gpai = gpai_block(system)
    if gpai["near_threshold"]:
        review.append("GPAI training compute within one order of magnitude of the Art. 51(2) threshold; confirm the compute estimate and any Commission designation (Art. 52)")

    if art5 and art5 not in ARTICLE_5_PRACTICES:
        review.append(f"Unknown article_5_practice key '{art5}'; classification continued without it")
    if annex_iii and annex_iii not in ANNEX_III_CATEGORIES:
        review.append(f"Unknown annex_iii_category key '{annex_iii}'; treated as not in Annex III")
        annex_iii = None

    base = {"name": name, "gpai": gpai, "transparency_obligations": [], "legal_review": review,
            "article_6_4_documentation_required": False}

    if art5 in ARTICLE_5_PRACTICES:
        base.update(tier="prohibited", citation=ARTICLE_5_PRACTICES[art5],
                    rationale="Listed Art. 5 practice in its prohibited context: may not be placed on the market, put into service or used.")
        review.append("Confirm the prohibited context and any narrow exception in Art. 5 with counsel before any use decision")
        return base

    base["transparency_obligations"] = transparency_duties(system)

    if annex_i and annex_i_tp:
        base.update(tier="high_risk", citation="Art. 6(1) + Annex I",
                    rationale="Safety component of, or itself, an Annex I product that requires third-party conformity assessment.")
        return base
    if annex_i and not annex_i_tp:
        review.append("Annex I product without third-party conformity assessment: Art. 6(1)(b) not met on the facts given; confirm with the sectoral procedure")

    if annex_iii:
        cat = ANNEX_III_CATEGORIES[annex_iii]
        if cond and cond not in ARTICLE_6_3_CONDITIONS:
            review.append(f"Unknown article_6_3_condition '{cond}'; ignored")
            cond = None
        if cond and profiling:
            base.update(tier="high_risk", citation=f"Art. 6(2) + {cat}; Art. 6(3) second subparagraph",
                        rationale="An Art. 6(3) condition was claimed but the system profiles natural persons, so it always stays high-risk.")
            return base
        if cond:
            tier = "limited_risk" if base["transparency_obligations"] else "minimal_risk"
            base.update(tier=tier, citation=f"{ARTICLE_6_3_CONDITIONS[cond]} (derogation from {cat})",
                        rationale="Annex III use case, Art. 6(3) condition applies and no profiling; not high-risk if it poses no significant risk of harm.",
                        article_6_4_documentation_required=True)
            review.append("Art. 6(3) derogation: document the assessment before placing on the market (Art. 6(4)) and register under Art. 49(2); check Commission guidelines on Art. 6")
            return base
        base.update(tier="high_risk", citation=f"Art. 6(2) + {cat}",
                    rationale="Annex III use case with no Art. 6(3) derogation.")
        return base

    if base["transparency_obligations"]:
        base.update(tier="limited_risk", citation="Art. 50",
                    rationale="Transparency trigger without high-risk classification.")
        return base

    base.update(tier="minimal_risk", citation="No Art. 5, Art. 6 or Art. 50 trigger on the facts given",
                rationale="No obligations under the Act beyond Art. 4 AI literacy; voluntary codes of conduct (Art. 95).")
    return base


def analyze(payload: Dict[str, Any]) -> Dict[str, Any]:
    systems = [classify(s) for s in payload.get("systems", [])]
    by_tier: Dict[str, int] = {}
    for s in systems:
        by_tier[s["tier"]] = by_tier.get(s["tier"], 0) + 1
    return {
        "total_systems": len(systems),
        "by_tier": by_tier,
        "gpai_models": [s["name"] for s in systems if s["gpai"]["is_gpai_model"]],
        "gpai_systemic_risk": [s["name"] for s in systems if s["gpai"]["systemic_risk_presumed"]],
        "systems": systems,
        "decision_order": "Art. 5 -> Art. 6(1)+Annex I -> Art. 6(2)+Annex III -> Art. 6(3) (profiling overrides) -> Art. 50 -> minimal",
    }


SAMPLE = {
    "systems": [
        {"name": "Employee emotion monitoring", "article_5_practice": "emotion_recognition_in_workplace_or_education"},
        {"name": "CV screening assistant", "annex_iii_category": "employment", "performs_profiling": True},
        {"name": "Application date sorter", "annex_iii_category": "employment", "article_6_3_condition": "d",
         "performs_profiling": False},
        {"name": "Support chatbot", "interacts_with_natural_persons": True},
        {"name": "Spam filter"},
        {"name": "Foundation model", "is_gpai_model": True, "training_compute_flops": 5e25},
    ]
}


def render_text(r: Dict[str, Any], source: str) -> str:
    out = ["EU AI ACT RISK CLASSIFICATION", f"Source: {source}", f"Systems: {r['total_systems']}  by tier: {r['by_tier']}", ""]
    for s in r["systems"]:
        flags = ""
        if s["gpai"]["is_gpai_model"]:
            flags += " [GPAI]"
        if s["gpai"]["systemic_risk_presumed"]:
            flags += " [SYSTEMIC RISK PRESUMED]"
        out.append(f"- {s['name']}{flags}")
        out.append(f"    tier: {s['tier']}")
        out.append(f"    citation: {s['citation']}")
        out.append(f"    rationale: {s['rationale']}")
        for d in s["transparency_obligations"]:
            out.append(f"    also: {d}")
        for note in s["legal_review"]:
            out.append(f"    LEGAL REVIEW: {note}")
    out.append("")
    out.append("Order: " + r["decision_order"])
    return "\n".join(out)


def main() -> int:
    p = argparse.ArgumentParser(description="EU AI Act risk-tier classifier (Art. 5, 6, 50; GPAI flag).")
    p.add_argument("path", nargs="?", help="systems JSON; embedded sample if omitted")
    p.add_argument("--output", choices=("text", "json"), default="text")
    a = p.parse_args()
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
    result = analyze(payload)
    print(json.dumps(result, indent=2) if a.output == "json" else render_text(result, source))
    return 0


if __name__ == "__main__":
    sys.exit(main())
