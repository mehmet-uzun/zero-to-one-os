# Hypotheses, rival explanations and preregistration

How to turn an observation into candidate explanations, discriminating predictions and a locked plan before any data are collected. A hypothesis is a proposal to be challenged, not a finding. Seven local validators (standard library only) check the structure of the plan; they never judge scientific merit and never rank candidates.

## Contents
- Boundaries
- Keep the objects distinct
- Workflow
- Rival classes and claim types
- Predictions, falsifiers and controls
- Operationalization checklist
- Design record, multiplicity, missing data
- Preregistration, HARKing, deviations
- Local validators
- Human review states

## Boundaries

Before using unpublished, sensitive, personal, proprietary or controlled material: confirm authorization, keep it local unless an accountable human approves a named destination, minimize inputs, and stop at the ethics, animal, biosafety, dual-use, privacy or regulatory gate. When applicability is unclear, mark the gate `undetermined`, stop operational planning and route to the qualified local authority (IRB or REC, IACUC, biosafety committee, data-governance owner).

Never:
- present a hypothesis, mechanism or apparent pattern as established evidence;
- claim novelty because a quick search found nothing; write "not located within the documented search boundary";
- infer causation from association, temporal order, predictive accuracy or model output;
- give patient-specific clinical advice or operational detail for hazardous agents;
- fabricate sources, identifiers, search coverage, approvals or a preregistration;
- auto-score, rank, select, accept or reject hypotheses.

## Keep the objects distinct

| Object | Meaning |
|---|---|
| Observation | What was measured or reported, with provenance and uncertainty |
| Research question | The answerable question that fixes scope |
| Hypothesis | Candidate explanatory or relational proposition; status stays `candidate` |
| Mechanism | Proposed process linking conditions to outcome |
| Causal estimand | Precisely defined causal contrast: population, exposure, comparator, outcome, horizon, summary, intercurrent events |
| Prediction | Observable implication derived before the result is checked |
| Alternative explanation | Rival account that could produce the same observation |
| Null hypothesis | Specified no-effect model used by an analysis; failing to reject it is not equivalence |
| Negative control | Control through which the target mechanism cannot operate but shared bias paths remain; for observational negative-control outcomes justify that the exposure cannot reach the control outcome by another pathway, since a non-null control may reflect an invalid control rather than quantify bias |
| Operationalization | How a construct becomes a variable, instrument or intervention |
| Analysis plan | Prespecified transformations, models, contrasts, uncertainty, decision rules |
| Evidence | Sources that bear on a claim, never the claim itself |

A mechanistic story is not a prediction; a prediction is not evidence; rejecting one null does not prove a mechanism; supporting one candidate does not eliminate unconsidered rivals.

## Workflow

1. **Scope and safety gate.** Accountable owner, intended use, data sensitivity, affected parties, required reviews, blocks.
2. **Freeze the observation** before interpretation: source, population and period, unit of observation and of analysis, missingness, exclusions, preprocessing, and whether the pattern was expected, exploratory or selected after viewing results. Use "observed" or "associated", not causal verbs.
3. **Frame the question.** PICO or PICOT for intervention effects, PECO for exposures, index test and reference standard for diagnostic accuracy, factor and outcome and time for prognosis, a construct-context-outcome frame otherwise. FINER (feasible, interesting, novel, ethical, relevant) is a refinement mnemonic, not a score; novelty stays unresolved until a documented search and expert review support it.
4. **Dated evidence boundary.** Record search date, indexes, queries, filters, screening limits, languages, supporting and challenging sources. Prefer primary research and systematic reviews for orientation. A search establishes what was searched, not absence.
5. **Generate rivals before choosing tests.** Draw the initial rival set independently before any AI-assisted expansion, to avoid anchoring.
6. **Declare claim type and estimand** per target.
7. **Derive discriminating predictions** and controls.
8. **Operationalize and validate measurement.**
9. **Match design and analysis to the claim** (see the design record below, and the design references).
10. **Lock the plan** with a timestamp before the target outcome is accessed.
11. **Plan replication.** Reproducibility: same data and code give the same result. Replicability: new data, same question. Preserve code, versions, seeds and a decision log; update candidate status when null or contrary evidence arrives.
12. **Human accountability.** A person verifies every citation and source-to-claim link, measurement validity, causal assumptions, statistics, ethics and safety status, and any AI-assisted text or idea.

