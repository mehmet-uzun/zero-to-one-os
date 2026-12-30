# Startup projection, use of funds and dilution

A 3-5 year driver-based model for an early-stage company: cohort revenue, cost structure, hiring plan, monthly cash and runway, unit economics, three scenarios, and the fundraising plan with dilution.

## Contents

- [Inputs to gather](#inputs-to-gather)
- [Time horizon](#time-horizon)
- [Revenue: cohort build](#revenue-cohort-build)
- [Cost structure](#cost-structure)
- [Hiring plan](#hiring-plan)
- [Cash flow, burn and runway](#cash-flow-burn-and-runway)
- [Unit economics and efficiency metrics](#unit-economics-and-efficiency-metrics)
- [Scenarios](#scenarios)
- [Business model templates](#business-model-templates)
- [Fundraising: dilution and use of funds](#fundraising-dilution-and-use-of-funds)
- [Report structure](#report-structure)
- [Sanity checks](#sanity-checks)
- [Pitfalls](#pitfalls)

## Inputs to gather

| Block | Inputs |
|---|---|
| Business model | Revenue model (subscription, marketplace, transactional, services), pricing tiers and average price, target segments, contract length (monthly vs annual), free trial or freemium |
| Starting point | Current MRR/ARR, customers, team size, cash balance, current burn |
| Growth | New customers per month, retention or churn, average contract value, expansion, sales cycle length |
| Costs | Gross margin or COGS %, S&M budget or CAC target, payment terms on both sides |
| Funding | Planned rounds (amount, timing), pre-money, option pool target, current cap table |

## Time horizon

Monthly for years 1 and 2, quarterly for year 3, annual for years 4 and 5 (key metrics only). The monthly and annual builds must agree: closing cash of the last month of a year equals that year's closing cash (a check on the Checks tab).

## Revenue: cohort build

```
MRR(month m) = sum over cohorts c <= m of [ new customers(c) x retention(m - c) x ARPU(c, m) ] + expansion MRR
ARR = MRR x 12
New / expansion / contraction / churned MRR shown as separate rows (the MRR bridge)
```

Lay cohorts out as a triangle (rows = acquisition month, columns = calendar month) driven by a retention curve on the Assumptions tab. Indicative subscription retention curve to replace with the company's data: month 1 100%, month 3 90%, month 6 85%, month 12 75%, month 24 70%.

## Cost structure

| Category | Items | Behaviour |
|---|---|---|
| COGS | Hosting and infrastructure, payment processing, variable support, third-party services per customer | Mostly variable (% of revenue or per customer) |
| Sales and marketing | Paid acquisition, programmes, sales compensation, tools | Tied to CAC and growth targets |
| Research and development | Engineering, product, design, tools | Headcount-driven step costs |
| General and administrative | Executives, finance, legal, people, office, insurance, compliance | Mostly fixed, step costs |

Indicative early-stage ranges to benchmark against, not to plug in: subscription gross margin 75-85%, marketplace 60-70%, e-commerce 40-60%; S&M 40-60% of revenue, R&D 30-40%, G&A 15-25% at early stage. Add a 20% buffer to expense estimates until actuals exist.

## Hiring plan

One row per role: title, department, start month, base salary, fully loaded cost = salary x 1.3-1.4 (benefits, employer taxes, equipment), equity grant. Hiring lag (3-6 months to fill), productivity ramp (3-6 months) and attrition (10-15% a year) are modelled explicitly. Track department mix (engineering 40-50%, S&M 25-35%, G&A 10-15%, customer success 5-15% as early-stage reference points) and revenue per employee.

## Cash flow, burn and runway

```
Beginning cash
+ Cash collected (revenue adjusted for payment terms and annual prepayments)
+ Funding received (by round, in the month it closes)
- Operating expenses paid
- Capex
= Ending cash

Net burn (month) = cash operating outflows + capex - cash collected          (positive = consuming cash)
Runway (months) = ending cash / average net burn of the next 3 months        (0 if ending cash < 0)
Funding need = cumulative cash shortfall below the minimum cash buffer
```

Revenue is not cash: model collection timing, and note that expenses are usually paid before revenue is collected.

Stress the runway month by month under base, slow and crisis cases (growth halved and costs +10%, no growth and costs +20%, with an FX shock on foreign-currency costs) using the scenario-planning library method's `scripts/runway_stress.py`; it reads direct inputs or a launch-unit-economics `numbers.json`. Report projected and static runway (cash / today's net burn) together, and the decision month: cash-out month minus the fundraising lead time (12 months by default). For a Turkish company, add employer SGK, severance provision, KDV timing and grant reimbursement lags from [turkey-guidance.md](turkey-guidance.md).

## Unit economics and efficiency metrics

| Metric | Formula | Common target |
|---|---|---|
| CAC | S&M spend / new customers (same period, state attribution lag) | |
| LTV | ARPU x gross margin % / monthly churn | |
| LTV / CAC | | > 3 |
| CAC payback (months) | CAC / (ARPU x gross margin %) | < 12-18 |
| Burn multiple | net burn / net new ARR | < 2.0 |
| Magic number | net new ARR (quarter) / S&M spend (prior quarter) | > 0.5 |
| Rule of 40 | revenue growth % + profit (or FCF) margin % | > 40% |
| Net revenue retention | (starting MRR + expansion - contraction - churn) / starting MRR | 100-120% subscription |

## Scenarios

Three cases built from the same driver sheet via a selector and consolidation column:

| Driver | Conservative (P10) | Base (P50) | Optimistic (P90) |
|---|---|---|---|
| New customers | -30% vs base | most likely | +30% |
| Churn | +20% | most likely | -20% |
| Price / ACV | -15% | most likely | +15% |
| CAC | +25% | most likely | -25% |

Pricing structure, core operating expenses and the role list stay fixed across cases; only hiring timing moves. P10 is the case used for cash management (the company should survive it), P50 for board reporting, P90 for upside planning. Hierarchy check: optimistic > base > conservative for ARR and ending cash; burn multiple ordered inversely.

## Business model templates

| Model | Revenue drivers | Ratios to check |
|---|---|---|
| Subscription / SaaS | New, expansion, contraction, churned MRR | Gross margin 75-85%, CAC payback < 12 months, NRR 100-120% |
| Marketplace | GMV x take rate = net revenue; buyer and seller acquisition separately | Take rate 10-30% by category, contribution margin |
| E-commerce | Traffic x conversion x AOV x purchase frequency | Gross margin 40-60%, contribution margin 20-35%, CAC payback 3-6 months |
| Services / agency | Billable hours or projects x rate x utilisation, team capacity | Gross margin 50-70%, utilisation 70-85%, revenue per employee |

## Fundraising: dilution and use of funds

```
Post-money = pre-money + investment
New investor ownership = investment / post-money
Round size = cash needed to reach the next value milestone + 6 months of buffer, at P10 burn
```

Use of funds: allocate the raise by category (for example product, S&M, G&A and operations, working capital) and tie each allocation to the hiring plan and the milestone it buys (product launch, first ARR threshold, CAC breakeven, next round).

Option pool: if the term sheet sizes the pool on a post-money basis but counts it in the pre-money (the "pool shuffle"), only existing holders bear it. Compute round by round with the bundled calculator rather than by hand:

```bash
D=<directory of this skill>
python3 "$D/scripts/cap_table.py" --example > rounds.json     # edit holders and rounds
python3 "$D/scripts/cap_table.py" --config rounds.json         # per-round price, pool, FD %, change in pp, self-checks
python3 "$D/scripts/cap_table.py" --config rounds.json --exit 60000000,250000000 --pool-at-exit exclude
python3 "$D/scripts/cap_table.py" --self-test                  # arithmetic check of the closed form
```

The script uses the exact closed form for the pool shuffle and prints checks (post-money = price x shares, pool % = target, ownership = 100%, exit proceeds sum to the exit value). SAFEs (pre and post money), convertible notes, pool sizing from a hiring plan and anti-dilution adjustments run through `--instrument`; add their conversion shares to the round config as holders. Formulas, document caveats and Turkish company law notes are in [cap-table-instruments.md](cap-table-instruments.md). Liquidation preferences, participation and option strike prices are not modelled; say so next to any exit split.

## Report structure

A markdown or document deliverable alongside the workbook, ten sections:

1. Executive summary: 3-5 year snapshot, key metrics at scale, funding requirement.
2. Model assumptions: revenue model and pricing, growth, costs, headcount summary.
3. Revenue projections: month or quarter, new and total customers, MRR, ARR, growth %.
4. Cost breakdown: COGS, S&M, R&D, G&A by year and as % of revenue.
5. Headcount plan by department.
6. Cash flow: revenue, expenses, net burn, cash balance, runway by quarter.
7. Key metrics vs targets: CAC, LTV, LTV/CAC, payback, burn multiple.
8. Scenario comparison: year-3 ARR, customers, burn, runway per case.
9. Funding requirements: amount, use of proceeds, milestones, dilution.
10. Validation: sanity checks run, benchmarks, risk factors, assumptions to monitor monthly.

## Sanity checks

- [ ] Growth achievable (for example roughly 3x in year 2 and 2x in year 3 from a small base is already aggressive)
- [ ] LTV/CAC > 3 and payback < 18 months, or the gap explained
- [ ] Burn multiple < 2.0 by years 2-3
- [ ] Revenue per employee rising as the company scales
- [ ] Gross margin appropriate for the model
- [ ] S&M spend consistent with CAC and the new-customer plan
- [ ] Monthly and annual closing cash agree; cash never silently negative
- [ ] Metrics benchmarked against companies at a similar stage (sources cited)

## Pitfalls

1. Optimistic revenue: early companies rarely hit aggressive plans; start acquisition and churn conservative.
2. Underestimated costs: missing fully loaded compensation, software, insurance.
3. Cash timing ignored: revenue booked is not cash collected.
4. Static headcount: no hiring lag, ramp or attrition.
5. A single scenario: plan what the company does if the base case fails.
6. Sign errors in burn: define net burn as cash consumed (positive), and runway as cash divided by that.

## Sources and verification (Turkey items)

Checked on 2026-10-21: this file makes no Turkish rate or amount claim of its own. The generic loaded-cost range (salary x 1.3-1.4) is consistent with the itemised Turkish employer cost in [turkey-guidance.md](turkey-guidance.md) (employer SGK 21.75-23.75% plus a severance provision of about 8.3%, as_of 2026-01-01), which holds the dated values and sources. This is not legal, tax or accounting advice.
