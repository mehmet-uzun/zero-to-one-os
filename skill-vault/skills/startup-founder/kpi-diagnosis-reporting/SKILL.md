---
name: kpi-diagnosis-reporting
description: "Use when a business or ops KPI moved and a recurring report must say what changed, where it concentrated and what decision is needed: driver decomposition, Pareto, root-cause ranking. KPI neden düştü, haftalık yönetim raporu, sürücü analizi, metrik tanımı."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# KPI diagnosis and reporting

A KPI report is a contract with three questions: what changed, where is it concentrated, what needs a decision. Anything that serves none of them is decoration and is cut. This skill filters movement against a baseline and threshold, decomposes each move into its driver segment, ranks causes with a disciplined Pareto, and ties every recommendation to a counter-metric.

Paths below (`references/...`, `scripts/...`, `assets/...`, `templates/...`) are relative to the directory that contains this SKILL.md, not to the project being worked on; run bundled scripts with that directory as prefix, for example `python3 <this directory>/scripts/<script>.py --help`.

## When to use
- Weekly or monthly management report, ops review, KPI summary for managers.
- "Why did metric X drop", driver analysis, where is the change concentrated.
- Ranking downtime, defects, complaints or delays by cause.
- Metric definition conflicts, dashboard or alert problems.

## When not to use
- Is a difference statistically real, or sizing an experiment: use experiment-study-design or a statistical analysis workflow.
- Dashboard or chart visual design: use the visualization guidance; this skill owns the analysis and the report contract.
- Model accuracy: use ml-model-evaluation.
- Raw data cleaning at scale: use a data-profiling workflow (only the small quality gate is here).

## Requirements
None beyond Python 3.10 for the optional scripts (standard library only). The method also works in SQL or a spreadsheet. Analytics connectors are optional; with any exported data check sampling and thresholding notes.

## Steps
1. **Quality gate first.** Before any KPI: duplicated rows, missing calendar periods, impossible values (negative quantities, dates out of range), silent denominator changes. Fix what is safe, list every finding in the report footer. If the business question or data source is unclear, ask; do not name a "root cause" yet.
2. **Fix the KPI set** for the audience, 4 to 6 metrics, arranged as a hierarchy (one north star, drivers, diagnostics). Write the metric card for each (formula, numerator and denominator, inclusions, grain, source, owner). See [references/metric-definitions-troubleshooting.md](references/metric-definitions-troubleshooting.md).
3. **Compare against baselines.** This period versus previous period and versus the trailing 8-period mean, using complete and equivalent periods. Week-over-week alone fakes trends.
4. **Apply movement thresholds.** Only moves beyond agreed thresholds become findings (defaults: 5 percent for volume or revenue, 1.5 points for a rate; state them). Or use a dynamic threshold: more than 2 standard deviations from the metric's own 30-day mean.
5. **Decompose every finding.** Break the moved metric by its main dimensions (region, carrier, category, channel) and name the concentrated segment with its share of the move. A move without a driver is not a finding. Run `scripts/kpi_diagnose.py` for additive metrics. For ratios, decompose numerator and denominator separately.
6. **Rank causes** when the question is "why" with a Pareto: unit of measure, category hygiene, exposure normalization, stability across periods, one level deeper on category 1 ([references/pareto-root-cause.md](references/pareto-root-cause.md), `scripts/pareto.py`).
7. **Write findings as sentences**, one line each, at most five (keep the five largest by impact): `METRIC moved X (vs baseline) - DRIVER is the main contributor (Y, about Z% of the move) - SUGGESTED NEXT STEP`. Tag positive, negative or warning. Keep computed statements rule-based; put judgment in a separate commentary block.
8. **Attach the counter-metric** to each recommendation: which number should move, by roughly how much, when to re-measure.
9. **Assemble in fixed order** with [templates/report-skeleton.md](templates/report-skeleton.md): KPI cards, findings, decision needed, 13-period trend, attention list, data-quality footer. The same structure every period makes deltas visible. Protect privacy: aggregate or suppress small segments that could identify people.
10. **Validate before delivering.** Recompute one headline KPI directly from raw rows and match the report value; in an automated pipeline this check runs inside the pipeline.

Input formats: `kpi_diagnose.py` reads a long CSV with columns `period` (sortable text such as `2025-W14`), `value` (additive) and dimension columns, optionally `metric`; `pareto.py` reads `category`, `impact` and optionally the `--group` column and `exposure`; `merges.txt` holds `synonym=canonical` lines.

```bash
python3 scripts/kpi_diagnose.py kpi.csv --dims region,carrier --threshold-pct 5
python3 scripts/pareto.py downtime.csv --group period --merge merges.txt
```

## Verification
- The headline KPI recomputed from raw rows equals the reported number (the script does this and lists a mismatch in the footer).
- Every finding names baseline, driver segment and share of the move; no finding without a driver.
- Pareto: unit and exposure base stated, "Other" under 15 percent, merges listed, ranking checked over at least two periods.
- Every recommendation has a counter-metric and a re-measure date.
- The data-quality footer lists all issues found, or states none were found.
- Findings count is five or fewer; nothing in the report fails to serve one of the three questions.

## Pitfalls
- No baseline, or comparing a partial current period with a complete one.
- Unstated metric definitions; two formulas for the same KPI across teams.
- Reporting every wiggle: readers learn to ignore the report.
- Count versus duration versus cost silently reordering priorities; unnormalized cross-line comparisons; "Other" as the tallest bar.
- Acting on an unstable ranking from a short window; calling a ranked category the root cause without investigation.
- Infrastructure metrics green while user-perceived metrics suffer.
- Generated findings mixed with human commentary.
- Small-segment cuts that re-identify individuals.

## References
- [references/pareto-root-cause.md](references/pareto-root-cause.md)
- [references/metric-definitions-troubleshooting.md](references/metric-definitions-troubleshooting.md)
- [templates/report-skeleton.md](templates/report-skeleton.md)
- `scripts/kpi_diagnose.py`, `scripts/pareto.py`
