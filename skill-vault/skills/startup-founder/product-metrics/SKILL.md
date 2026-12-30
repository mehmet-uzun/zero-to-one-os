---
name: product-metrics
description: "Define product KPIs and north star tied to a ship-iterate-kill decision; retention, cohort, funnel, feature experiment readout, PMF. TR: ürün metriği, kuzey yıldızı, tutma eğrisi, kohort analizi, huni, deney sonucu, PMF"
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Product metrics

Measure whether the product works. Every metric exists to drive a named decision (ship, iterate, kill); no decision, no KPI. Covers KPI and north star design, retention, cohort and funnel analysis from event data, feature experiments (pre-registration and readout) and the product-market-fit call.

## When to use

- Defining KPIs, a north star or a dashboard for a product or feature.
- Analyzing retention, cohorts or a funnel from an event export.
- Planning a feature experiment, sizing it, or reading its result.
- Deciding whether the product has reached PMF.
- Checking that a success metric is actually instrumented.

## When not to use

- Financial SaaS metrics (ARR, MRR, LTV, CAC): use finance-oriented skills.
- Marketing campaign attribution or ad performance.
- General statistics or data-science modeling beyond conversion experiments.
- Choosing what to build next: that is prioritization.

## Steps

1. **Name the decision.** Ask: "What will we do differently depending on this number: ship, iterate or kill?" Refuse to pick KPIs without an answer. Write the decision, the date it is made and who makes it.
2. **Set the metric stack.** One primary metric, plus 2-3 guardrail metrics (latency, support contacts, churn proxy, error rate) that protect against local optimization; secondary metrics are diagnostics only. For each KPI record target, threshold, owner and a decision rule: "if below X, then Y". Pick the stage set from [references/pmf-and-retention.md](references/pmf-and-retention.md) (pre-PMF, growth, mature).
3. **Pick the framework.** AARRR for funnel and growth loops; North Star for cross-functional alignment; HEART for UX quality; North Star plus AARRR layers for mixed maturity ([references/metrics-frameworks.md](references/metrics-frameworks.md)). The north star is a leading value metric with an input tree, not revenue and not a vanity count.
4. **Verify instrumentation.** For every metric, confirm its events are defined, shipped, visible in raw data for a test user, deduplicated and keyed to one user id; confirm the analysis query is feasible. Missing events make instrumentation the first deliverable.
5. **Design the dashboard layers.** Executive layer 5-7 directional metrics; product health layer (acquisition, activation, retention, engagement); feature layer (adoption, depth, repeat use, outcome correlation). Show trends, one owner per KPI, definitions beside charts, release annotations, threshold bands, segment filters by default ([references/dashboard-templates.md](references/dashboard-templates.md)).
6. **Analyze retention, cohorts and funnels** from an event CSV:
   ```bash
   python3 scripts/metrics_calculator.py retention events.csv --max-period 30
   python3 scripts/metrics_calculator.py cohort events.csv --cohort-grain week --format json
   python3 scripts/metrics_calculator.py funnel funnel.csv --stages visit,signup,activate,pay
   ```
   Retention and cohort CSV: `user_id,cohort_date,activity_date` (ISO dates). Funnel CSV: `user_id,stage`. Retention is exact-day activity. Define the anchor event (signup, activation, first purchase) and the retained behavior (a key action, not a session) before running. Read the curve shape and cohort sizes with the diagnosis table in [references/pmf-and-retention.md](references/pmf-and-retention.md); report cohort size next to every rate. Funnel verdicts need a comparison band (previous period, segment, or published benchmark).
7. **Pre-register feature experiments.** Write before launch:
   - Hypothesis: If we change `<intervention>` for `<audience>`, then `<metric>` changes by `<magnitude>`, because `<mechanism>`; failure condition stated.
   - Primary metric, guardrails, MDE (smallest effect worth acting on, set by business value), alpha 0.05, power 0.8.
   - Sample size and duration fixed in advance, at least one full weekly cycle:
     ```bash
     python3 scripts/sample_size_calculator.py --baseline-rate 0.12 --mde 0.02 --mde-type absolute --daily-samples 800
     ```
   - Stopping rule and guardrail pause thresholds; no peeking at a fixed-horizon test; no mid-test targeting changes.