## Rival classes and claim types

Rival explanations to generate from genuinely different classes when plausible: the proposed mechanism; measurement or processing artifact; confounding or common cause; selection or attrition; collider conditioning; reverse causation; temporal or contextual boundary conditions; stochastic variation; a competing mechanism at another scale. Rivals can coexist; always keep an "unknown or mixed explanation" path. Failed alternatives do not make the survivor true.

Classify every target as descriptive, associational, predictive, causal or mechanistic. A model can predict well without identifying a causal effect; a randomized effect does not establish the mechanism.

For a causal target define before analysis: target population, intervention and comparator, outcome and horizon, population summary (mean difference, risk ratio, survival summary), treatment versions, intercurrent-event strategy, and identification assumptions or the target-trial analogue. The estimand exists before the estimator. Never write "controlled for confounding" as if adjustment proves exchangeability; more covariates are not automatically better (mediators and colliders bias). Bias pathways to assess separately: confounding, selection (sampling, attrition, complete-case restriction), collider conditioning, reverse causation, measurement.

Claim language:
- associational: "was associated with", "co-varied with", "predicted in the evaluated dataset";
- causal verbs only with an explicit estimand, identification logic, visible assumptions and sensitivity analysis; for observational work prefer "estimated causal effect under the stated assumptions";
- mechanistic: separate direct evidence for steps, mediation, perturbation or rescue, temporal order, and mere plausibility.

Avoid: "proved" or "disproved" for ordinary empirical results, "no effect" from a non-significant result, "the mechanism" when several remain plausible.

## Predictions, falsifiers and controls

For every candidate state: conditions and boundary conditions; the observable and its measurement; the expected pattern with uncertainty; a result incompatible with the candidate under declared assumptions; the expected pattern under at least one rival; the indeterminate outcome and what it would teach. If magnitude is unknown, prespecify direction, the smallest effect of interest, a precision target or a justified range; do not invent numbers.

A null result can be uninformative (low precision, failed manipulation, insensitive measurement, missingness, failed assumption); record these before calling a result falsifying.

Controls:
- **positive:** known to produce a response; shows the system can detect an effect;
- **procedural (vehicle, sham):** same handling and delivery without the active component;
- **negative:** target mechanism cannot operate but bias paths are shared; state why, the expected result, what control failure implies, and other reasons for a non-null control. It detects some biases under assumptions; it does not prove their absence;
- **null comparator:** untreated baseline; not equivalent to a negative control.

## Operationalization checklist

Per construct: variable role and operational definition; population, unit, timing and conditions; instrument and calibration, quality control, masking; reliability or repeatability; validity evidence in the target context; missingness, detection limits, transformations and cut points with reasons; comparability across groups, sites or devices; foreseeable measurement bias; whether the measurement can itself be affected by exposure, outcome or selection. A convenient proxy is not the construct. Technical replicates do not replace independent experimental units.

## Design record, multiplicity, missing data

Core design record: system and target population; experimental unit versus analysis unit; sampling frame; interventions and comparator versions; allocation, randomization, concealment, masking; outcomes, timing, instruments; controls; inclusion, exclusion, attrition and stopping rules; sample-size or precision rationale (power.md; no universal minima); analysis IDs and estimands; gates; replication plan. For randomized intervention protocols use the current SPIRIT guideline and report with CONSORT; they improve completeness but do not certify design quality or ethics.

Multiplicity inventory: hypotheses, outcomes and timepoints, subgroups and interactions, model specifications and transformations, interim looks, repeated cohorts. Prespecify family-wise or false-discovery control, hierarchical gatekeeping, multilevel estimation, or label the analysis exploratory. Never report only favorable analyses.

Missing data: define missingness by variable, time and group, reasons, primary handling, assumptions and sensitivity analyses. Complete-case analysis is not automatically unbiased.

Exploratory versus confirmatory: exploration is valuable; the integrity failure is presenting it as prespecified. Do not call exploratory work "post hoc confirmation"; test its output on independent or held-out data.

## Preregistration, HARKing, deviations

