---
name: revenue-forecast
description: "Use for forward-looking revenue forecasts: commit, best-case and pipe-only bookings from pipeline, cohort NRR/GRR projection, stage conversion confidence, explicit assumption block. TR: gelir tahmini, bookings projeksiyonu, pipeline kapsamı, kurul tahmini."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Revenue forecast

Produce three bookings numbers (commit, best-case, pipe-only) from the open pipeline with a disclosed assumption block, project ARR by cohort so a leaking cohort is visible before the consolidated NRR moves, and score each stage's reliability so volatile stages never carry the commit.

## When to use

- Building the quarterly bookings forecast for leadership or the board.
- A finance lead asks "what is commit, what is best-case, what is pipe-only?".
- Projecting ARR or NRR/GRR 4-8 quarters ahead from cohort retention and expansion.
- Suspecting a consolidated NRR hides a leaking recent cohort.
- Pipeline coverage is shrinking and you need to know which stages are still trustworthy.
- Someone wants "a single number" and you need the structured answer behind it.

## When not to use

- Measuring current health from actuals (MRR, churn, LTV:CAC, payback): saas-unit-economics. This skill looks forward; that one measures the present.
- Pipeline stage definitions, CRM hygiene, lead routing, and tracking forecast accuracy over time: revenue-operations.
- Multi-year three-statement plans, runway and fundraising scenarios: financial-modeling. Monthly cash projection from bank data: cash-close.
- Per-account churn risk and renewal plans: customer-success.
- Setting prices: pricing-and-offers (this skill projects revenue at prices already set).
- Market size forecasts: market-opportunity-research.

## Requirements

- Python 3 standard library only. No network, no paid service.
- CRM export of open opportunities, historical stage win rates (last 4 and last 12 quarters), historical median stage durations, cohort retention and expansion. Template: [assets/forecast_intake_template.md](assets/forecast_intake_template.md).

## Steps

1. **Walk the forcing questions one at a time.** Lock 1-3 before opening 4-7.
   1. *Which win rate per stage, and from which window?* Recommended: stage win rate (share of deals in the stage that later closed-won), blended 70% last-4Q + 30% last-12Q. A gap above 10 points between the windows is a regime change to explain first.
   2. *What is pipeline coverage, and is commit above pipeline / 3?* Below 3.0x pipeline / commit (or pipeline / quota) the commit is structurally unsupported.
   3. *Can you show NRR by cohort, not just consolidated?* Never report consolidated NRR alone.
   4. *How stable is each stage's win rate over 12 quarters (coefficient of variation)?* CoV < 10% commit-grade, 10-25% usable with blending, 25-50% soft floor only, > 50% do not forecast on it.
   5. *How long has each late-stage deal been in its stage?* Above 2x the median stage duration with 45+ days of no activity: stalled, out of commit.
   6. *Where is best-case relative to pipe-only?* Below 50%: sandbagging. Above 80%: hockey-sticking.
   7. *What assumption block goes on the slide with the number?* Rate definition, rates, window, weighting, coverage, stall rule, soft-floor stages.

2. **Fill the intake.** Use [assets/forecast_intake_template.md](assets/forecast_intake_template.md): target period and quota, open opportunities (stage, amount, close date, days in stage, days since last activity), stage win rates for both windows, historical median stage durations, cohorts with cumulative per-quarter GRR and expansion, 12 quarters of per-stage win-rate history. Pass the quality gates in the template before running anything.

3. **Score stage reliability first.**
   ```bash
   python3 scripts/funnel_confidence_scorer.py --input intake.json --output markdown
   ```
   The scorer prints the `soft_floor_stages` list (every stage rated LOW or VERY LOW); paste it into the intake so the forecaster keeps those stages out of commit. Stages with fewer than 4 quarters of history get "extend-data-window".

4. **Run the three-tier bookings forecast.**
   ```bash
   python3 scripts/bookings_forecaster.py --input intake.json --profile saas --output markdown
   ```
   Output: commit, best-case, pipe-only; pipeline coverage against commit and quota; the commit-to-pipe gap; per-deal contributions with stalled deals marked; warnings for low coverage, regime change, sandbagging and hockey-sticking; and the assumption block. Profile priors fill only stages with no history, and are disclosed.

5. **Project ARR by cohort.**
   ```bash
   python3 scripts/cohort_arr_projector.py --input intake.json --output markdown
   ```
   Output: per-cohort NRR heatmap, consolidated NRR/GRR/ARR by quarter, leaky cohorts (mean NRR >= 5 points below earlier cohorts), and every cohort that fell back to the default curves. Replace defaults with real data before presenting.

6. **Assemble one slide or section.** Commit, best-case and pipe-only side by side; the assumption block on the same slide; the cohort heatmap with the leaky-cohort callout; the stage confidence table. Name an owner and a date for each leaky cohort and each stalled late-stage deal. The forecast owner picks and defends the commit; the skill does not.

## Verification

- `python3 scripts/bookings_forecaster.py --sample` marks OPP-103 (verbal, 210 days, 55 days idle) as stalled and warns that pipeline covers quota only 2.61x.
- `python3 scripts/cohort_arr_projector.py --sample` flags 2025-Q4 as leaky (about 15 points below earlier cohorts) while consolidated NRR stays near 95%.
- `python3 scripts/funnel_confidence_scorer.py --sample` rates `verbal` LOW (CoV about 35%).
- The presented numbers match the script output exactly, and the assumption block is attached to them.
- Every applied default (profile prior, 20% fallback, default cohort curve, pipeline-proxy median stage age) is named in the output.

## Pitfalls

- Using stage-to-next-stage conversion as a close probability; early-stage deals get overstated several times.
- Trailing 12-quarter rates alone; a recent slowdown shows up 2-3 quarters late.
- Best-case numbers inside commit; commit is commit-grade stages only.
- A verbal deal idle for months still counted as commit.
- Coverage below 3.0x left unmentioned.
- Consolidated NRR shown without cohorts, or a flagged cohort left off the slide.
- Default cohort curves or profile priors presented as if they were the company's data.
- Treating a volatile stage (CoV > 25%) as commit-grade.
- Removing the assumption block to make the slide cleaner.

## References

- [references/forecasting_principles.md](references/forecasting_principles.md): the three tiers, win rates and windows, hygiene rules, coverage, default stage priors, hard rules.
- [references/cohort_analysis.md](references/cohort_analysis.md): why consolidated NRR lags, worked example, GRR/NRR definitions, leak rule, default curves, reading the heatmap.
- [references/forecast_anti_patterns.md](references/forecast_anti_patterns.md): twelve anti-patterns with symptom, cause and fix.
- [assets/forecast_intake_template.md](assets/forecast_intake_template.md): intake sections, JSON skeleton, quality gates.
