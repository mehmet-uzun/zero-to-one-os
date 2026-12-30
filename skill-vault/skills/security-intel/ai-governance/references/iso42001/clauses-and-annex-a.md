# ISO/IEC 42001:2023: clauses 4-10 and Annex A

Audit-evidence view of the AI management system (AIMS) standard. Titles are paraphrased; the normative text is in the licensed standard, so check wording there before quoting it in a finding. Companion tools: `scripts/aims_gap_analyzer.py` (clauses), `scripts/ai_risk_register_builder.py` (Annex A gate), `scripts/aims_audit_scheduler.py` (clause 9.2).

## Contents

- [How the standard is built](#how-the-standard-is-built)
- [Clauses 4-10: evidence and common gaps](#clauses-4-10-evidence-and-common-gaps)
- [Annex A: 38 reference controls](#annex-a-38-reference-controls)
- [Risk register rules](#risk-register-rules)
- [Internal audit programme (9.2)](#internal-audit-programme-92)
- [Rollout sequence](#rollout-sequence)

## How the standard is built

- Clauses 4-10 follow the harmonized management-system structure shared with ISO 9001, ISO/IEC 27001 and ISO 13485, so document control, internal audit, management review and corrective action can be extended rather than rebuilt.
- Annex A (normative) lists reference controls in nine objectives (A.2-A.10). Unlike a fixed checklist, controls are selected through risk treatment; clause 6.1.3 requires comparing the chosen controls with Annex A and producing a Statement of Applicability that justifies inclusions and exclusions.
- Annex B gives implementation guidance per control; Annex C lists AI objectives and risk sources; Annex D covers use across domains.
- ISO/IEC 23894 supplies the AI risk management method; ISO/IEC 42005 covers AI system impact assessment; ISO/IEC 22989 the vocabulary.

## Clauses 4-10: evidence and common gaps

| Clause | Evidence the auditor asks for | Common gap |
|---|---|---|
| 4.1 Context | Issues analysis naming the organization's AI roles and applicable AI law | Regulatory landscape treated as static |
| 4.2 Interested parties | List incl. people affected by outputs who never use the system | Affected populations missing |
| 4.3 Scope | Every AI system incl. embedded models and AI features in supplier services; justified exclusions | Supplier AI features and "experimental" production systems excluded |
| 4.4 AIMS | Process map linked to existing ISMS or QMS | Parallel management system |
| 5.1 Leadership | Direction, resources, review records | Commitment only on paper |
| 5.2 AI policy | Fits the purpose, frames AI objectives, commits to applicable requirements and to continual improvement | Ethics slogans with no checkable commitment |
| 5.3 Roles | Named AIMS owner, RACI for AI roles | "Security covers AI" without assignment |
| 6.1.1-6.1.2 Risk criteria and assessment | Criteria for acceptable risk; register across data, model, deployment, retirement | Only deployment risks |
| 6.1.3 Treatment | Treatment plan linked to controls; Statement of Applicability | Generic treatments without implementation |
| 6.1.4 Impact assessment | Method for consequences to individuals, groups, society | Confused with the risk assessment |
| 6.2 Objectives | Measurable objectives with owners | "Ethical AI" with no target |
| 6.3 Changes | Planned AIMS changes | Ad hoc changes |
| 7.1-7.3 Resources, competence, awareness | Compute and tooling as AIMS resources; competence per AI role; training records | Competence undefined for ML roles |
| 7.4 Communication | Rules incl. AI incident communication | No external incident path |
| 7.5 Documented information | Model cards, assessments under document control | Model cards editable without approval |
| 8.1 Operation | Criteria per lifecycle phase and phase transitions incl. retirement | No retirement procedure |
| 8.2-8.4 Operational assessments | Risk and impact assessments re-run at intervals and after significant change | One-off launch artefacts |
| 9.1 Monitoring | Metrics with thresholds and escalation (performance, drift, fairness) | Drift tracked in code, no threshold or owner |
| 9.2 Internal audit | Programme, independent auditors, findings tracked | Auditors audit their own work |
| 9.3 Management review | AI inputs: risk register changes, incidents, drift, objectives | AI inputs absent |
| 10.1-10.2 Improvement, corrective action | One corrective-action loop shared with other systems, AI root-cause categories (data quality, drift, prompt injection) | Separate AI CAPA loop |

## Annex A: 38 reference controls

| Objective | Controls |
|---|---|
| A.2 Policies related to AI | A.2.2 AI policy; A.2.3 alignment with other organizational policies; A.2.4 review of the AI policy |
| A.3 Internal organization | A.3.2 AI roles and responsibilities; A.3.3 reporting of concerns |
| A.4 Resources for AI systems | A.4.2 resource documentation; A.4.3 data resources; A.4.4 tooling resources; A.4.5 system and computing resources; A.4.6 human resources |
| A.5 Assessing impacts | A.5.2 impact assessment process; A.5.3 documentation of impact assessments; A.5.4 impact on individuals or groups; A.5.5 societal impacts |
| A.6 AI system life cycle | A.6.1.2 objectives for responsible development; A.6.1.3 processes for responsible design and development; A.6.2.2 requirements and specification; A.6.2.3 documentation of design and development; A.6.2.4 verification and validation; A.6.2.5 deployment; A.6.2.6 operation and monitoring; A.6.2.7 technical documentation; A.6.2.8 recording of event logs |
| A.7 Data for AI systems | A.7.2 data for development and enhancement; A.7.3 acquisition of data; A.7.4 quality of data; A.7.5 data provenance; A.7.6 data preparation |
| A.8 Information for interested parties | A.8.2 system documentation and information for users; A.8.3 external reporting; A.8.4 communication of incidents; A.8.5 information for interested parties |
| A.9 Use of AI systems | A.9.2 processes for responsible use; A.9.3 objectives for responsible use; A.9.4 intended use |
| A.10 Third-party and customer relationships | A.10.2 allocating responsibilities; A.10.3 suppliers; A.10.4 customers |

Audit evidence rule for every selected control: a documented procedure, records showing it ran, and evidence that management reviewed those records. Missing any one of the three means partial implementation.

## Risk register rules

- One register for the AIMS, same severity matrix and acceptance workflow as the existing ISMS register; AI risks tagged distinctly.
- Each risk: source, event, consequence, likelihood and impact (1-5), owner, controls, treatment option, residual verdict, acceptance (who and when).
- Gate: a high or critical risk without at least one valid Annex A control does not pass (`ai_risk_register_builder.py` exits 1).
- Re-run the assessment after every material model change: retraining on new data, fine-tuning, architecture change, new deployment context or user group. A register untouched since the last material change is a finding.
- Retaining a critical risk needs a named management sign-off with date.

## Internal audit programme (9.2)

- Every clause each year; every applicable Annex A control at least once per three-year certification cycle; follow-up of open findings in the first quarter.
- Independence: nobody audits a clause or control they own. If no internal auditor is independent of a scope, use an external auditor or an auditor from another unit; never assign the least-conflicted owner.
- Coordinate with the ISMS or QMS programme so a shared process is audited once with an AI overlay.

## Rollout sequence

| Period | Focus |
|---|---|
| Quarter 1 | Policy, scope incl. supplier AI, roles, context |
| Quarter 2 | Risk and impact method, register, treatment plan, Statement of Applicability, objectives |
| Quarter 3 | Lifecycle procedure incl. retirement, data controls, monitoring thresholds, supplier clauses |
| Quarter 4 | Internal audit, management review with AI inputs, shared corrective-action loop, stage 1 readiness |
| Year 2 | Records that procedures run: monitoring records, periodic impact reviews, supplier reviews, surveillance audit |
| Year 3 | Measured improvement, register refresh for new systems and law, recertification preparation |

Without any prior management system, start from ISO/IEC 27001 machinery or a voluntary AI risk framework, then add the AIMS formality; building the AIMS alone recreates document control, audit and review processes.
