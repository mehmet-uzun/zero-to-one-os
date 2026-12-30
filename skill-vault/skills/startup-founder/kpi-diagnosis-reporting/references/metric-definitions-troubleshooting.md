# Metric definitions, dashboards and recurring problems

## KPI set and hierarchy
Keep the report KPI set to 4 to 6. Build a hierarchy: one north-star metric, a few drivers beneath it, diagnostics beneath those. A metric without an owner or a decision attached is a vanity metric.

## Metric card (write once, show on the report)
Name, exact formula, numerator and denominator, inclusions and exclusions (cancelled orders, excluded lines), time grain, source table, owner, refresh time. Pair every service-level or on-time figure with its definition footnote. A silent denominator change between periods is a finding by itself.

## Problems and fixes
- **Two numbers for the same KPI (for example recurring revenue differs from finance).** Usually inconsistent treatment of plan intervals. Pick one formula and print it on the card: normalize to the same period (yearly amount / 12, quarterly / 3, monthly as is).
- **Dashboard is green but users complain.** It tracks infrastructure (uptime, error rate, queue depth) not what users perceive. Add p95 page load, task completion rate, support ticket volume beside it.
- **Cohort chart is flat.** Cohorts are probably too fine (day instead of month); truncate the cohort key to the grain that gives enough members.
- **Live dashboard slows the production database.** Write pre-aggregated snapshots to a summary table on a schedule (every few minutes) and read from that.
- **Alerts fire constantly and are ignored.** Replace static thresholds by a dynamic one against the metric's own history: alert when the value is more than 2 standard deviations from the rolling 30-day mean.
- **Totals do not match detail.** In analytics exports check sampling, thresholding and quota warnings; a collapsed "(other)" row means detail rows may not sum to the total. Compare complete, equivalent periods (full weeks against full weeks, not a partial current week) and show absolute values with deltas.
- **Week-over-week only.** One unusual prior week fakes a trend; always add the trailing 8-period baseline.

## Privacy and honesty
Small segment cuts can re-identify individuals: aggregate or suppress them (for example hide cells under a minimum count and say so). Respect access restrictions; never bypass them to satisfy an ad hoc request. Document sources, transformations and retention so the report is auditable. Do not state a "statistically significant" difference or a "root cause" while the business question or data source is unclear; if a significance test is needed, use the statistical analysis workflow.

## Narrative
Lead with what happened, then where, then the decision needed. Three points, three comparisons at most. Keep computed statements rule-based and auditable; put human judgment in a separate commentary block. Charts are optional and delegated to the visualization guidance; the table of numbers is mandatory.
