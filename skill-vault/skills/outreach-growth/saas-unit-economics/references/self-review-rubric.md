# Self-review rubric

Score the finished analysis 1-5 on each criterion before presenting it. Minimum average 3.5; target 4.0. Below 3.5, fix the lowest criteria first. Score honestly: a 5 requires the evidence named in the 5 column.

| # | Criterion | 1 | 3 | 5 |
|---|---|---|---|---|
| 1 | CAC completeness | ad spend only, no sales salaries | most costs, partial source split | fully loaded and itemized, per-source split, periods matched (lag for long cycles) |
| 2 | LTV rigor | averages or long projections from little data | some cohort data, assumptions stated | observed cohort retention, conservative extrapolation, horizon justified |
| 3 | Contribution margin | fixed costs mixed in or major variable costs missing | most variable costs | all variable costs (payment fees, refunds, fraud, support, hosting, model costs), fixed costs excluded |
| 4 | Cohort depth | none, everything blended | basic table, trends mentioned | cohorts by month and source, trends analyzed, newer vs older compared |
| 5 | Ratio interpretation | ratio with no benchmark, payback ignored | general benchmarks, payback mentioned | stage and segment benchmarks, ratio and payback combined into one decision |
| 6 | Acquisition-source split | blended only | major sources split | every source compared, best and worst named with action |
| 7 | Sensitivity | single-point estimates | 1-2 drivers, direction only | churn, ARPA, CAC and margin flexed, impact quantified, breakeven stated |
| 8 | Retention vs acquisition | CAC only | both mentioned | churn impact quantified; retention prioritized where it moves LTV most |
| 9 | Model fit | generic SaaS metrics on a non-SaaS model | mostly right metrics | right metric set for the model (MRR/NRR, AOV/repeat, GMV/take rate, conversion/free cost, ACV/cycle) |
| 10 | Actionability | vague advice | some specific actions | specific actions (e.g. pause paid social, cut onboarding steps) with priority and a numeric 90-day target |

Higher bars by context: enterprise 4.3, SaaS subscription 4.2, freemium 4.1, marketplace 4.0, e-commerce 3.9; multi-product mature company 4.5.

## Failure modes to check

| Failure | Detect | Fix |
|---|---|---|
| Underestimated CAC | CAC equals ad spend / customers | add salaries, tools, overhead share; recompute |
| Vanity LTV | 3-5 year LTV from 1-3 months of data; LTV far above observed revenue | use observed retention; cap at 12-18 months for new products |
| Blended metrics | one CAC and one LTV only | split by source and cohort |
| Ignoring churn | LTV formula has no churn or lifetime | derive churn from cohorts; flex it in sensitivity |
| Fixed costs in margin | software margin < 40% or e-commerce < 20% | keep only costs that scale per unit |
| No cohort view | cannot say whether newer cohorts retain better | build the M0, M1, M3, M6, M12 table |
| Payback ignored | high ratio celebrated, payback > 18 months | compute payback; consider cash and funding needs |
| No sensitivity | "what if churn rises 2 points?" has no answer | flex churn, CAC, ARPA, margin; state breakevens |
| Wrong model metrics | MRR churn on a transactional store, AOV on a subscription | switch to the model's metric set |
| No actions | report ends with numbers | add up to 3 prioritized actions and one 90-day focus metric |
