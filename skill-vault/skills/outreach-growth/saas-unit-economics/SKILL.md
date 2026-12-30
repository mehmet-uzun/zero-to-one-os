---
name: saas-unit-economics
description: "Use for company or product-level subscription health and unit economics from actuals: MRR, ARR, churn, NRR, CAC, LTV/CAC, payback, quick ratio vs stage benchmarks; not per-channel or forecast. TR: SaaS metrikleri, birim ekonomi, işimiz nasıl gidiyor."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# SaaS unit economics

Turn a company's actual numbers into computed health metrics, score them against segment and stage benchmarks, and end with at most three priority issues and one 90-day focus metric with a numeric target.

## When to use

- The user shares MRR, customer, churn or spend numbers and asks how the business is doing.
- Computing ARR, MoM growth, logo and revenue churn, CAC, LTV, LTV:CAC, CAC payback, NRR, GRR, quick ratio, burn multiple or Rule of 40 from actuals.
- Checking whether unit economics justify more growth spend (stop, optimize or scale).
- Per-cohort LTV and per-acquisition-source CAC (paid search vs organic vs referral) inside one company.
- Non-subscription models: transactional, marketplace, freemium, enterprise, usage-based or AI products.
- A board or investor metrics snapshot built from actuals.

## When not to use

- Comparing sales or distribution channels (direct vs partner vs marketplace) by fully loaded cost-to-serve and channel mix: sales-channel-economics.
- Forward-looking bookings or ARR forecasts from pipeline, commit and best-case numbers: revenue-forecast.
- Three-statement models, runway projections, DCF or fundraising dilution: financial-modeling. Monthly cash close and runway triggers: cash-close.
- Per-account health scores, churn-risk tiers and renewal plans: customer-success.
- Setting prices, tiers or a value metric: pricing-and-offers (this skill measures the economics at current prices).
- A business that has not launched yet (shop, service, physical product) and needs contribution per sale, break-even per day, year 1 and payback from planned inputs: launch-unit-economics.

## Requirements

- Python 3 standard library only. No network, no paid service.
- Data comes from the user. Partial data is fine: the scripts list what is missing and every default they apply.

## Steps

1. **Classify the model and define the unit.** Subscription, transactional, marketplace, freemium, enterprise or usage-based; unit = customer, subscription, transaction, SKU or active user; period = month or quarter. Confirm segment (enterprise, mid-market, SMB/PLG, consumer) and stage (early < 1M ARR, growth 1-10M, scale 10M+). Ask if unclear: segment changes every churn verdict.

2. **Collect inputs in one grouped request.** Use [assets/input-template.md](assets/input-template.md): MRR now and last month, new / expansion / contraction / churned MRR, customers at end of month, new and churned customers, fully loaded S&M spend, gross margin, optionally profit margin, net burn, cohorts and acquisition sources. Do not stall on gaps; ask one focused follow-up for the single most impactful missing input.

3. **Compute with the calculator, not by hand.**
   ```bash
   python3 scripts/metrics_calculator.py --mrr 48000 --mrr-last 42000 --customers 160 \
     --churned 4 --new-customers 22 --sm-spend 18000 --gross-margin 72 \
     --expansion-mrr 1500 --churned-mrr 900 --contraction-mrr 200 --segment mid-market
   ```
   It computes churn on start-of-month customers, annualizes monthly NRR and GRR before scoring (benchmarks are annual), warns when implied lifetime exceeds 60 months, and lists missing inputs and assumptions. Then, as the data allows:
   ```bash
   python3 scripts/quick_ratio_calculator.py --new-mrr 10000 --expansion 2000 --churned 3000 --contraction 500
   python3 scripts/cohort_channel_analyzer.py --input data.json      # per-cohort LTV, per-source CAC
   python3 scripts/unit_economics_simulator.py --mrr 50000 --growth 10 --churn 3 --cac 2000 --arpa 400
   ```
   The simulator answers what-if questions (churn drops to X, growth rises to Y) and flags growth assumptions the S&M budget cannot buy; it is not a pipeline forecast. For non-subscription models use the formulas in [references/formulas.md](references/formulas.md) section 7, and for usage-based or AI products compute contribution margin per unit of usage (section 8).

4. **Load fully, check the costs.** CAC must include salaries, commission, tools, agencies and the S&M share of overhead; ad spend alone is not CAC. Gross or contribution margin must include payment fees (2-3%), refunds, fraud losses, per-customer support, hosting and third-party or model costs, and exclude fixed costs. If a cost is missing, say how it biases the result.

5. **Benchmark every metric.** For each metric show the value, the benchmark range for this segment and stage, and HEALTHY / WATCH / CRITICAL from [references/benchmarks.md](references/benchmarks.md). Explain each metric in one sentence before its number. Use stage-specific focus sets from [references/metric-sets.md](references/metric-sets.md) for marketplace, consumer and B2B pipeline metrics.

