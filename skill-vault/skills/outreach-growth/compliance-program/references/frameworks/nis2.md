# NIS2 (Directive (EU) 2022/2555 as transposed)

NIS2 binds entities through national transposing law, which can add detail and
sector rules. Whether an organization is an essential or important entity, which
Member State has jurisdiction, and which national act applies are legal decisions
for an authorized owner. There is no NIS2 certificate. Incident notification stages
and deadlines are covered by the `incident-reporting-obligations` skill and are not
restated here.

## Obligation map (evidence profile `nis2`)

| Domain label | Directive anchor | Evidence |
|---|---|---|
| `entity-classification-and-registration` | Art. 2-3, 27 | Size and sector analysis, classification decision, registration record |
| `management-body-approval-and-training` | Art. 20 | Board approval of measures, oversight records, management training records |
| `risk-analysis-and-security-policies` | Art. 21(2)(a) | Risk methodology, risk register, information system security policy |
| `incident-handling` | Art. 21(2)(b) | Detection, triage, response and post-incident review records |
| `business-continuity-and-crisis-management` | Art. 21(2)(c) | Backup management, disaster recovery, crisis management plans and exercises |
| `supply-chain-security` | Art. 21(2)(d) | Supplier inventory, security requirements, assessments of direct suppliers |
| `secure-acquisition-development-maintenance` | Art. 21(2)(e) | Secure development, vulnerability handling and disclosure |
| `effectiveness-assessment` | Art. 21(2)(f) | Policies and procedures to assess whether measures work: audits, tests, metrics |
| `cyber-hygiene-and-training` | Art. 21(2)(g) | Basic hygiene practices, staff training records |
| `cryptography` | Art. 21(2)(h) | Cryptography and encryption policy, key management |
| `hr-security-access-control-asset-management` | Art. 21(2)(i) | Personnel security, access control policy, asset inventory |
| `mfa-and-secure-communications` | Art. 21(2)(j) | Multi-factor or continuous authentication, secured voice, video, text and emergency communications |
| `incident-reporting` | Art. 23 | Significant-incident criteria, staged notification records (see `incident-reporting-obligations`) |
| `national-transposition-specifics` | National act | Sector rules, registration portal, supervisory contacts, penalties |

## Reuse

ISO 27001 evidence covers much of Article 21 (map with
`scripts/cross_framework_mapper.py`, id `nis2`). Article 20 management-body
accountability and the Article 23 reporting process usually need dedicated
artefacts. An implementing regulation sets more detailed technical requirements for
some digital-infrastructure entity types; check whether it applies.

## Common failure modes

- Classification assumed instead of decided and recorded.
- Board approval missing or limited to a policy signature with no oversight evidence.
- Supply-chain measures covering only contracts, not supplier security posture.
- No defined method to assess effectiveness of the measures.
