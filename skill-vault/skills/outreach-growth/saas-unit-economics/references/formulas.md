# Unit economics formulas

All formulas the calculators use, plus the non-subscription variants. Worked numbers use the fictional company Acme.

## Contents
1. Revenue and growth
2. Churn and retention
3. Acquisition cost (CAC)
4. Lifetime value (LTV)
5. Ratios and efficiency
6. Contribution margin and forgotten variable costs
7. Non-subscription models
8. Usage-based and AI products
9. Sensitivity

---

## 1. Revenue and growth

```
MRR  = sum of active subscriptions normalized to one month
ARR  = MRR x 12          (run rate; not bookings, billings or TCV; exclude one-time fees)
ARPA = MRR / active customers
MoM growth % = (MRR_now - MRR_last) / MRR_last x 100
YoY growth % = (ARR_now - ARR_year_ago) / ARR_year_ago x 100
Net new MRR  = new MRR + expansion MRR - contraction MRR - churned MRR
```
Use MRR for mostly monthly contracts, ARR for mostly annual contracts. Annualizing MoM growth: compounded `(1 + g)^12 - 1`, not `g x 12`; prefer actual YoY when 12 months exist.

Acme: MRR 50,000, last month 45,000 -> growth 11.1%; ARR 600,000.

## 2. Churn and retention

```
Logo churn %    = customers lost / customers at START of month x 100
                  start = end - new + churned
Revenue churn % = (churned MRR + contraction MRR) / MRR at start x 100
GRR             = (MRR_start - churned - contraction) / MRR_start
NRR             = (MRR_start + expansion - churned - contraction) / MRR_start
Customer lifetime (months) = 1 / monthly churn
```
- Monthly NRR and GRR must be annualized before comparing with benchmarks, which are annual: `annual = monthly^12`. One month annualized is noisy; use trailing-12-month cohort NRR when available. GRR is always <= NRR and capped at 100%.
- 5% monthly logo churn compounds to about 46% a year.
- Report logo churn and revenue churn side by side. 10% logo churn with 3% revenue churn means small accounts leave; 5% logo churn with 12% revenue churn means large accounts leave (worse). Investigate any large divergence.
- Without MRR movement data, a GRR estimate is `(1 - logo churn)^12`; it assumes equal account sizes and no expansion.

## 3. Acquisition cost (CAC)

```
CAC = fully loaded S&M cost of the period / new customers in the period
```
Include: paid media, events, content and SEO tools, sales and marketing salaries with commission, bonus, benefits and taxes, sales and marketing tools (CRM, engagement, analytics), agencies and contractors, the S&M share of overhead (office, IT, admin).
Exclude: product and engineering, customer success and support (retention, not acquisition), general and administrative.

- Match periods. For long sales cycles, lag spend 1-3 months (enterprise) before dividing by new customers.
- Ad spend divided by customers is not CAC. If sales salaries are missing, CAC is understated.
- Split CAC per acquisition source (paid search, organic, referral, outbound) with `scripts/cohort_channel_analyzer.py`.

## 4. Lifetime value (LTV)

**Simple (subscription):**
```
LTV = ARPA x gross margin % / monthly churn rate
```
Acme: ARPA 500, GM 70%, churn 5% -> LTV 7,000 (10,000 without margin; always use margin).

**Cohort-based (preferred once 6+ months exist):**
```
LTV = ARPA x gross margin x sum over months of retention(month)
```
Example cohort, ARPA 50, GM 80%, retention 100/95/88/80% (M0-M3), 60% at M6, 40% at M12: cumulative revenue about 450 per customer by M12, so 12-month LTV is about 360 vs 800 from the simple formula, because early churn is higher than the average.

**Guards against vanity LTV:**
- Do not project 3-5 years from 1-3 months of data. For new products cap the horizon at 12-18 months.
- If implied lifetime `1/churn` exceeds 60 months, cap it or switch to cohort LTV.
- Weight recent cohorts more; early cohorts behave differently from recent ones.

**Multi-product:** customer-level LTV sums all products; product-level LTV tracks each; blended LTV = share_A x LTV_A + share_B x LTV_B.

## 5. Ratios and efficiency

