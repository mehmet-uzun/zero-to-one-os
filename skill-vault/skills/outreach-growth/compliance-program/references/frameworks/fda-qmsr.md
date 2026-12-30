# FDA QMSR lane (21 CFR Part 820)

Basis: device-lane research of 2026-07-23 (see `references/source-ledger.md`). This is
an evidence-preparation guide, not legal advice or an applicability decision.

## Current state

- The Quality Management System Regulation has been effective and enforced since
  **2026-02-02**. Part 820 incorporates ISO 13485:2016 by reference (plus ISO 9000:2015
  clause 3) and keeps FDA-specific provisions: requirements and scope (820.10),
  records (820.35, for example complaint and servicing records) and device labeling
  and packaging controls (820.45). Other parts are unchanged, including 801
  (labeling), 803 (medical device reporting), 806 (corrections and removals) and
  830 (UDI).
- FDA inspects under Compliance Program **7382.850**; QSIT is retired.
- Investigators may review management review, internal audit and supplier audit
  reports; the former exemption was not retained. Records created before the
  effective date can also be reviewed.
- ISO 13485 certification does not exempt anyone from FDA inspection, and FDA does
  not issue ISO certificates.

## Cite ISO 13485 clauses, not legacy QSR sections

Legacy section numbers (820.20, 820.30, 820.40, 820.50, 820.70, 820.75, 820.90,
820.100, 820.180-820.198, 820.250) no longer exist. Inventory them in procedures,
forms, training and supplier agreements and disposition each reference under change
control (`check_qmsr_transition.py`, item `legacy-qsr-reference-disposition`).

The table below is a **historical index for finding old references only**. Do not
use it as the current control framework.

| Legacy QSR reference | Where the topic now sits |
|---|---|
| 820.20 management responsibility | ISO 13485 5.1, 5.5, 5.6 |
| 820.30 design controls | ISO 13485 7.3 |
| 820.40 document controls | ISO 13485 4.2.4 |
| 820.50 purchasing controls | ISO 13485 7.4 |
| 820.70 / 820.75 production and process controls, validation | ISO 13485 6.3, 6.4, 7.5 (7.5.6 validation) |
| 820.90 nonconforming product | ISO 13485 8.3 |
| 820.100 CAPA | ISO 13485 8.5.2, 8.5.3 |
| 820.180-820.186 records, DMR, DHR, QSR | ISO 13485 4.2.3, 4.2.5 plus 21 CFR 820.35 |
| 820.198 complaint files | ISO 13485 8.2.2 plus 21 CFR 820.35 |

## Evidence that is FDA-specific

- Complaint and servicing records meeting 820.35, with reportability decisions under
  Part 803 made by authorized roles. Reporting timelines live in the
  `incident-reporting-obligations` skill; do not restate them here.
- Labeling and packaging controls under 820.45 and Part 801; UDI under Part 830.
- Corrections and removals decisions under Part 806.
- Inspection-accessible management review, internal audit and supplier audit
  records, retrievable without rewriting or backdating.
- Training on the current inspection process.

## Device cybersecurity (premarket and postmarket)

For devices with software that can connect to networks, prepare:

| Element | Content |
|---|---|
| Threat model | Trust boundaries, attack surfaces, threats and mitigations |
| Security controls | Authentication, authorization, cryptography, update integrity, logging |
| SBOM | Machine-readable software bill of materials (for example SPDX or CycloneDX) |
| Security testing | Penetration testing, fuzzing, static and dynamic analysis, vulnerability scanning |
| Postmarket plan | Vulnerability monitoring, assessment, patch development and validation, customer communication |

Coordinated vulnerability disclosure: publish an intake channel and set internal
targets for acknowledgment, initial assessment, fix and coordinated publication.
Those targets are organizational commitments; check current FDA cybersecurity
guidance for what a submission must contain.

## Health-data regulation screen for devices

Whether HIPAA applies depends on who handles the data and in what role, not on the
device alone. Screening questions for the privacy owner:

| Device or product pattern | HIPAA question |
|---|---|
| Standalone device, no data leaves it | Usually outside HIPAA; confirm no PHI is stored or transmitted |
| Connected device sending patient data to a provider | Is the manufacturer a business associate of the provider? |
| Device integrated with an EHR | Business associate agreement and Security Rule safeguards likely in scope |
| Software storing patient information for a covered entity | Business associate role; Security Rule safeguards |
| Consumer wellness app | HIPAA only if acting for a covered entity; other privacy and consumer-protection law may apply |

Route the decision to the `privacy-compliance` skill and record it as an
applicability decision in the scope intake.

## Checks

- `scripts/check_qmsr_transition.py` with `assets/templates/qmsr-transition-template.json`
- `scripts/validate_scope_intake.py --standard iso-13485`
- `scripts/check_traceability.py` (design and risk traceability)
- `check_capa.py` in the `capa-nonconformance` skill
