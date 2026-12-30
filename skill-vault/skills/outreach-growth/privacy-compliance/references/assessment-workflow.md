# Article-by-article assessment workflow

A compliance assessment of one organization, business unit or system against the regimes that apply. Every finding cites the article (and paragraph) it rests on; status per area is compliant, partial, non-compliant or not assessed. No overall percentage score: a score hides which obligation fails.

## Contents

- [Phase 1: applicability and regime choice](#phase-1-applicability-and-regime-choice)
- [Phase 2: records of processing](#phase-2-records-of-processing)
- [Phase 3: lawful basis](#phase-3-lawful-basis)
- [Phase 4: transparency and rights](#phase-4-transparency-and-rights)
- [Phase 5: DPIA](#phase-5-dpia)
- [Phase 6: breach readiness](#phase-6-breach-readiness)
- [Phase 7: transfers](#phase-7-transfers)
- [Phase 8: security and processors](#phase-8-security-and-processors)
- [Phase 9: findings and roadmap](#phase-9-findings-and-roadmap)
- [Verification checklist](#verification-checklist)

## Phase 1: applicability and regime choice

| Regime | Applies when | Jurisdiction file |
|---|---|---|
| EU GDPR | Establishment in the EU/EEA (Art. 3(1)); or offering goods or services to people in the EU, or monitoring their behaviour there (Art. 3(2)) | [yargi/ab-gdpr.md](yargi/ab-gdpr.md) |
| UK GDPR | Same tests for the UK | [yargi/bk-gdpr.md](yargi/bk-gdpr.md) |
| KVKK | Processing personal data of natural persons wholly or partly by automated means, or non-automated as part of a filing system, by controllers in or targeting Türkiye (Law 6698 Art. 2) | [yargi/kvkk.md](yargi/kvkk.md) |
| CCPA/CPRA | A for-profit business meeting a revenue or volume threshold that handles personal information of California residents | [yargi/ccpa.md](yargi/ccpa.md) |

Record: entities, establishments, where decisions on purposes and means are taken, target markets, monitoring (tracking, profiling), and whether a representative is needed (GDPR Art. 27, UK GDPR Art. 27, KVKK data controller representative). Several regimes often apply at once; run phases 2-8 per regime and keep the strictest operational rule.

## Phase 2: records of processing

- Build or refresh the register with `scripts/ropa.py` (template, draft parse from policies, validate, report). The same format covers GDPR Art. 30(1) controller records, Art. 30(2) processor records and the KVKK processing inventory.
- The GDPR Art. 30(5) exemption for organizations under 250 employees falls away when processing is likely to result in a risk, is not occasional, or includes special-category or criminal-offence data; in practice regular customer or employee processing is covered.
- Common gaps: missing retention periods, vague purposes ("business operations"), processors not linked to their agreements, transfers without a mechanism, register not reviewed after a change.

## Phase 3: lawful basis

One basis per purpose, chosen before processing, recorded in the register.

| GDPR Art. 6(1) | Use | Test |
|---|---|---|
| (a) consent | Optional processing: marketing, non-essential cookies | Freely given, specific, informed, unambiguous, as easy to withdraw as to give (Art. 4(11), 7); no bundling, no pre-ticked boxes; records kept |
| (b) contract | Strictly necessary to perform a contract with the subject or pre-contract steps | Not for ancillary marketing or analytics |
| (c) legal obligation | Tax, employment, anti-money-laundering records | Name the law |
| (d) vital interests | Life-threatening situations | Rare |
| (e) public task | Public authorities and official functions | Basis in law |
| (f) legitimate interests | Fraud prevention, network security, some direct marketing, intra-group administration | Three-part test: purpose, necessity, balancing; not for public authorities in their tasks |

Legitimate interests assessment: template in [templates.md](templates.md#legitimate-interests-assessment). Special categories need an Art. 9(2) condition on top of the Art. 6 basis; criminal-offence data needs Art. 10 authority. KVKK uses its own conditions (Art. 5 and Art. 6); map them per purpose instead of copying the GDPR basis.

Children: information society services to a child under the national age (16 by default, Member States may lower to 13) need parental consent (GDPR Art. 8).

## Phase 4: transparency and rights

- Notice at collection with every Art. 13 item (Art. 14 for data obtained elsewhere): identity and contacts, DPO, purposes and bases, legitimate interests, recipients, transfers and safeguards, retention, rights, withdrawal of consent, complaint right, whether provision is required, automated decisions. KVKK Art. 10 has its own list; keep the KVKK notice (aydınlatma) separate from any consent request.
- Rights workflow end to end: run one test request per right through intake, identity check, search, exemptions, response and audit trail. Method: [dsar-lifecycle.md](dsar-lifecycle.md); tracker: `scripts/dsr_tracker.py`.
- Automated decisions with legal or similarly significant effects (GDPR Art. 22): human intervention, the subject's view, contest route; for AI systems also run ai-governance.

## Phase 5: DPIA

Screen every new or changed high-risk processing with `scripts/dpia_generator.py`; full method in [dpia.md](dpia.md). The DPIA is done before processing starts and reviewed on change.

## Phase 6: breach readiness

This phase checks readiness only; who must be notified and by when is decided per incident with incident-reporting-obligations.

- Detection and internal escalation path to the privacy owner and the DPO.
- Risk assessment method for a breach (nature, data types, ease of identification, consequences, vulnerable subjects, volume).
- A register of all breaches, including those not notified, with facts, effects, remedial action and the reason for not notifying (GDPR Art. 33(5); KVKK breach records).
- Processor contracts require notice to the controller without undue delay.
- Communication templates: [templates.md](templates.md#breach-communication-to-data-subjects).
- A tabletop exercise within the last 12 months.

## Phase 7: transfers

Map every flow out of the regime's territory, including remote access and support from abroad. Decide the mechanism per destination and document the transfer impact assessment: [transfers.md](transfers.md).

## Phase 8: security and processors

- Art. 32: measures appropriate to the risk: pseudonymisation and encryption, confidentiality, integrity, availability and resilience, restore capability, regular testing. Pseudonymised data stays personal data; anonymised data must not allow re-identification by reasonably likely means (Recital 26).
- Code-level leads: `scripts/pii_code_scan.py` (personal data in logs, indefinite retention, disabled deletion, hard-coded secrets, tracking without consent references).
- Processors: an agreement with every Art. 28(3) item, sub-processor approval and flow-down, audits actually exercised: [dpa-clauses.md](dpa-clauses.md).
- DPO: required for public authorities, core activities of regular and systematic monitoring on a large scale, or large-scale special-category processing (GDPR Art. 37(1)); national law can add cases. Independence and resources (Art. 38), tasks (Art. 39), published contact (Art. 37(7)).

## Phase 9: findings and roadmap

Finding format: `Area | Requirement (article, paragraph) | Evidence seen | Gap | Risk to data subjects | Priority | Owner | Due`.

| Priority | Meaning | Typical examples |
|---|---|---|
| Critical | Unlawful processing or unprotected high-risk data now | No lawful basis, transfers without any mechanism, special-category data without a condition, no breach procedure |
| High | Obligation unmet with real exposure | Missing processor agreements, rights requests failing deadlines, no DPIA for high-risk processing |
| Medium | Partially met | Stale register, notice missing items, legitimate interests without assessment |
| Low | Hardening | Training refresh, documentation polish |

Roadmap: critical items first with named owners and dates; no cost estimates unless the organization supplies its own figures.

## Verification checklist

- [ ] Applicability documented per regime and entity
- [ ] Register complete for all activities (controller and processor roles); `ropa.py validate` passes
- [ ] Lawful basis per purpose; balancing tests filed for legitimate interests
- [ ] Consent granular, logged, withdrawable; records include time, notice version, scope
- [ ] Rights procedures tested end to end within the regime's deadline
- [ ] DPIAs done for every screened-in activity and reviewed after changes
- [ ] Breach procedure documented; register of all breaches kept
- [ ] Processor agreements with every required clause
- [ ] Every transfer has a mechanism and an impact assessment where required
- [ ] Security measures match the risk; tested within 12 months
- [ ] Retention periods defined and deletion automated and logged
- [ ] Notice published and updated within 12 months
- [ ] DPO or representative designated where required
- [ ] Staff trained on principles and on recognising rights requests and breaches
- [ ] Pending legal changes tracked as "not in force" in the source ledger, not applied
