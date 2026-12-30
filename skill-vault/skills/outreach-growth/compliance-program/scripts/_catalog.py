#!/usr/bin/env python3
"""Per-framework process labels and scope vocabulary used by the local checks.

The labels are workflow topics. They are not clause text from any standard, not a
clause map, and not a substitute for an authorized copy. Listing a framework here
does not decide that it applies to an organization, and the profiles carry no
assurance meaning: selecting an accreditation or attestation profile does not make
a result an accreditation outcome or an auditor's opinion.
"""

from __future__ import annotations

from dataclasses import dataclass

# --- Scope vocabulary ------------------------------------------------------

DEVICE_LIFECYCLE_ACTIVITIES = (
    "design-and-development",
    "manufacturing",
    "contract-manufacturing",
    "sterilization",
    "packaging-and-labeling",
    "storage",
    "distribution",
    "installation",
    "servicing",
    "software-development",
    "complaint-handling",
    "postmarket-surveillance",
    "regulatory-reporting",
)

LABORATORY_ACTIVITIES = (
    "sampling",
    "testing",
    "calibration",
    "examination",
    "point-of-care-testing",
    "specimen-collection-and-transport",
    "method-development-and-validation",
    "interpretation-and-advice",
    "subcontracted-activity",
    "storage-and-retention",
    "data-and-reporting",
)

ORGANIZATIONAL_ACTIVITIES = (
    "software-development",
    "hosting-and-operations",
    "managed-services",
    "data-processing",
    "customer-support",
    "physical-facilities",
    "outsourced-development",
    "payment-processing",
    "health-data-processing",
    "remote-work",
)

# --- Process/evidence domains ---------------------------------------------

# Retained under its original name: the device QMS domain set stays the default
# vocabulary for manifests written against earlier versions of this skill.
PROCESS_DOMAINS = (
    "scope-and-roles",
    "document-and-record-control",
    "risk-management",
    "design-and-development",
    "supplier-controls",
    "production-and-service",
    "process-and-software-validation",
    "identification-and-traceability",
    "complaints-and-feedback",
    "postmarket-and-vigilance",
    "nonconformity-and-capa",
    "internal-audit",
    "management-review",
    "training-and-competence",
    "change-control",
)

RISK_MANAGEMENT_DOMAINS = (
    "risk-management-plan",
    "risk-management-file",
    "competence-and-authority",
    "intended-use-and-characteristics",
    "hazard-identification",
    "risk-estimation-and-evaluation",
    "risk-control-option-analysis",
    "risk-control-implementation-and-verification",
    "risk-control-side-effects-review",
    "residual-risk-evaluation",
    "benefit-risk-analysis",
    "overall-residual-risk-evaluation",
    "risk-management-review-and-report",
    "production-and-postproduction-information",
    "change-control",
)

TESTING_LABORATORY_DOMAINS = (
    "scope-and-impartiality",
    "organizational-structure-and-management",
    "personnel-competence",
    "facilities-and-environmental-conditions",
    "equipment-and-calibration",
    "metrological-traceability",
    "externally-provided-products-and-services",
    "review-of-requests-and-contracts",
    "method-selection-verification-and-validation",
    "sampling",
    "handling-of-items",
    "technical-records",
    "measurement-uncertainty",
    "validity-of-results-and-proficiency-testing",
    "reporting-and-decision-rules",
    "complaints",
    "nonconforming-work",
    "data-and-information-management",
    "internal-audit",
    "management-review",
    "corrective-action-and-improvement",
)

MEDICAL_LABORATORY_DOMAINS = (
    "scope-and-impartiality",
    "organizational-structure-and-governance",
    "personnel-competence",
    "facilities-and-safety",
    "equipment-and-calibration",
    "metrological-traceability",
    "reagents-and-consumables",
    "externally-provided-products-and-services",
    "pre-examination-processes",
    "examination-methods-verification-and-validation",
    "measurement-uncertainty",
    "validity-of-results-and-external-quality-assessment",
    "point-of-care-testing",
    "post-examination-and-reporting",
    "laboratory-information-management",
    "complaints",
    "nonconformity-and-corrective-action",
    "risk-management-and-improvement",
    "internal-audit",
    "management-review",
    "continuity-and-emergency-preparedness",
)

ISMS_DOMAINS = (
    "context-and-scope",
    "leadership-and-policy",
    "risk-assessment-and-treatment",
    "statement-of-applicability",
    "objectives-and-planning",
    "resources-competence-awareness",
    "documented-information",
    "operational-planning-and-control",
    "organizational-controls",
    "people-controls",
    "physical-controls",
    "technological-controls",
    "performance-monitoring",
    "internal-audit",
    "management-review",
    "nonconformity-and-corrective-action",
)

