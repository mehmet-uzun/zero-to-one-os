# Output artefacts and templates

Every engagement produces some of these files. Keep them under document control (ISO/IEC 42001 clause 7.5) and date every version.

| File | Content | Feeds |
|---|---|---|
| `classification-memo.md` | Tier, citation, rationale, transparency duties, GPAI status, legal-review items | AI Act Art. 6(4) documentation |
| `obligation-matrix.md` | Tracker output per role, with ledger verification status | Compliance plan |
| `conformity-plan.md` | Route, Annex IV checklist with status and evidence paths | Technical documentation |
| `ai-risk-register.json` | Register that passed the Annex A gate | Clause 6.1, Statement of Applicability |
| `impact-assessment.md` | Individuals, groups, society; FRIA content where Art. 27 applies | A.5, Art. 27 |
| `bias-audit-results.json` | `fairness_metrics.py --output json` plus metric choice rationale | Art. 10, A.6.2.4 |
| `model-card.md` | Template below | Annex IV points 1-3, A.6.2.7 |
| `monitoring-plan.md` | Template below | Art. 72, A.6.2.6, clause 9.1 |
| `assessment-report.md` | Template below | Management review |

## Assessment report

```markdown
# AI governance assessment: <system>
Date: YYYY-MM-DD   Assessor: <role>   Version: <n>

## Bottom line
<one sentence: tier + the most significant open obligation or gap>

## Decision being made
classify | conformity route | obligation scope | AIMS gap closure | bias review | annual refresh

## Classification
Tier: <prohibited | high_risk | limited_risk | minimal_risk>   Citation: <Art. + paragraph + Annex point>
Transparency duties: <Art. 50 paragraphs or none>   GPAI: <no | yes, systemic risk presumed yes/no>

## Evidence
<article and clause references, tool outputs with file paths; no adjectives without a source>

## Obligations and dates
<matrix rows; every date marked verified (date, URL) or NOT VERIFIED>

## Gaps and actions
| # | Gap | Requirement (cite) | Owner | Due | Evidence of closure |

## Verdict
READY | GAPS IDENTIFIED | NOT READY | PROHIBITED

## Legal review required
<Art. 5 boundaries, Art. 6(3) derogation, substantial modification, GPAI status, open-source exemption, amended dates>
```

## Model card

```markdown
# Model card: <model or system> <version>
- Owner and contact; date; status (development | production | retired)
- Intended use and users; out-of-scope uses
- Architecture and method; pre-trained or third-party components and their versions
- Training, validation and test data: sources, provenance, collection period, labelling, known gaps per group
- Evaluation: metrics, thresholds, results overall and per group and intersection; test dates and sign-off
- Fairness: metrics chosen and why; results; open signals and actions
- Limitations and known failure modes; foreseeable misuse
- Human oversight: who can override or stop, with what information
- Monitoring: metrics, thresholds, escalation owner (link to the monitoring plan)
- Change log: retraining, fine-tuning, threshold changes, with dates
```

## Monitoring plan

```markdown
# Monitoring plan: <system>
| Metric | Definition | Threshold | Frequency | Data source | Owner | Escalation when breached |
|---|---|---|---|---|---|---|
| Accuracy (overall / per group) | | | | | | |
| Drift (input, prediction, concept) | | | | | | |
| Fairness (selected metric per group) | | | | | | |
| Complaints and appeals per group | | | | | | |
| Serious incidents (AI Act Art. 3(49)) | | report per Art. 73 | on event | | | incident-reporting-obligations |
Review cadence: <monthly records, quarterly review, management review input>
Re-assessment triggers: retraining, new data source, new user group or context, threshold breach, serious incident, legal change
```

## Bias audit JSON shape

`fairness_metrics.py --output json` returns: `reference_group`, `alpha`, `min_group_size`, `groups.<name>.{n, selected, selection_rate, tpr, fpr, ppv, expected_calibration_error, small_sample}`, `four_fifths.<name>.{impact_ratio, test, p_value, verdict}`, `demographic_parity_difference`, `equal_opportunity_difference`, `equalized_odds_difference`, `max_calibration_error_gap`, `adverse_impact_signals`. Add a `metric_choice` field by hand with the reason for the chosen metrics.