Register before the relevant data are collected or analyzed: administrative record; observation, question, candidates, rivals, estimands; predictions, falsifiers, nulls, controls; population, units, allocation, masking, outcomes, stopping rule, sample-size rationale; analysis populations, exclusions, transformations, models, uncertainty, multiplicity, missing data, sensitivity analyses, interpretation rules; data and code plan; AI use. State prior access honestly: no data yet, data collected but outcomes unseen, analyst blinded, summaries viewed, existing dataset reused. For an existing dataset record exactly what each analyst already saw (raw outcomes, summary statistics, prior exploratory results): a later registration cannot make those observations prospective. Name the untouched holdout or new replication that will test data-informed predictions, and keep the original exploratory analysis identified.

HARKing (presenting a post hoc hypothesis as a priori) is prevented by dated versions, separating planned from unplanned analyses, reporting every prespecified outcome, recording when each candidate was generated, and never rewriting a surprise as a prediction.

A preregistration is a plan, not a prison. For each material deviation record date, affected IDs, original plan, change, reason, decider, whether the result was already known, likely effect on bias, and keep reporting the original analysis. Append amendments; never silently replace the registration. A Registered Report adds journal review before results (stage 1 protocol, in-principle acceptance, stage 2 adherence review); check the journal policy. Open sharing never overrides consent, privacy, community governance, intellectual property or biosecurity limits.

## Local validators

Standard library only (Python 3.11+), local, deterministic, no network. Inputs are capped (2 MiB, 1,000 CSV rows), URL-like paths, symlinks, duplicate JSON keys and wrong suffixes are rejected, outputs are written only to an explicit path and never overwrite without `--force`. Exit code 0 valid, 1 completed with errors, 2 malformed or unsafe input. Run from `scripts/`; the starting files are in `templates/`.

| Task | Template | Command |
|---|---|---|
| Hypothesis record schema (all statuses must be `candidate`; cross-links among candidate, prediction, rival, measurement, analysis, control and source IDs) | `hypothesis_record_template.json` | `python3 validate_hypothesis_schema.py record.json` |
| Measurement checklist | `operationalization_template.json` | `python3 check_operationalization.py checklist.json` |
| Prediction and rival matrix (exact header, semicolon-separated ID lists) | `prediction_rival_matrix_template.csv` | `python3 validate_prediction_matrix.py matrix.csv --record record.json` |
| Falsification and negative controls | `falsification_controls_template.json` | `python3 check_falsification_controls.py controls.json --record record.json` |
| Evidence ledger and search boundary | `evidence_ledger_template.csv`, `search_boundary_template.json` | `python3 audit_evidence_ledger.py ledger.csv boundary.json --record record.json` |
| Causal language lint (lexical; false positives and negatives exist) | annotated Markdown | `python3 lint_causal_claims.py draft.md` |
| Preregistration scaffold (refuses unresolved gates; unregistered draft only) | `preregistration_scaffold_template.md` | `python3 generate_preregistration_scaffold.py record.json -o prereg.md` |

Claim annotations for the linter, one claim per line:

```
[claim:associational] Exposure X was associated with outcome Y in the observed cohort.
[claim:causal][estimand:E1][identification:observational_assumption_dependent][confounding:unresolved][selection:assessed][collider:assessed][reverse-causation:assessed] Under the stated assumptions, ...
```

Identification values: `randomized`, `quasi_experimental`, `observational_assumption_dependent`, `mechanistic_experiment`, `other_assumption_dependent`. Risk values: `assessed`, `unresolved`, `not_applicable` ("assessed" means a human evaluation exists, not that the risk is absent).

Suggested order: schema, operationalization, prediction matrix, falsification controls, evidence audit, claim lint, scaffold. A passing run says the declarations are consistent, not that anything is true, novel, ethical, safe or feasible.

## Human review states

Review criteria are not summed or weighted: feasibility, interest and relevance, novelty (a separate evidence claim), ethics, clarity, testability, falsifiability, discriminability, mechanistic adequacy, boundary conditions, assumption transparency (scientific, measurement, identification, statistical, implementation), evidence alignment (direct versus indirect, include challenging and null sources), uncertainty. End review with one workflow state: `revise_before_test`, `ready_for_preregistration_review`, `blocked_by_safety_or_ethics_gate`, `blocked_by_measurement_or_feasibility`, `retain_as_exploratory_candidate`, `requires_specialist_review`. These are workflow states, not truth judgments.
