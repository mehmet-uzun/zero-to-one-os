# Benchmarks by segment and stage

Directional thresholds compiled from widely published SaaS benchmark surveys and operator practice. They are anchors, not rules: the user's own trend and cohort data win. `scripts/metrics_calculator.py` applies the HEALTHY / WATCH / CRITICAL bands below.

## Definitions

| Stage | ARR | | Segment | ACV |
|---|---|---|---|---|
| Early | < 1M | | Enterprise | > 25k |
| Growth | 1M-10M | | Mid-market | 5k-25k |
| Scale | 10M-50M | | SMB / PLG | < 5k |
| Late | 50M+ | | Consumer | self-serve, monthly |

Always confirm segment and stage before scoring. 5% monthly churn is catastrophic for enterprise and normal for SMB.

## Monthly churn (logo or revenue)

| Segment | HEALTHY | WATCH | CRITICAL |
|---|---|---|---|
| Enterprise | < 1% | 1-3% | > 3% |
| Mid-market | < 2% | 2-5% | > 5% |
| SMB / PLG | < 4% | 4-8% | > 8% |
| Consumer | < 5% | 5-10% | > 10% |

## Retention (annual)

| Metric | CRITICAL | WATCH | HEALTHY | Notes |
|---|---|---|---|---|
| NRR | < 80% | 80-100% | >= 100% | 100-110% healthy, 110-120% excellent, > 120% world class; > 100% grows revenue with zero new logos |
| GRR | < target - 10 | target - 10 to target | >= target | target: SMB 85%, mid-market 90%, enterprise 95%; GRR <= NRR always |

## Unit economics

| Metric | CRITICAL | WATCH | HEALTHY | Notes |
|---|---|---|---|---|
| LTV:CAC | < 1:1 | 1-3:1 | 3-8:1 | 1-2:1 barely breaks even; 3-5:1 standard; > 5:1 strong; > 8:1 is WATCH again (likely under-investing in growth) |
| CAC payback | > 24 mo | 18-24 mo | <= 18 mo | < 6 mo excellent (PLG), 6-12 good, 12-18 acceptable for sales-led; enterprise tolerates up to ~24 |
| Gross margin | < 50% | 50-65% | >= 65% | 75-85% excellent, > 85% typical of API and infrastructure |
| Quick ratio | < 1 | 1-2 | >= 2 | > 4 excellent |

## Growth (MoM MRR)

| Stage | CRITICAL | WATCH | HEALTHY | EXCELLENT |
|---|---|---|---|---|
| Early (< 1M ARR) | < 5% | 5-10% | 10-20% | > 20% |
| Growth (1M-10M) | < 3% | 3-7% | 7-15% | > 15% |
| Scale (10M+) | < 1% | 1-3% | 3-7% | > 7% |

## Capital efficiency

| Metric | CRITICAL | WATCH | HEALTHY | Notes |
|---|---|---|---|---|
| Burn multiple (net burn / net new ARR) | > 2x | 1.5-2x | <= 1.5x | < 1x exceptional. > 2x for 2+ months while growth slows is the worst combination; > 3x with < 20% YoY growth usually forces cost cuts |
| Rule of 40 (YoY growth % + profit margin %) | < 20 | 20-40 | >= 40 | > 60 excellent. Does not apply below ~5M ARR (growth dominates); starts to matter at 5-20M; held to it above 20M |
| Magic number | < 0.5 | 0.5-0.75 | >= 0.75 | > 1.0 efficient (invest more in S&M); > 1.5 highly efficient |

## Decision matrix: LTV:CAC x payback

Take the more conservative of the two rows when ratio and payback disagree (the calculator does this).

| LTV:CAC | Payback | Decision | Meaning |
|---|---|---|---|
| < 1:1 | any | STOP | Losing money on every customer. Fix the model or pivot before any growth spend. |
| 1-2:1 | > 18 mo | CAUTION | Marginal. Do not scale; fix retention or CAC first. |
| 2-3:1 | 12-18 mo | OPTIMIZE | Works, but improve before scaling. |
| 3-5:1 | 6-12 mo | SCALE | Profitable to invest in growth. |
| > 5:1 | < 6 mo | AGGRESSIVE-SCALE | Raise spend fast; check the ratio is not hiding under-investment. |

Stage targets: early stage accepts LTV:CAC > 2:1 while finding repeatable channels; growth stage > 3:1 and payback < 12 months; late stage > 4:1, payback < 6 months, NRR > 110%.

## Non-subscription anchors

| Model | Anchors |
|---|---|
| E-commerce / transactional | contribution margin >= 40%, repeat purchase rate >= 25%, LTV:CAC >= 2:1 |
| Marketplace | take rate 10-30% typical (payments 2-3%, goods 10-20%, services 15-25%, high-value B2B 5-15%), LTV:CAC >= 3:1 on both sides |
| Freemium / PLG | free-to-paid >= 2%, time to convert < 90 days, paid LTV:CAC >= 4:1 |
| Enterprise / high-touch | LTV:CAC >= 3:1, sales efficiency (new ARR / S&M) >= 1.0, NRR >= 110% |

## Quick reference

```
Metric          Must hit    Good        Great
---------------------------------------------
Monthly churn   < 5%        < 3%        < 1%     (segment adjusts this row)
LTV:CAC         > 3:1       > 4:1       > 5:1
CAC payback     < 18 mo     < 12 mo     < 6 mo
NRR (annual)    > 100%      > 110%      > 120%
GRR (annual)    > 85%       > 90%       > 95%
Gross margin    > 65%       > 75%       > 80%
Burn multiple   < 2x        < 1.5x      < 1x
```

## Red flags regardless of score

- LTV:CAC declining across successive cohorts.
- Gross margin falling month over month.
- NRR below 100% with growth carried only by new logos.
- Any single customer above 20% of ARR.
- Burn multiple rising while growth slows.
