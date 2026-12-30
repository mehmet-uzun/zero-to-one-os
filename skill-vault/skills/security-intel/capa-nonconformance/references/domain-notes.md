# Domain notes: where corrective action requirements sit

The CAPA method is the same across management systems; the citations, reporting
interfaces and approval roles differ. Cite current clause numbers and check the
authorized edition.

| Domain | Corrective action anchors | Interfaces to keep explicit |
|---|---|---|
| Medical device QMS (ISO 13485) | 8.3 nonconforming product, 8.5.2 corrective action, 8.5.3 preventive action; 8.4 data analysis feeds it | Complaints 8.2.2, regulatory reporting 8.2.3, risk management file (ISO 14971), design change 7.3.9 |
| FDA QMSR | ISO 13485 clauses as incorporated by 21 CFR 820.10; records under 820.35 | Part 803 reporting, Part 806 corrections and removals; legacy 820.90 and 820.100 numbers are historical only |
| EU MDR | Article 10(9) QMS including corrective and preventive action; PMS-driven action under Article 83 | Vigilance Articles 87-92, field safety corrective actions |
| Information security (ISO/IEC 27001) | Clause 10.2 nonconformity and corrective action, 10.1 continual improvement | Incident management A.5.24-A.5.28, risk treatment 6.1.3 |
| AI management (ISO/IEC 42001) | Clause 10.2 nonconformity and corrective action | AI incidents, impact assessments (`ai-governance`) |
| Privacy | Accountability and security of processing (GDPR Articles 5(2), 24, 32); breach documentation Article 33(5) | Notification decisions (`incident-reporting-obligations`), DPIA updates (`privacy-compliance`) |
| SOC 2 | CC4.2 deficiency evaluation and communication; CC7.4-CC7.5 incident response and recovery | Exception log during the observation period |
| Laboratories (ISO/IEC 17025, ISO 15189) | Nonconforming work, corrective actions, improvement | Recall or amendment of reported results, customer notification, unsatisfactory proficiency testing or EQA |
| Automotive (IATF 16949) | Problem solving and error-proofing requirements in the corrective action clauses | 8D reports expected by many customers; customer notification for nonconformance disposition |
| Aerospace (AS9100) | Nonconforming output and corrective action clauses | Customer approval for use-as-is or repair dispositions; counterfeit-part prevention |

## Finding severity to CAPA depth

| Finding | CAPA | Root cause depth | Verification |
|---|---|---|---|
| Major | Required | Full analysis (fishbone, 5 Whys or fault tree), systemic extent | At the next audit or within about six months |
| Minor | Correction required; CAPA when repeated or risky | Immediate cause at least | At the next scheduled audit |
| Observation | Optional | Not required | Noted at the next audit |

For CAPAs that come from an audit finding, copy the finding's **Requirement**,
**Evidence** and **Gap** into the CAPA record (`source_finding`) so the closure can
be checked against what the auditor saw. Organizational default response targets
(for example root cause within about 30 days and implementation within about 90
days for a Major) belong in the procedure; certification bodies and regulators set
their own deadlines for their findings.

## Supplier-caused nonconformities

Issue a supplier corrective action request with the requirement, data, quantity,
impact and expected response format and dates. Escalation of a supplier's overall
performance (watch status, controlled shipping, new source, removal) is a vendor
decision: route it to `vendor-risk-review`.
