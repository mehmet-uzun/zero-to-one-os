#!/usr/bin/env python3
"""List candidate compliance frameworks for a declared organization profile.

The output is a candidate list for an authorized applicability decision, never the
decision itself. Each rule reads explicit profile facts (true, false or null). A
null or missing fact that could change the outcome makes the framework
"undetermined" and raises HUMAN_DECISION_REQUIRED, which stays a blocker until an
authorized owner records the fact.

Exit codes: 0 every rule resolved; 1 at least one undetermined framework or input
gap; 2 invalid or unsafe input.

Example:
    python3 scripts/framework_selector.py assets/templates/company-profile-template.json
"""

from __future__ import annotations

from typing import Any, Callable

from _common import (
    Review,
    build_report,
    emit_report,
    guarded_main,
    load_json,
    require_root_object,
    standard_parser,
)
from _frameworks import FRAMEWORKS, REUSE_ANCHORS

FACTS = (
    "processes_personal_data",
    "offers_to_or_monitors_people_in_eu",
    "sells_to_enterprise_b2b",
    "sells_to_us_customers",
    "products_include_ai",
    "ai_placed_on_market_or_used_in_eu",
    "products_are_medical_devices",
    "products_are_ivd",
    "sells_devices_in_eu",
    "sells_devices_in_us",
    "operates_testing_or_calibration_lab",
    "operates_medical_laboratory",
    "us_hipaa_covered_entity",
    "us_hipaa_business_associate",
    "processes_us_health_information",
    "operates_in_eu",
    "nis2_entity_in_scope",
    "adopts_nist_csf",
    "us_government_contractor",
)

def _and(*values: bool | None) -> bool | None:
    if any(v is False for v in values):
        return False
    if all(v is True for v in values):
        return True
    return None


def _or(*values: bool | None) -> bool | None:
    if any(v is True for v in values):
        return True
    if all(v is False for v in values):
        return False
    return None


def _hipaa(f: dict[str, bool | None]) -> bool | None:
    """Covered entity or business associate; unknown role matters only with US health data."""

    role = _or(f["us_hipaa_covered_entity"], f["us_hipaa_business_associate"])
    if role is None and f["processes_us_health_information"] is False:
        return False
    return role


def _facts(review: Review, profile: dict[str, Any]) -> dict[str, bool | None]:
    facts: dict[str, bool | None] = {}
    raw = review.object(profile.get("facts"), "facts")
    raw = raw or {}
    for key in FACTS:
        value = raw.get(key)
        if value is None or isinstance(value, bool):
            facts[key] = value
        else:
            review.add("TYPE_FACT", f"facts.{key}", "must be true, false or null")
            facts[key] = None
    for key in sorted(set(raw) - set(FACTS)):
        review.add("FACT_UNKNOWN", f"facts.{key}", "is not a recognized profile fact")
    return facts


# Each rule: framework id -> (predicate over facts, rationale when candidate,
# facts the predicate reads). The predicate returns True, False or None.
RULES: dict[str, tuple[Callable[[dict[str, bool | None]], bool | None], str, tuple[str, ...]]] = {
    "gdpr": (
        lambda f: _and(f["processes_personal_data"], f["offers_to_or_monitors_people_in_eu"]),
        "Personal data of people in the EU is processed; screen territorial scope and other privacy regimes in privacy-compliance.",
        ("processes_personal_data", "offers_to_or_monitors_people_in_eu"),
    ),
    "iso_27001": (
        lambda f: f["sells_to_enterprise_b2b"],
        "Enterprise customers commonly ask for an ISMS certificate; voluntary, and the usual reuse anchor for SOC 2, NIS2 and HIPAA evidence.",
        ("sells_to_enterprise_b2b",),
    ),
    "soc_2": (
        lambda f: _and(f["sells_to_enterprise_b2b"], f["sells_to_us_customers"]),
        "US enterprise customers commonly request a SOC 2 report; voluntary attestation.",
        ("sells_to_enterprise_b2b", "sells_to_us_customers"),
    ),
    "iso_42001": (
        lambda f: f["products_include_ai"],
        "AI in products or operations; voluntary AI management system. Deep work belongs to ai-governance.",
        ("products_include_ai",),
    ),
    "eu_ai_act": (
        lambda f: _and(f["products_include_ai"], f["ai_placed_on_market_or_used_in_eu"]),
        "AI systems placed on the EU market or used in the EU; role and risk class are decided in ai-governance.",
        ("products_include_ai", "ai_placed_on_market_or_used_in_eu"),
    ),
    "iso_13485": (
        lambda f: _or(f["products_are_medical_devices"], f["products_are_ivd"]),
        "Medical device or IVD products; QMS certification is the usual basis for regulatory market access.",
        ("products_are_medical_devices", "products_are_ivd"),
    ),
    "iso_14971": (
        lambda f: _or(f["products_are_medical_devices"], f["products_are_ivd"]),
        "Medical device or IVD products; risk management is assessed inside the QMS, FDA and EU lanes.",
        ("products_are_medical_devices", "products_are_ivd"),
    ),
    "eu_mdr": (
        lambda f: _and(_or(f["products_are_medical_devices"], f["products_are_ivd"]), f["sells_devices_in_eu"]),
        "Devices placed on the EU market; MDR for medical devices, IVDR for IVDs. Classification and route stay with RA.",
        ("products_are_medical_devices", "products_are_ivd", "sells_devices_in_eu"),
    ),
    "fda_qmsr": (
        lambda f: _and(_or(f["products_are_medical_devices"], f["products_are_ivd"]), f["sells_devices_in_us"]),
        "Devices commercially distributed in the US; QMSR inspection lane separate from ISO certification.",
        ("products_are_medical_devices", "products_are_ivd", "sells_devices_in_us"),
    ),
    "iso_17025": (
        lambda f: f["operates_testing_or_calibration_lab"],
        "Testing or calibration laboratory; accreditation is per activity and location.",
        ("operates_testing_or_calibration_lab",),
    ),
    "iso_15189": (
        lambda f: f["operates_medical_laboratory"],
        "Medical laboratory; accreditation does not replace national licensure (for example CLIA).",
        ("operates_medical_laboratory",),
    ),
    "hipaa": (
        _hipaa,
        "Covered entity or business associate handling protected health information.",
        ("us_hipaa_covered_entity", "us_hipaa_business_associate", "processes_us_health_information"),
    ),
    "nis2": (
        lambda f: _and(f["operates_in_eu"], f["nis2_entity_in_scope"]),
        "Essential or important entity under national NIS2 transposition; classification is a legal decision.",
        ("operates_in_eu", "nis2_entity_in_scope"),
    ),
    "nist_csf": (
        lambda f: _or(f["adopts_nist_csf"], f["us_government_contractor"]),
        "Voluntary framework adopted by choice or customer expectation; no certification of its own.",
        ("adopts_nist_csf", "us_government_contractor"),
    ),
}


