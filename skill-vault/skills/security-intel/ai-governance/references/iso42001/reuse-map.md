# Evidence reuse map: existing systems, ISO/IEC 42001 and the EU AI Act

Use this when an organization already runs an ISMS (ISO/IEC 27001), a QMS (ISO 9001 or ISO 13485) or a GDPR programme. Extend the existing artefact with an AI overlay; build net-new only where nothing covers the requirement. Mapping strength is a judgment: verify each pairing against both texts before citing it.

## Existing management system -> AIMS

| Existing artefact | Extend for the AIMS by adding |
|---|---|
| ISMS scope statement | Every AI system, embedded model and supplier AI feature (4.3) |
| Information security policy | Not sufficient alone: the AI policy (5.2, A.2.2) needs its own content; align it (A.2.3) |
| Asset inventory (27001 A.5.9) | Data, tooling, compute and people resources for AI (A.4.2-A.4.6) |
| Risk register and method | AI risk sources, AI risk criteria, Annex A mapping, Statement of Applicability (6.1) |
| Document control | Model cards, datasheets, impact assessments, test reports (7.5) |
| Internal audit programme | AIMS clauses and selected Annex A controls in the rotation (9.2) |
| Management review | Inputs: risk register changes, incidents, drift events, fairness metrics, objectives (9.3) |
| Corrective action (CAPA) | AI root-cause categories in the same loop (10.2); see capa-nonconformance |
| Supplier management (27001 A.5.19-A.5.22) | AI clauses: training-data use, model change and drift notice, sub-processors, exit and deletion (A.10.3) |
| Incident management (27001 A.5.24-A.5.28, A.6.8) | AI incidents: harmful output, bias surfaced, drift beyond threshold, misuse (A.8.4) |
| Logging (27001 A.8.15) | Event logs for AI decisions (A.6.2.8) |
| Change management (27001 A.8.32) | Retraining, fine-tuning and deployment gates (A.6.2.5) |
| Design controls (13485 7.3) | Lifecycle controls A.6.1.2-A.6.2.4 |
| Risk management (ISO 14971) | AI failure modes in the hazard analysis; feeds 6.1 |
| Post-market surveillance (13485) | Operation and monitoring (A.6.2.6), clause 9.1 |
| GDPR DPIA | Input to the AI impact assessment (A.5); the AI scope is wider (groups, society) |
| GDPR records of processing | Data provenance and lawful basis evidence for A.7.5 |

Net-new in most programmes: AI policy content, impact assessments (A.5), lifecycle procedure with retirement, verification and validation with acceptance criteria (A.6.2.4), data quality and provenance records (A.7), monitoring thresholds, model cards.

## EU AI Act article -> ISO/IEC 42001 evidence

| AI Act requirement | ISO/IEC 42001 evidence | Gap usually left |
|---|---|---|
| Art. 9 risk management | 6.1.2, 6.1.3, 8.2, 8.3; ISO/IEC 23894 method | Testing against defined metrics and thresholds, iterative over the lifecycle |
| Art. 10 data governance | A.7.2-A.7.6, A.4.3 | Bias examination; special-category processing under Art. 10(5) |
| Art. 11 + Annex IV | A.6.2.7, 7.5 | The nine Annex IV points in the regulation's own structure |
| Art. 12 logging | A.6.2.8; 27001 A.8.15 | Logging capability built into the system, not only in operations |
| Art. 13 instructions for use | A.8.2, A.9.4 | Content list in Art. 13(3) |
| Art. 14 human oversight | A.9.2, A.6.2.6 | Design for the oversight capabilities in Art. 14(4): understand limits, automation bias, interpret, override, stop |
| Art. 15 accuracy, robustness, cybersecurity | A.6.2.4; 27001 controls | Declared accuracy metrics; AI-specific attacks (poisoning, adversarial examples, model flaws) |
| Art. 17 QMS | Whole AIMS, see the next table | Conformity assessment strategy and modification management |
| Art. 26 deployer duties | A.9.2-A.9.4 | Worker information, log retention, informing affected persons |
| Art. 27 FRIA | A.5.2-A.5.5; ISO/IEC 42005 | Notification of results to the authority |
| Art. 50 transparency | A.8.2 (framing only) | Disclosure and marking built into the product |
| Art. 72 post-market monitoring | A.6.2.6, 9.1 | Monitoring plan as part of Annex IV |
| Art. 73 serious incidents | A.8.4, A.8.3; 27001 A.5.24-A.5.28 | The Art. 3(49) definition and the Art. 73 clock |

## Art. 17(1) QMS items -> ISO/IEC 42001

| Art. 17(1) | Content | ISO/IEC 42001 |
|---|---|---|
| (a) | Regulatory compliance strategy incl. conformity assessment and modification management | 5.2, 6.1.3, 6.3 |
| (b) | Design, design control and verification | A.6.1.3, A.6.2.2, A.6.2.3 |
| (c) | Development, quality control and quality assurance | A.6.1.3, A.6.2.3 |
| (d) | Examination, test and validation before, during and after development | A.6.2.4 |
| (e) | Technical specifications and standards applied | A.6.2.2, 7.5 |
| (f) | Data management systems and procedures | A.7.2-A.7.6 |
| (g) | Risk management system (Art. 9) | 6.1.2, 6.1.3, 8.2, 8.3 |
| (h) | Post-market monitoring (Art. 72) | A.6.2.6, 9.1 |
| (i) | Serious incident reporting (Art. 73) | A.8.4 |
| (j) | Communication with authorities, notified bodies, operators, customers | 7.4, A.8.3, A.8.5, A.10.2-A.10.4 |
| (k) | Record-keeping | 7.5, A.6.2.8 |
| (l) | Resource management incl. security of supply | 7.1, A.4.2-A.4.6 |
| (m) | Accountability framework | 5.3, A.3.2 |

ISO/IEC 42001 certification does not create a presumption of conformity with the AI Act unless the relevant standard is cited as harmonised (Art. 40); treat it as supporting evidence.

## Voluntary AI risk framework crosswalk

| Function | ISO/IEC 42001 | AI Act |
|---|---|---|
| Govern | 5.1-5.3, A.2, A.3 | Art. 16-17, 26 |
| Map | 4.1-4.3, 6.1, A.5 | Art. 9 (identification), Art. 10 |
| Measure | 9.1, A.6.2.4 | Art. 9 (evaluation), Art. 15 |
| Manage | 6.1.3, 8.3, 10.2 | Art. 9 (treatment), Art. 20, Art. 26(5) |

For generative and agentic systems add the generative-AI risk categories (confabulation, information integrity, information security, harmful bias and homogenization, value-chain and component integration) to the risk sources; see `../fairness-and-agentic-risks.md`.
