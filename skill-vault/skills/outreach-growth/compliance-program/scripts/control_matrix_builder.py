#!/usr/bin/env python3
"""Generate a starting SOC 2 control matrix for the selected Trust Services categories.

Criteria IDs follow the AICPA 2017 Trust Services Criteria with the revised points
of focus (2022). Verify IDs and wording against the current AICPA publication
before use. The matrix is a design starting point: every row ships with an empty
owner and status "not-started", and must be tailored to the actual system. It
produces no readiness score.

Control ID scheme: SEC-nnn security (common criteria), AVL availability,
CON confidentiality, PRI processing integrity, PRV privacy.

Usage:
    python3 scripts/control_matrix_builder.py --categories security --format md
    python3 scripts/control_matrix_builder.py --categories security,availability --format json
Exit codes: 0 matrix produced; 2 unknown category or invalid arguments.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys

from _common import DISCLAIMER

# (control id, criterion, description, type, frequency, evidence)
TSC: dict[str, tuple[str, list[tuple[str, str, str, str, str, str]]]] = {
    "security": ("Security (common criteria)", [
        ("SEC-001", "CC1.1", "Commitment to integrity and ethical values", "Preventive", "Annual", "Code of conduct, signed acknowledgments"),
        ("SEC-002", "CC1.2", "Independent oversight of internal control by the board or equivalent body", "Preventive", "Quarterly", "Oversight meeting minutes, charter"),
        ("SEC-003", "CC1.3", "Structures, reporting lines, authorities and responsibilities", "Preventive", "Annual", "Organization chart, role descriptions"),
        ("SEC-004", "CC1.4", "Attract, develop and retain competent individuals", "Preventive", "Annual", "Job descriptions, training records"),
        ("SEC-005", "CC1.5", "Accountability for internal control responsibilities", "Preventive", "Annual", "Performance reviews, sanctions policy"),
        ("SEC-006", "CC2.1", "Relevant, quality information to support internal control", "Detective", "Continuous", "System inventory, data flow diagrams"),
        ("SEC-007", "CC2.2", "Internal communication of objectives and responsibilities", "Preventive", "Quarterly", "Policy distribution, awareness records"),
        ("SEC-008", "CC2.3", "Communication with external parties", "Preventive", "Continuous", "Customer commitments, incident notices, contact channels"),
        ("SEC-009", "CC3.1", "Objectives specified to enable risk identification", "Preventive", "Annual", "Risk methodology, risk appetite statement"),
        ("SEC-010", "CC3.2", "Risks identified and analyzed", "Detective", "Annual", "Risk assessment, threat model"),
        ("SEC-011", "CC3.3", "Fraud risk considered", "Detective", "Annual", "Fraud risk assessment"),
        ("SEC-012", "CC3.4", "Changes that could affect internal control identified and assessed", "Detective", "Quarterly", "Change impact assessments"),
        ("SEC-013", "CC4.1", "Ongoing and separate evaluations of controls", "Detective", "Continuous", "Monitoring results, internal audit reports"),
        ("SEC-014", "CC4.2", "Deficiencies evaluated and communicated for corrective action", "Corrective", "Quarterly", "Deficiency log, remediation plans"),
        ("SEC-015", "CC5.1", "Control activities selected to mitigate risks", "Preventive", "Annual", "Control matrix, risk treatment plan"),
        ("SEC-016", "CC5.2", "General controls over technology", "Preventive", "Annual", "IT general controls documentation"),
        ("SEC-017", "CC5.3", "Control activities deployed through policies and procedures", "Preventive", "Annual", "Policy library, procedure acknowledgments"),
        ("SEC-018", "CC6.1", "Logical access security over protected assets (authentication, encryption at rest)", "Preventive", "Continuous", "IAM and MFA configuration, encryption settings"),
        ("SEC-019", "CC6.2", "Users registered and authorized before credentials are issued; removed when no longer authorized", "Preventive", "Continuous", "Provisioning tickets, approvals, deprovisioning records"),
        ("SEC-020", "CC6.3", "Role-based access, least privilege and periodic access review", "Detective", "Quarterly", "Access reviews, role matrix"),
        ("SEC-021", "CC6.4", "Physical access to facilities and assets restricted", "Preventive", "Continuous", "Badge and visitor logs, or subservice carve-out reference"),
        ("SEC-022", "CC6.5", "Protections removed from assets only after data cannot be recovered", "Preventive", "Continuous", "Media sanitization and disposal records"),
        ("SEC-023", "CC6.6", "Protection against threats from outside system boundaries", "Preventive", "Continuous", "Firewall and WAF rules, remote access controls"),
        ("SEC-024", "CC6.7", "Transmission, movement and removal of information restricted and protected", "Preventive", "Continuous", "TLS configuration, DLP rules, media policy"),
        ("SEC-025", "CC6.8", "Unauthorized or malicious software prevented or detected", "Detective", "Continuous", "Endpoint protection status, allowlisting"),
        ("SEC-026", "CC7.1", "Configuration changes and vulnerabilities detected", "Detective", "Weekly", "Vulnerability scans, configuration monitoring"),
        ("SEC-027", "CC7.2", "System components monitored for anomalies", "Detective", "Continuous", "SIEM alert rules, alert records"),
        ("SEC-028", "CC7.3", "Security events evaluated to identify incidents", "Detective", "Continuous", "Triage records, classification criteria"),
        ("SEC-029", "CC7.4", "Incidents responded to under a defined program", "Corrective", "Continuous", "Incident response plan, incident tickets"),
        ("SEC-030", "CC7.5", "Recovery from incidents", "Corrective", "Continuous", "Recovery records, post-incident reviews"),
        ("SEC-031", "CC8.1", "Changes authorized, designed, tested, approved and implemented", "Preventive", "Continuous", "Change tickets, approvals, test results, deployment logs"),
        ("SEC-032", "CC9.1", "Risk mitigation for business disruption", "Preventive", "Annual", "Continuity plan, insurance review"),
        ("SEC-033", "CC9.2", "Vendor and business partner risk managed", "Preventive", "Annual", "Vendor register, assessments, subservice reports"),
    ]),
    "availability": ("Availability", [
        ("AVL-001", "A1.1", "Capacity maintained and monitored", "Detective", "Continuous", "Capacity dashboards, scaling policies"),
        ("AVL-002", "A1.2", "Environmental protections, backups and recovery infrastructure", "Preventive", "Daily", "Backup logs, redundancy configuration"),
        ("AVL-003", "A1.2", "Disaster recovery plan maintained", "Preventive", "Annual", "DR plan, recovery procedures"),
        ("AVL-004", "A1.3", "Recovery plan procedures tested", "Detective", "Annual", "DR test results, recovery objective measurements"),
    ]),
    "confidentiality": ("Confidentiality", [
        ("CON-001", "C1.1", "Confidential information identified and classified", "Preventive", "Quarterly", "Classification policy, confidential data inventory"),
        ("CON-002", "C1.1", "Confidential information protected while retained", "Preventive", "Continuous", "Encryption settings, need-to-know access"),
        ("CON-003", "C1.2", "Confidential information disposed of as committed", "Preventive", "Continuous", "Retention schedule, deletion records"),
    ]),
    "processing-integrity": ("Processing integrity", [
        ("PRI-001", "PI1.1", "Processing objectives, data definitions and specifications documented and communicated", "Preventive", "Annual", "Data definitions, product specifications"),
        ("PRI-002", "PI1.2", "Inputs complete and accurate", "Preventive", "Continuous", "Input validation rules, rejection logs"),
        ("PRI-003", "PI1.3", "Processing complete, accurate and timely", "Detective", "Continuous", "Reconciliations, job monitoring"),
        ("PRI-004", "PI1.4", "Outputs complete, accurate and delivered to intended recipients", "Detective", "Continuous", "Output checks, distribution logs"),
        ("PRI-005", "PI1.5", "Stored inputs and outputs complete, accurate and protected", "Preventive", "Continuous", "Storage integrity checks"),
    ]),
    "privacy": ("Privacy", [
        ("PRV-001", "P1.1", "Privacy notice provided", "Preventive", "Annual", "Notice versions and publication records"),
        ("PRV-002", "P2.1", "Choice and consent communicated and obtained", "Preventive", "Continuous", "Consent records"),
        ("PRV-003", "P3.1", "Collection consistent with objectives", "Preventive", "Continuous", "Collection review, purpose register"),
        ("PRV-004", "P3.2", "Explicit consent for sensitive information where required", "Preventive", "Continuous", "Explicit consent records"),
        ("PRV-005", "P4.1", "Use limited to stated purposes", "Preventive", "Continuous", "Use restrictions, purpose review"),
        ("PRV-006", "P4.2", "Retention as committed", "Preventive", "Quarterly", "Retention schedule, retention reports"),
        ("PRV-007", "P4.3", "Secure disposal", "Preventive", "Continuous", "Deletion and disposal records"),
        ("PRV-008", "P5.1", "Data subject access", "Corrective", "Continuous", "Request log, response records"),
        ("PRV-009", "P5.2", "Correction of personal information", "Corrective", "Continuous", "Correction records"),
        ("PRV-010", "P6.1", "Disclosure to third parties only with notice and consent", "Preventive", "Continuous", "Disclosure approvals, recipient list"),
        ("PRV-011", "P6.2", "Record of authorized disclosures", "Detective", "Continuous", "Disclosure log"),
        ("PRV-012", "P6.3", "Record of unauthorized disclosures", "Detective", "Continuous", "Breach log"),
        ("PRV-013", "P6.4", "Privacy commitments obtained from vendors", "Preventive", "Annual", "Data processing agreements"),
        ("PRV-014", "P6.5", "Vendors notify of unauthorized disclosures", "Detective", "Continuous", "Contract clauses, vendor notices"),
        ("PRV-015", "P6.6", "Breach notification to affected parties and regulators", "Corrective", "Continuous", "Notification records"),
        ("PRV-016", "P6.7", "Accounting of disclosures on request", "Corrective", "Continuous", "Accounting records"),
        ("PRV-017", "P7.1", "Personal information accurate and complete", "Detective", "Quarterly", "Quality checks"),
        ("PRV-018", "P8.1", "Inquiries, complaints and disputes monitored and resolved", "Detective", "Quarterly", "Complaint log, privacy reviews"),
    ]),
}
FIELDS = ("control_id", "tsc_criterion", "category", "description", "control_type", "frequency", "evidence", "owner", "status")


def build(categories: list[str]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for cat in categories:
        name, controls = TSC[cat]
        for cid, crit, desc, ctype, freq, evidence in controls:
            rows.append(dict(zip(FIELDS, (cid, crit, name, desc, ctype, freq, evidence, "", "not-started"))))
    return rows


def render(rows: list[dict[str, str]], fmt: str) -> str:
    if fmt == "json":
        return json.dumps({"controls": rows, "total": len(rows), "disclaimer": DISCLAIMER}, indent=2, sort_keys=True) + "\n"
    if fmt == "csv":
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
        return buf.getvalue()
    lines = ["# SOC 2 control matrix (starting point)", "", "| " + " | ".join(FIELDS) + " |", "|" + "---|" * len(FIELDS)]
    for row in rows:
        lines.append("| " + " | ".join(row[f] for f in FIELDS) + " |")
    lines += ["", f"Total controls: {len(rows)}. {DISCLAIMER}", ""]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0], epilog=DISCLAIMER)
    parser.add_argument("--categories", required=True, help=f"Comma-separated: {','.join(TSC)}")
    parser.add_argument("--format", choices=("md", "json", "csv"), default="md")
    args = parser.parse_args()
    categories = [c.strip().lower() for c in args.categories.split(",") if c.strip()]
    unknown = [c for c in categories if c not in TSC]
    if unknown or not categories:
        print(f"INPUT_ERROR: unknown categories {unknown}; valid: {', '.join(TSC)}", file=sys.stderr)
        return 2
    if "security" not in categories:
        print("NOTE: the security common criteria are part of every SOC 2 report; added.", file=sys.stderr)
        categories.insert(0, "security")
    ordered = [c for c in TSC if c in categories]
    sys.stdout.write(render(build(ordered), args.format))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