SOC2_DOMAINS = (
    "system-description-and-boundaries",
    "cc1-control-environment",
    "cc2-communication-and-information",
    "cc3-risk-assessment",
    "cc4-monitoring-activities",
    "cc5-control-activities",
    "cc6-logical-and-physical-access",
    "cc7-system-operations",
    "cc8-change-management",
    "cc9-risk-mitigation",
    "availability",
    "confidentiality",
    "processing-integrity",
    "privacy",
    "subservice-organizations-and-cuecs",
)

NIST_CSF_DOMAINS = (
    "current-and-target-profile",
    "govern-organizational-context",
    "govern-risk-management-strategy",
    "govern-roles-and-responsibilities",
    "govern-policy",
    "govern-oversight",
    "govern-supply-chain",
    "identify-asset-management",
    "identify-risk-assessment",
    "identify-improvement",
    "protect-identity-and-access",
    "protect-awareness-and-training",
    "protect-data-security",
    "protect-platform-security",
    "protect-infrastructure-resilience",
    "detect-continuous-monitoring",
    "detect-adverse-event-analysis",
    "respond-incident-management",
    "respond-incident-analysis",
    "respond-reporting-and-communication",
    "respond-mitigation",
    "recover-plan-execution",
    "recover-communication",
)

NIS2_DOMAINS = (
    "entity-classification-and-registration",
    "management-body-approval-and-training",
    "risk-analysis-and-security-policies",
    "incident-handling",
    "business-continuity-and-crisis-management",
    "supply-chain-security",
    "secure-acquisition-development-maintenance",
    "effectiveness-assessment",
    "cyber-hygiene-and-training",
    "cryptography",
    "hr-security-access-control-asset-management",
    "mfa-and-secure-communications",
    "incident-reporting",
    "national-transposition-specifics",
)

HIPAA_DOMAINS = (
    "applicability-and-role",
    "security-management-process",
    "assigned-security-responsibility",
    "workforce-security-and-access-management",
    "security-awareness-and-training",
    "security-incident-procedures",
    "contingency-plan",
    "evaluation",
    "business-associate-contracts",
    "facility-and-device-controls",
    "technical-access-control-and-authentication",
    "audit-controls-and-integrity",
    "transmission-security",
    "policies-documentation-and-retention",
    "privacy-rule-uses-disclosures-and-rights",
    "breach-notification",
)

EU_MDR_DOMAINS = (
    "classification-and-conformity-route",
    "qms-and-manufacturer-obligations",
    "person-responsible-for-regulatory-compliance",
    "technical-documentation",
    "gspr-matrix",
    "risk-management",
    "clinical-evaluation-and-pmcf",
    "post-market-surveillance-and-psur",
    "vigilance",
    "udi-and-registration",
    "labeling-and-instructions-for-use",
    "economic-operators",
    "notified-body-interface",
    "declaration-of-conformity",
)

# --- Scope-item field sets -------------------------------------------------

DEVICE_PRODUCT_FIELDS = (
    ("family", 300),
    ("intended_use", 2_000),
    ("classification_or_rationale", 1_000),
)

CALIBRATION_SCOPE_FIELDS = (
    ("discipline", 300),
    ("method_or_procedure", 500),
    ("measurand_or_property", 500),
    ("range_and_uncertainty", 500),
)

SYSTEM_SCOPE_FIELDS = (
    ("system_or_service", 300),
    ("boundary_description", 2_000),
    ("data_categories", 1_000),
)

EXAMINATION_SCOPE_FIELDS = (
    ("discipline", 300),
    ("examination_or_measurand", 500),
    ("method_or_procedure", 500),
    ("primary_sample_type", 300),
)


@dataclass(frozen=True)
class StandardProfile:
    """Declared vocabulary for one standard. Carries no conformity meaning."""

    key: str
    label: str
    assurance_lane: str
    activities_section: str
    scope_activities: tuple[str, ...]
    scope_item_section: str
    scope_item_fields: tuple[tuple[str, int], ...]
    process_domains: tuple[str, ...]