```
LTV:CAC          = LTV / CAC
CAC payback (mo) = CAC / (ARPA x gross margin %)
CAC payback, cohort view (mo) = S&M spend / (new ARR x gross margin %) x 12
Quick ratio      = (new MRR + expansion MRR) / (churned MRR + contraction MRR)
Magic number     = (net new ARR in quarter) / (S&M spend in prior quarter)
                   or (net new quarterly revenue x 4) / prior-quarter S&M
Burn multiple    = net cash burn / net new ARR      (same period)
Rule of 40       = revenue growth % (YoY) + profit margin % (EBITDA or FCF)
```
Why 3:1 LTV:CAC: one part repays CAC, one part funds operating costs, one part is profit. A high ratio with a long payback still strains cash: 8:1 with 18-month payback grows slower than 4:1 with 6-month payback.

## 6. Contribution margin and forgotten variable costs

```
Contribution margin   = revenue - variable costs
Contribution margin % = (revenue - variable costs) / revenue
Gross margin %        = (revenue - COGS) / revenue
```
Variable costs scale with each unit: COGS, hosting per user, third-party API and model costs, payment processing (typically 2-3% of revenue), refunds and chargebacks, fraud losses, per-customer support time, shipping and fulfillment. Fixed costs (rent, core engineering, admin) stay out.

Acme SaaS: price 100, hosting 15, payment fees 3 -> contribution 82 (82%).
Acme store: price 80, COGS 30, shipping 5, payment fees 2.40 -> contribution 42.60 (53%).

Margin floors: about 60% for SaaS and 40% for e-commerce. Software margins below 40% or e-commerce below 20% usually mean fixed costs were mixed in.

## 7. Non-subscription models

| Model | LTV formula | Key inputs |
|---|---|---|
| Transactional / e-commerce | AOV x purchases per year x gross margin % x lifetime (years) | AOV, purchase frequency, repeat rate, first vs repeat buyers separated |
| Marketplace | GMV per user per month x take rate x gross margin % / monthly churn | GMV, take rate, both sides analyzed separately |
| Freemium / PLG | free-to-paid conversion % x paid LTV - free-user cost x average free lifetime (per free user) | conversion by cohort, time to convert, free-user hosting cost |
| Enterprise / high-touch | ACV x gross margin % x average lifetime (years) | ACV, contract length, sales-cycle lag on CAC, NRR |

```
ACV       = total contract value / contract years
Take rate = net revenue / GMV
```
Examples: e-commerce AOV 100, 3 orders a year, 50% margin, 2 years -> LTV 300. Marketplace GMV 200 a month, 25% take rate, 80% margin, 10% churn -> 50 x 10 months x 80% = 400. Freemium 5% conversion x paid LTV 1,000 - free cost 2 a month x 6 months -> 38 per free user.

## 8. Usage-based and AI products

- Model contribution margin per unit of usage (per token, job, workflow or API call), including model inference, third-party APIs and infrastructure. A gross margin that looks fine on average can go negative on heavy users.
- Pricing guardrails that protect margin: rate limits, minimum commitments, committed-use tiers, credit packs with expiry, overage pricing above the marginal cost.
- Track margin by usage band, not just on average; usage growth that destroys margin is not growth.
- Prefer payback and gross margin over a single LTV:CAC figure; LTV:CAC is the easiest metric to game.

## 9. Sensitivity

Test each driver on its own and report the LTV:CAC and payback at each point:

| Driver | Range |
|---|---|
| Monthly churn | +/- 1-2 points |
| ARPA | +/- 10-20% |
| CAC | +/- 10-20% |
| Gross margin | +/- 5-10 points |

Acme base: ARPA 50, GM 80%, churn 4% -> LTV 1,000; CAC 250; ratio 4:1. Churn 5% -> LTV 800, ratio 3.2:1. Churn 6% -> LTV 667, ratio 2.7:1. CAC +20% -> 3.3:1. Retention moves LTV the most: cutting churn from 5% to 4% raises LTV 25%; raising ARPA 20% raises it 20%; both together raise it 50%.

State the breakeven: the churn or CAC at which LTV:CAC falls to 3:1 and to 1:1.
