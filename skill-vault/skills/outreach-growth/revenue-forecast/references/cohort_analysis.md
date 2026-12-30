# Cohort analysis for ARR projection

The method behind `cohort_arr_projector.py`.

## Core principle

Consolidated NRR is an ARR-weighted average that can hide 5-15 points of dispersion between cohorts. It lags a leak by 2-3 quarters because larger and older cohorts dominate the weight and the leak compounds quietly. The consolidated number is the lagging indicator; the cohort heatmap is the diagnostic.

## Worked example

| Cohort | Starting ARR | Mean NRR Q1-Q4 |
|---|---:|---:|
| 2025-Q1 | 1.2M | 100% |
| 2025-Q2 | 1.5M | 100% |
| 2025-Q3 | 1.8M | 101% |
| 2025-Q4 | 2.1M | **85%** |

ARR-weighted: (1.2 x 100 + 1.5 x 100 + 1.8 x 101 + 2.1 x 85) / 6.6 = about 95%. That looks acceptable. But the newest and largest cohort runs 15 points below the others; as it becomes the dominant weight, consolidated NRR slides toward 85%.

## Definitions

- **GRR**: share of a cohort's starting ARR still retained, excluding expansion. At most 100%; the gap is churn plus contraction.
- **NRR**: GRR plus expansion ARR, as a share of starting ARR. Can exceed 100%.
- **Per-cohort projection**: NRR and GRR per quarter from the cohort's own retention and expansion inputs (cumulative on starting ARR), or the default curves when missing.
- **Consolidated**: ARR-weighted average across cohorts per quarter.

## Leak rule

A cohort is **leaky** when its mean NRR over the horizon is at least **5 points below** the mean NRR of all earlier-acquired cohorts. Below 5 points the gap is within normal cohort-to-cohort variance; at 5 or more it is a signal that compounds into the consolidated number.

## Default curves (only when per-quarter data is missing)

- GRR: 92% in Q1, about 1 point lower each quarter, floor 85%.
- Expansion: 4% in Q1, +2 points each quarter, ceiling 12%.

These are priors, not facts. The projector lists every cohort and quarter that used them; replace them with real data before presenting.

## Reference ranges

- Healthy cohort GRR: 90%+ for SMB, 95%+ for enterprise. Strong cohorts hold 93-95% GRR in the first quarter.
- Strong cohort expansion: about 5-8% in the first quarter, 10-15% by the fourth.
- NRR: 100% good, 110% better, 120%+ best.

## Reading the heatmap

- Curve shape tells more than any single number: flattening is healthy, steady decline is erosion, a dip then recovery (a smiling curve) is rare and strong.
- Decompose at least by acquisition quarter; better also by acquisition source, segment, pricing tier and persona. A single cohort variable hides the source of a leak.
- A leaky cohort is often a pricing or fit problem that shows up late: customers who feel they overpaid in the first quarter churn in the third or fourth.
- Expansion-driven NRR above 110% needs product-driven expansion; expansion that relies only on the sales motion is one comp-plan change away from collapse.

## Hard rules

1. Never present consolidated NRR without the cohort heatmap.
2. Decompose by acquisition quarter at minimum.
3. A leaky cohort is a problem to root-cause (pricing, sales-motion drift, fit erosion, competitor), not a number to discount.
4. The leaky-cohort callout goes on the slide; suppressing it moves the surprise to next quarter.
