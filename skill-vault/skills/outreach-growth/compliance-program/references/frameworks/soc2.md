# SOC 2 lane (Trust Services Criteria attestation)

Criteria to confirm: AICPA 2017 Trust Services Criteria with revised points of focus
(2022). A SOC 2 report is an independent CPA firm's opinion on management's system
description and controls; there is no "SOC 2 certificate". This reference prepares
evidence; it produces no readiness percentage.

## Categories and when to select them

| Category | Criteria | Select when |
|---|---|---|
| Security (common criteria) | CC1-CC9 | Always; part of every SOC 2 report |
| Availability | A1.1-A1.3 | Customers rely on uptime commitments or SLAs |
| Confidentiality | C1.1-C1.2 | You hold information you have committed to keep confidential |
| Processing integrity | PI1.1-PI1.5 | Customers rely on complete, accurate, timely processing (transactions, calculations, analytics) |
| Privacy | P1-P8 | You collect, use, retain or disclose personal information and customers want assurance on it |

Over-scoping is an anti-pattern: every added category adds controls and testing
without adding customer value unless someone asked for it.

## Common criteria map

| Criteria | Domain |
|---|---|
| CC1 | Control environment |
| CC2 | Communication and information |
| CC3 | Risk assessment, including fraud and change |
| CC4 | Monitoring activities and deficiency communication |
| CC5 | Control activities, technology general controls, policies |
| CC6 | Logical and physical access |
| CC7 | System operations: vulnerabilities, monitoring, incidents, recovery |
| CC8 | Change management |
| CC9 | Risk mitigation: business disruption, vendors and business partners |

## Control matrix

Columns: control ID, criterion, description, type (preventive, detective,
corrective), owner, frequency, evidence, testing procedure, status. IDs follow
`{CATEGORY}-{NNN}` (SEC, AVL, CON, PRI, PRV). Generate a starting matrix with:

```bash
python3 scripts/control_matrix_builder.py --categories security,availability --format md
```

Then tailor every row to the real system, assign one accountable owner per control,
and confirm that each selected criterion has at least one control.

## Type 1 versus Type 2

| Aspect | Type 1 | Type 2 |
|---|---|---|
| Opinion covers | Description and control design at a point in time | Description, design and operating effectiveness over a period |
| Evidence | Policies, configurations, walkthroughs | Samples of control operation across the whole period |
| Period | A single date | An observation window agreed with the auditor (commonly 3 to 12 months) |
| Typical use | First report, design validation | Ongoing customer assurance |

Starting with Type 1 validates design before an observation period begins; skipping
it risks discovering design gaps after the window has started.

## Subservice organizations

- **Carve-out:** the report excludes the subservice organization's controls and
  references its own report; complementary subservice organization controls (CSOCs)
  are listed.
- **Inclusive:** the report covers the subservice organization's relevant controls;
  needs its cooperation and representation letter.
- **Complementary user entity controls (CUECs):** controls the customer must operate
  for the criteria to be met. List them explicitly; customers read this section.

## Observation-period discipline (Type 2)

- No skipped cycles: quarterly controls need every quarter, monthly controls every
  month, continuous controls no gaps, annual controls inside the period.
- Avoid changing controls mid-period; if unavoidable, record the change with
  rationale, effective date and impact on earlier samples.
- Keep an exception log as exceptions happen: what, when, impact, remediation,
  owner. Retroactive logs are a credibility problem.
- Expect sampling from the first month, not the last week.

## Anti-patterns

| Anti-pattern | Better approach |
|---|---|
| Point-in-time scramble before the audit | Evidence produced by the control's normal operation |
| Copy-paste policies that do not match operations | Policies written from how work is actually done |
| Missing vendor assessments | Vendor register with risk tiers and review schedule |
| Controls on paper only | Verify operating effectiveness; build controls into workflows |
| Treating the report as a project | Continuous ownership after the report is issued |
| Readiness percentage scores | Structural findings per control with owner and date |

Optional automated evidence collection: `references/automated-evidence.md`.
Audit question pack: `references/audit-questions/soc2.md`.