def select(profile: dict[str, Any]) -> tuple[dict[str, Any], int]:
    review = Review()
    review.text(profile, "organization", "profile", max_chars=300)
    facts = _facts(review, profile)

    candidates: list[dict[str, Any]] = []
    undetermined: list[dict[str, Any]] = []
    not_indicated: list[str] = []
    for fid in sorted(RULES):
        predicate, rationale, keys = RULES[fid]
        outcome = predicate(facts)
        meta = FRAMEWORKS[fid]
        if outcome is True:
            candidates.append(
                {
                    "id": fid,
                    "name": meta["name"],
                    "kind": meta["kind"],
                    "lane": meta["lane"],
                    "binding": meta["binding"],
                    "handled_by": meta["owner_skill"],
                    "rationale": rationale,
                }
            )
        elif outcome is None:
            missing = sorted(k for k in keys if facts.get(k) is None)
            undetermined.append({"id": fid, "missing_facts": missing})
            review.add(
                "HUMAN_DECISION_REQUIRED",
                f"facts.{','.join(missing) or fid}",
                f"{fid}: applicability cannot be screened until an authorized owner records these facts",
                "blocker",
            )
        else:
            not_indicated.append(fid)

    selected = {c["id"] for c in candidates}
    anchors = []
    for fid in sorted(selected):
        wanted = REUSE_ANCHORS.get(fid, [])
        if wanted:
            anchors.append(
                {
                    "framework": fid,
                    "anchors_in_set": sorted(a for a in wanted if a in selected),
                    "anchors_not_in_set": sorted(a for a in wanted if a not in selected),
                }
            )
    # Suggested sequencing only: binding regimes first, then voluntary schemes.
    sequencing = [c["id"] for c in sorted(candidates, key=lambda c: (not c["binding"], c["id"]))]

    report = build_report(
        "framework_selector",
        review.findings,
        metrics={
            "candidates": len(candidates),
            "not_indicated": len(not_indicated),
            "undetermined": len(undetermined),
        },
    )
    report["candidates"] = candidates
    report["undetermined"] = undetermined
    report["not_indicated"] = not_indicated
    report["reuse_anchors"] = anchors
    report["suggested_sequencing"] = sequencing
    report["method"] = (
        "Rule screen over declared facts. Candidate means 'route to an authorized "
        "applicability decision', not 'applies'. Not-indicated means no declared fact "
        "triggered the rule, which is not a not-applicable determination."
    )
    return report, 1 if review.findings else 0


def main() -> int:
    parser = standard_parser(
        "Screen candidate compliance frameworks from a declared organization profile.",
        "Path to the local company-profile JSON file",
    )
    args = parser.parse_args()
    profile = require_root_object(load_json(args.input))
    report, code = select(profile)
    emit_report(report, args.output, force=args.force, compact=args.compact)
    return code


if __name__ == "__main__":
    guarded_main(main)