STANDARDS: dict[str, StandardProfile] = {
    "iso-13485": StandardProfile(
        key="iso-13485",
        label="ISO 13485 medical device quality management system",
        assurance_lane="third-party certification",
        activities_section="lifecycle_activities",
        scope_activities=DEVICE_LIFECYCLE_ACTIVITIES,
        scope_item_section="products",
        scope_item_fields=DEVICE_PRODUCT_FIELDS,
        process_domains=PROCESS_DOMAINS,
    ),
    "iso-14971": StandardProfile(
        key="iso-14971",
        label="ISO 14971 application of risk management to medical devices",
        assurance_lane="no certification scheme of its own; supports a declared lane",
        activities_section="lifecycle_activities",
        scope_activities=DEVICE_LIFECYCLE_ACTIVITIES,
        scope_item_section="products",
        scope_item_fields=DEVICE_PRODUCT_FIELDS,
        process_domains=RISK_MANAGEMENT_DOMAINS,
    ),
    "iso-17025": StandardProfile(
        key="iso-17025",
        label="ISO/IEC 17025 competence of testing and calibration laboratories",
        assurance_lane="accreditation by an accreditation body",
        activities_section="laboratory_activities",
        scope_activities=LABORATORY_ACTIVITIES,
        scope_item_section="scope_items",
        scope_item_fields=CALIBRATION_SCOPE_FIELDS,
        process_domains=TESTING_LABORATORY_DOMAINS,
    ),
    "iso-15189": StandardProfile(
        key="iso-15189",
        label="ISO 15189 quality and competence of medical laboratories",
        assurance_lane="accreditation by an accreditation body",
        activities_section="laboratory_activities",
        scope_activities=LABORATORY_ACTIVITIES,
        scope_item_section="scope_items",
        scope_item_fields=EXAMINATION_SCOPE_FIELDS,
        process_domains=MEDICAL_LABORATORY_DOMAINS,
    ),
    "iso-27001": StandardProfile(
        key="iso-27001",
        label="ISO/IEC 27001 information security management system",
        assurance_lane="third-party certification",
        activities_section="in_scope_activities",
        scope_activities=ORGANIZATIONAL_ACTIVITIES,
        scope_item_section="systems",
        scope_item_fields=SYSTEM_SCOPE_FIELDS,
        process_domains=ISMS_DOMAINS,
    ),
    "soc-2": StandardProfile(
        key="soc-2",
        label="SOC 2 examination against the AICPA Trust Services Criteria",
        assurance_lane="attestation examination by an independent CPA firm",
        activities_section="in_scope_activities",
        scope_activities=ORGANIZATIONAL_ACTIVITIES,
        scope_item_section="systems",
        scope_item_fields=SYSTEM_SCOPE_FIELDS,
        process_domains=SOC2_DOMAINS,
    ),
    "nist-csf": StandardProfile(
        key="nist-csf",
        label="NIST Cybersecurity Framework 2.0 organizational profile",
        assurance_lane="voluntary framework; no certification or attestation of its own",
        activities_section="in_scope_activities",
        scope_activities=ORGANIZATIONAL_ACTIVITIES,
        scope_item_section="systems",
        scope_item_fields=SYSTEM_SCOPE_FIELDS,
        process_domains=NIST_CSF_DOMAINS,
    ),
    "nis2": StandardProfile(
        key="nis2",
        label="EU NIS2 Directive risk-management and reporting obligations",
        assurance_lane="supervision by national competent authorities under transposing law",
        activities_section="in_scope_activities",
        scope_activities=ORGANIZATIONAL_ACTIVITIES,
        scope_item_section="systems",
        scope_item_fields=SYSTEM_SCOPE_FIELDS,
        process_domains=NIS2_DOMAINS,
    ),
    "hipaa": StandardProfile(
        key="hipaa",
        label="US HIPAA Privacy, Security and Breach Notification Rules",
        assurance_lane="regulator enforcement; no certification scheme",
        activities_section="in_scope_activities",
        scope_activities=ORGANIZATIONAL_ACTIVITIES,
        scope_item_section="systems",
        scope_item_fields=SYSTEM_SCOPE_FIELDS,
        process_domains=HIPAA_DOMAINS,
    ),
    "eu-mdr": StandardProfile(
        key="eu-mdr",
        label="EU Medical Device Regulation (EU) 2017/745 manufacturer obligations",
        assurance_lane="EU conformity assessment (notified body where the route requires it)",
        activities_section="lifecycle_activities",
        scope_activities=DEVICE_LIFECYCLE_ACTIVITIES,
        scope_item_section="products",
        scope_item_fields=DEVICE_PRODUCT_FIELDS,
        process_domains=EU_MDR_DOMAINS,
    ),
}

STANDARD_KEYS = tuple(sorted(STANDARDS))
DEFAULT_STANDARD = "iso-13485"

# --- Lane-specific catalogs ------------------------------------------------

QMSR_TRANSITION_ITEMS = (
    "qmsr-source-basis",
    "applicability-owner",
    "fda-supplemental-provisions",
    "legacy-qsr-reference-disposition",
    "pre-effective-date-record-review",
    "inspection-accessible-records",
    "inspection-process-training",
    "qsit-retirement",
    "complaint-and-servicing-records",
    "labeling-and-packaging-controls",
    "software-validation-impact",
    "supplier-and-outsourced-process-controls",
    "certificate-claims-review",
    "change-control-approval",
)

TRACEABILITY_LINKS = (
    "intended_use",
    "hazard_or_signal",
    "risk_evaluation",
    "risk_control",
    "design_input",
    "design_output",
    "verification",
    "validation",
    "production_control",
    "postmarket_source",
)
