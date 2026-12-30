# Audit question packs: EU AI Act readiness and ISO/IEC 42001 AIMS

Used by this skill before a market launch or certification step, and by the compliance-auditor recipe for an independent mock audit. Ask each question, request the evidence named, and write every finding as Requirement / Evidence / Gap with a citation. State what was sampled and what was not.

## A. EU AI Act readiness (before placing on the EU market, after a material change, at the annual refresh)

| # | Question | Show me | Fails when |
|---|---|---|---|
| 1 | Is any use a prohibited practice (Art. 5)? | Classification memo with the Art. 5 screen per use context | No screen, or emotion recognition / biometric categorisation used without a documented context analysis |
| 2 | Is it high-risk (Art. 6(1) Annex I, Art. 6(2) Annex III)? Does an Art. 6(3) derogation hold, and is there profiling? | Classifier output; Art. 6(4) documentation and registration if a derogation is claimed | Derogation claimed with profiling present, or claimed without documentation |
| 3 | Which conformity route applies (Art. 43) and is the Annex IV pack complete? | Conformity plan; Annex IV checklist with evidence paths; standards list | Declaration of conformity signed before the assessment; Annex IV items without evidence |
| 4 | Which roles does the organization hold (Art. 3, Art. 25)? | Obligation matrix per role; value-chain analysis for rebranding, modification, change of purpose | A deployer that rebrands or substantially modifies treated as a deployer only |
| 5 | Are Art. 50 duties built into the product? | Disclosure UX, machine-readable marking, deep-fake labelling | Disclosure only in terms of service |
| 6 | Is a general-purpose model involved; is systemic risk presumed (Art. 51-55)? | Compute estimate with method; Annex XI and XII documents; copyright policy; training content summary | Compute estimate missing near the threshold; downstream information missing |

Cross-checks: every date in the matrix is verified in the ledger (date and URL); Art. 72 monitoring and Art. 73 serious-incident procedure exist and were exercised; FRIA done where Art. 27 applies; workers informed before workplace use (Art. 26(7)).

## B. ISO/IEC 42001 AIMS (before stage 1, before the annual audit cycle, when onboarding a new AI system)

| # | Question | Show me | Fails when |
|---|---|---|---|
| 1 | Does the scope (4.3) name every AI system, incl. embedded models and AI features in supplier services? | Scope statement; AI inventory; supplier list with AI features | Supplier AI or "experimental" production systems left out |
| 2 | Does the AI policy (5.2) fit the organization's purpose, frame AI objectives, commit to applicable requirements and to continual improvement? | Approved policy; alignment with other policies (A.2.3); review record (A.2.4) | Any element missing; policy is marketing text |
| 3 | Is every high or critical risk linked to at least one Annex A control, with a Statement of Applicability? | Risk register that passes `ai_risk_register_builder.py`; SoA with justified exclusions | Blocked risks; exclusions without justification |
| 4 | Was the risk assessment re-run after the last material model change (retraining, fine-tuning, architecture, new context)? | Change log next to assessment dates | Assessment older than the last material change |
| 5 | Is there a clause 9.2 plan with independent auditors? | `aims_audit_scheduler.py --strict` output; audit reports; finding tracker | Unassigned quarters; auditors auditing own work |
| 6 | Is the AIMS integrated with the existing ISMS or QMS? | One corrective-action loop with AI categories; shared document control; management review inputs | Parallel AI-only processes duplicating existing ones |

## Finding classification

- Major: a requirement is not addressed at all, or a systemic failure is evident across samples.
- Minor: a requirement is addressed but an instance fails, with no systemic pattern.
- Observation: conforming today, with a risk or improvement opportunity.

## Output template

```markdown
# <AI Act readiness | AIMS audit>: <system or scope>
Date: YYYY-MM-DD   Auditor: <role, independent of the scope: yes/no>
Sampled: <documents, records, systems>   Not sampled: <...>

## Findings
| # | Requirement (cite) | Evidence seen | Gap | Class (Major/Minor/Observation) |

## Decision
READY | GAPS IDENTIFIED | NOT READY | PROHIBITED (AI Act only)

## Top 3 actions
| Action | Owner | Due | Closes finding # |

## Legal review required
<items that need a lawyer's decision: Art. 5 boundary, Art. 6(3) derogation, substantial modification, GPAI status, open-source exemption, amended dates>
```