6. **Decide with ratio and payback together.** Apply the LTV:CAC x payback matrix (STOP, CAUTION, OPTIMIZE, SCALE, AGGRESSIVE-SCALE); when they disagree, take the more conservative row. The calculator prints this decision.

7. **Never stop at the blended number.** If cohort or source data exists, show per-cohort LTV and per-source CAC next to the blend; a blended LTV:CAC hides a decaying recent cohort and a source that loses money. Flag LTV:CAC falling across successive cohorts as a red flag. Rows marked `(capped)` hit the 60-month lifetime cap and rows with "assumed" churn have under 6 months of data: present both as upper bounds, not facts.

8. **Run sensitivity.** Flex churn +/- 1-2 points, ARPA and CAC +/- 10-20%, margin +/- 5-10 points; state the churn and CAC at which LTV:CAC hits 3:1 and 1:1.

9. **Prioritize.** Pick the top 2-3 WATCH or CRITICAL metrics, ordered by damage. For each: what is happening (one sentence), why it matters, two or three actions for this month. Retention problems usually come before acquisition spend. Cap at three issues; more paralyzes action.

10. **Write the report in this structure:**
    ```
    # Unit economics report: <period>

    ## Metrics at a glance
    | Metric | Value | Benchmark (segment, stage) | Status |

    ## Overall picture
    <2-3 plain sentences; name the decision: STOP / CAUTION / OPTIMIZE / SCALE / AGGRESSIVE-SCALE>

    ## Priority issues (max 3)
    ### 1. <metric>
    What is happening: ...
    Why it matters: ...
    Fix it this month: ...

    ## What is working
    <1-2 real strengths, no padding>

    ## 90-day focus
    <one metric, current value -> numeric target, by date>

    ## Missing data and assumptions
    <from the calculator output>
    ```

11. **Self-review.** Score the draft with [references/self-review-rubric.md](references/self-review-rubric.md); average must be at least 3.5 before presenting. Fix the lowest criteria first.

## Verification

- Every number in the report traces to a script output or a formula in references/formulas.md; no hand-computed figure differs from the script.
- `python3 scripts/metrics_calculator.py --sample` reproduces the worked example: MRR 22,000 (from 23,500), 80 customers, 9 churned, 6 new, S&M 15,000, GM 65%, SMB -> growth -6.38%, churn 10.84%, LTV:CAC 0.66:1, decision STOP.
- Segment and stage are stated in the report and match the thresholds used.
- Missing inputs and applied defaults (for example the 70% gross margin default) appear in the report, not silently absorbed.
- At most three priority issues and exactly one 90-day focus metric with a number and a date.
- Rubric average >= 3.5 recorded.

## Pitfalls

- Churn denominator: divide by customers at the start of the month, not the end; the calculator rebuilds the start count from new and churned customers.
- Comparing monthly NRR or GRR with annual benchmarks. 99% monthly NRR is about 89% a year.
- Vanity LTV: 1/churn with very low churn gives lifetimes of 5-10 years. Cap at 60 months or use observed cohort LTV; cap at 12-18 months for new products.
- Ad-spend-only CAC, or CAC without a lag for long sales cycles.
- Celebrating LTV:CAC while payback is above 18 months; cash runs out before LTV arrives.
- Rule of 40 below about 5M ARR, where growth dominates; or growth computed as MoM x 12 instead of compounded or actual YoY.
- SaaS metrics applied to a transactional or marketplace business; use the model's own metric set.
- Usage-based or AI products: average gross margin can hide heavy users with negative contribution margin; check margin per usage band.
- Five percent churn is catastrophic for enterprise and normal for SMB; never score before confirming the segment.

## References

- [references/formulas.md](references/formulas.md): every formula with worked examples, churn and NRR conventions, fully loaded CAC, cohort LTV, non-subscription and usage-based models, sensitivity.
- [references/benchmarks.md](references/benchmarks.md): thresholds by segment and stage, burn multiple, Rule of 40, magic number, decision matrix, non-subscription anchors.
- [references/metric-sets.md](references/metric-sets.md): focus metrics by stage; marketplace liquidity, consumer engagement and B2B pipeline sets; reporting cadence.
- [references/self-review-rubric.md](references/self-review-rubric.md): 10-criterion output check and failure modes.
- [assets/input-template.md](assets/input-template.md): blank input form and JSON shape for cohorts and sources.
- `scripts/metrics_calculator.py`, `scripts/quick_ratio_calculator.py`, `scripts/cohort_channel_analyzer.py`, `scripts/unit_economics_simulator.py`: run any of them with `--help`.
