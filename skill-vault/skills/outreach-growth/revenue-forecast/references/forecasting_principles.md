# Forecasting principles

The rules behind `bookings_forecaster.py`. The thresholds are rules of thumb from published SaaS forecasting benchmarks and operator practice; calibrate them against your own forecast-vs-actual history.

## Core principle

A forecast is a claim about the future under disclosed assumptions. Without the assumptions it cannot be evaluated, corrected or learned from. Every output names the rate definition, the conversion rates, the data window, the weighting, the time-to-close model, the stall rule and pipeline coverage.

"What is the number?" has three valid answers, and presenting one without the others hides the dispersion:

| Tier | What it is | How it is built |
|---|---|---|
| **Commit** | What you defend even if the quarter goes sideways | Commit-grade stages only (commit, verbal, contract out, closed-won pending) x blended win rate x time-to-close probability x stall downweight; soft-floor stages excluded |
| **Best-case** | What lands if things break your way | Commit-grade + weighted stages (demo completed, proposal, negotiation) x blended win rate x time-to-close; no stall penalty |
| **Pipe-only** | Conversion-weighted value of everything in the pipeline | All open opportunities x blended win rate; no timing or stall adjustment |

## Win rates and windows

- Use **stage win rates**: the share of opportunities that reached a stage and later closed-won. Stage-to-next-stage conversion is not a close probability; multiplying an early-stage amount by its next-stage conversion overstates the forecast several times over.
- Blend 70% last-4-quarter and 30% last-12-quarter win rates. Last-12Q alone lags a slowdown by 2-3 quarters; last-4Q alone overfits one bad quarter.
- If the two windows differ by more than 10 points for a stage, treat it as a regime change, not noise: find the cause before trusting the blend.
- Profile priors (below) are used only when a stage has no history, and are disclosed as such.

## Hygiene rules

- **Stall rule:** stage age above 2x the median stage duration AND no activity for 45+ days -> half weight in commit. Use historical median stage durations; the current pipeline is a weak proxy.
- **Time-to-close:** an opportunity whose close date falls after the period contributes less (0.7 within 30 days, 0.5 within 60, 0.3 within 90, 0.15 beyond); a close date already in the past (0.4) is a CRM hygiene problem to fix first.
- **Pipeline coverage:** total open pipeline / commit at least 3.0x, and pipeline / quota at least 3.0x when a quota exists. Healthy teams usually run 3.0-4.5x. Below 3.0x the commit is structurally unsupported.
- **Bias check:** best-case below 50% of pipe-only suggests sandbagging (pessimistic rates or unworked pipeline, common after a missed quarter); above 80% suggests hockey-sticking.
- **Stage reliability:** stages whose quarterly win rate has a coefficient of variation above 25% (`funnel_confidence_scorer.py`) are soft floors: list them in `soft_floor_stages` so they stay out of commit.

## Renewal and expansion leg

New bookings are only half the revenue picture. Forecast retained and expansion ARR separately with the cohort projection (`cohort_arr_projector.py`); expansion pipeline needs its own coverage check. Cohort decomposition is strongly recommended at any size and should be non-negotiable above roughly 50M ARR.

## Default stage win-rate priors

Used only when a stage has no history. Deliberately conservative; your data overrides them.

| Stage | saas | api | enterprise-software | marketplace | services |
|---|---:|---:|---:|---:|---:|
| discovery | 35% | 45% | 20% | 40% | 30% |
| demo_completed | 55% | 60% | 40% | 60% | 50% |
| proposal | 65% | 70% | 55% | 68% | 62% |
| negotiation | 75% | 80% | 68% | 78% | 72% |
| verbal | 85% | 88% | 80% | 86% | 82% |
| commit | 92% | 94% | 90% | 92% | 90% |

Stages with neither history nor a prior fall back to 20%, disclosed in the output.

## Hard rules

1. Three numbers, always: commit, best-case, pipe-only.
2. The assumption block travels with every forecast number, on the same slide.
3. Pipeline coverage is shown; below 3.0x it is called out.
4. Stalled opportunities are downweighted; a deal verbal for six months is not commit.
5. Sandbagging and hockey-sticking are both flagged.
6. Consolidated NRR is never shown without the cohort view.