8. **Read the experiment out.** Check quality first (sample ratio mismatch, instrumentation drift, novelty effect), then effect size with confidence interval against the MDE:
   ```bash
   python3 scripts/experiment_readout.py --control-n 4500 --control-conv 540 --variant-n 4480 --variant-conv 610 --mde 0.02 --planned-n 4439
   ```
   Statistical significance is not practical significance: compare the observed effect and its interval to the MDE, then check guardrails. Decision memo: hypothesis, setup and quality checks, effect and CI, guardrail status, pre-registered segments only, decision (ship, iterate, kill), follow-ups ([references/experiment-playbook.md](references/experiment-playbook.md), [references/statistics-reference.md](references/statistics-reference.md)).
9. **Make the PMF call.** Output BEFORE, APPROACHING or AFTER (ÖNCE, YAKLAŞIYOR, SONRA) with a confidence level and one next step. Retention curve shape is the dominant signal (flat or smiling curves are signal, decaying curves are not); the PMF survey threshold is 40% "very disappointed"; an unclear signal stays APPROACHING.

## Output skeleton

```markdown
# Metric spec: <product or feature>
Decision: <ship | iterate | kill> by <date>, decided by <owner>
| KPI | Role (primary/guardrail) | Definition | Target | Threshold | Owner | If below threshold |
Instrumentation: <event, status, gap>
Analysis: <curve shape, cohort sizes, funnel leaks, comparison band>
Experiment: <pre-registration or readout>
PMF verdict: <BEFORE | APPROACHING | AFTER>, confidence <level>, next step <one>
```

## Verification

- A decision is written down and every KPI has target, threshold, owner and a decision rule.
- Exactly one primary metric; guardrails named.
- Events behind each metric were checked in raw data, not assumed.
- Scripts ran on the real export; cohort sizes reported; stderr warnings (small cohorts) addressed.
- Experiment: MDE, sample size and stopping rule written before launch; readout includes SRM check, CI against MDE and guardrail status.
- PMF call cites the retention evidence and states confidence.

## Pitfalls

| Pitfall | Fix |
|---|---|
| Vanity metrics (pageviews, total signups) | Pair acquisition with activation and retention |
| Single-point retention ("30-day retention is 20%") | Compare curves across cohorts |
| 30+ metrics on one screen | Executive layer 5-7, feature layer per feature |
| KPI without a decision rule | Target, threshold, owner, "if below X then Y" |
| Blended averages | Segment by cohort, plan, channel, geography |
| Seasonality ignored | Compare with the same period of the previous year or cycle |
| Underpowered test read as "no effect" | Size before launch; read the CI width |
| Peeking and early stopping on a spike | Fixed horizon, or a sequential method decided up front |
| p-value without effect size | Always show effect, CI and the MDE |
| Several simultaneous changes in one test | Isolate the change or use a factorial design |
| Small cohort over-read | Report n; treat under about 30 users as anecdote |

## Requirements

`python3` (stdlib only) for the three scripts; optional. Input is a CSV export of event data. No paid service or key needed.

## References

- [references/pmf-and-retention.md](references/pmf-and-retention.md): curve shapes, PMF verdict rules, survey threshold, stage KPIs, north star, instrumentation check.
- [references/metrics-frameworks.md](references/metrics-frameworks.md): AARRR, North Star, HEART, selection guide.
- [references/dashboard-templates.md](references/dashboard-templates.md): executive, product health and feature adoption templates.
- [references/experiment-playbook.md](references/experiment-playbook.md), [references/statistics-reference.md](references/statistics-reference.md): experiment design and statistics for product managers.
