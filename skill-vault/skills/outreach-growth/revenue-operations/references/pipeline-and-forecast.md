# Pipeline management and forecast accuracy

Stage model, hygiene standards, cleanup, risk indicators, inspection cadence, benchmarks and metric definitions used in analysis mode.

## Stage model with exit criteria

Stages need observable exit criteria; subjective stages make conversion data and forecasts unreliable.

| Stage | Exit criteria | Typical probability | Typical duration |
|---|---|---|---|
| Lead | Contact identified, initial interest | 5% | 0-7 days |
| Discovery | Pain stated by the prospect (not assumed), budget range discussed, decision process understood, next meeting booked | 10% | 7-14 days |
| Qualification | Qualification framework (for example MEDDPICC or BANT) complete, economic buyer identified, compelling event, mutual action plan agreed, technical requirements known | 20% | 14-21 days |
| Proposal | Demo well received, pricing delivered, champion validated internally, competition known, no open technical blocker | 40% | 7-14 days |
| Negotiation | Commercial terms (price, payment, SLA) discussed, legal and security review started, verbal agreement on core terms, close date within 30 days | 60% | 7-21 days |
| Commit | Final contract out for signature, redlines resolved, procurement approval, signature expected within 7 business days | 80% | 3-7 days |
| Closed won | Signed contract | 100% | |
| Closed lost | Loss reason and competitor recorded | 0% | |

Required fields per stage (block advancement when empty): qualified needs source and fit score; discovery needs pain, current solution and timeline; evaluation needs technical requirements and decision makers; proposal needs pricing and stakeholder map; negotiation needs redlines, approval chain and close date; closed won needs signed contract and payment terms; closed lost needs loss reason.

## Hygiene standards

1. **Close dates** come from buyer commitment, not hope. A deal pushed more than twice is re-qualified. Every push needs a reason; no silent pushes.
2. **Stage accuracy:** a deal sits in a stage only if it meets that stage's exit criteria from the previous one (no Proposal without pricing sent).
3. **Amounts** reflect the current proposal, not aspirational upsell; keep the difference under about 10%.
4. **Contact coverage:** larger deals have 3+ contacts; enterprise deals have an economic buyer, a champion and a technical evaluator.
5. **Activity recency:** 7+ days without logged activity signals a stall.
6. **Stage skips** (for example Qualified straight to Proposal) are alerted and reviewed.
7. **Stale deals:** alert when time in stage exceeds 2x the stage average.

### Cleanup triggers

- Coverage below 2.5x.
- Forecast MAPE above 20%.
- More than 15% of pipeline older than 90 days.
- Average deal age above 1.5x the normal cycle.

### Cleanup process

1. Flag deals with a close date in the past.
2. Flag deals with no activity in 14+ days.
3. Flag deals pushed 3+ times.
4. Each rep marks every flagged deal keep, push (with a buyer-confirmed date) or close-lost (with a reason).
5. Manager reviews the dispositions.
6. Apply the changes in the CRM (with the user's approval for bulk edits), then re-run the analysis.

## Risk indicators

| Risk | Thresholds | Mitigation |
|---|---|---|
| Concentration | One deal >40% of pipeline HIGH, >25% MEDIUM; top 3 >70% HIGH | Raise deal count across segments and sources |
| Stage imbalance | Healthy value mix: early stages 50-60%, proposal 20-25%, late 15-20%. Over 70% early = poor progression; over 50% late = weak generation; empty stages = broken funnel | Fix exit criteria, generation or progression accordingly |
| Temporal | Keep 3x coverage for the current quarter and 1.5x for the next | Pull generation forward |
| Source | Typical healthy mix: inbound 30-40%, outbound 30-40%, partner 10-20%, expansion 10-20% | Diversify sources |

## Inspection cadence

| Cadence | Level | Focus |
|---|---|---|
| Daily | Rep | Next step on every late-stage deal; deals without a next meeting; records not updated in 3+ days |
| Weekly (45-60 min) | Team | Coverage check (10 min), top deals by value in late stages with qualification validation (25 min), commit / best case / pipeline call and what moved (10 min), actions (5 min) |
| Monthly | Leadership | Pipeline growth, conversion trends, velocity trend, MAPE for the month, rep distribution, source mix |
| Quarterly | Executive | Coverage for the next 2-3 quarters, efficiency and retention trends (see `saas-unit-economics`), win/loss trends |

## Benchmarks

### Funnel conversion (vary widely by motion; use as a sanity check)

| Metric | Formula | Typical range |
|---|---|---|
| Lead to MQL | MQLs / leads | 5-15% |
| MQL to SQL | SQLs / MQLs | 30-50% |
| SQL to opportunity | Opportunities / SQLs | 50-70% |
| Win rate | Won / (won + lost) | 20-30% |
| Speed to lead | Form fill to first contact | under 5 minutes ideal |

### Stage conversion by segment (median / top quartile)

| Transition | SMB | Mid-market | Enterprise |
|---|---|---|---|
| Lead to discovery | 20-30% / 35%+ | 15-25% / 30%+ | 10-20% / 25%+ |
| Discovery to qualification | 40-50% / 55%+ | 35-45% / 50%+ | 30-40% / 45%+ |
| Qualification to proposal | 50-60% / 65%+ | 45-55% / 60%+ | 40-50% / 55%+ |
| Proposal to negotiation | 55-65% / 70%+ | 50-60% / 65%+ | 45-55% / 60%+ |
| Negotiation to close | 65-75% / 80%+ | 60-70% / 75%+ | 55-65% / 70%+ |
| Overall win rate | 20-30% / 35%+ | 15-25% / 30%+ | 10-20% / 25%+ |
| Cycle length | 14-30 days | 30-60 days | 60-120 days |

## Metric definitions and common mistakes

### Pipeline coverage

Open pipeline / quota for the same period. Strong 4x+, healthy 3-4x, at risk 2-3x, critical under 2x.
Mistakes: including closed-won; annual quota against quarterly pipeline; ignoring deal quality; not reviewing weekly by quarter.

### Stage conversion

Deals reaching stage N+1 / deals entering stage N. The analyzer's snapshot proxy assumes a deal at stage N passed all earlier stages; for true rates use stage-history (cohort) data.
Mistakes: subjective stages; comparing different motions; ignoring stage skips (they inflate later rates); not segmenting.

### Sales velocity

(Open qualified opportunities x average won deal size x win rate) / average won cycle days = revenue per day. Levers: more opportunities, larger deals, higher win rate, shorter cycle.
Mistakes: counting unqualified pipeline; mixing SMB and enterprise; win rate without closed-lost data.

### MAPE

mean(|actual - forecast| / |actual|) x 100. Excellent under 10%, good 10-15%, fair 15-25%, poor over 25%.
Mistakes: forecast compared with target instead of actual; aggregate only (masks rep errors); mixing monthly and quarterly horizons.

### Forecast bias

sum(forecast - actual) / sum(actual) x 100. Positive = over-forecasting (optimistic qualification, weak stage discipline); negative = under-forecasting (sandbagging, late-arriving deals, poor visibility). Within +/-5% is well calibrated. Bias is systematic; MAPE mixes bias and random error, so read both.

### Dashboard views

1. Marketing: lead volume, MQL rate, source attribution, cost per MQL.
2. Sales: pipeline value, stage conversion, velocity, forecast accuracy.
3. Executive: revenue vs target, pipeline coverage, plus unit economics from `saas-unit-economics`.

For a self-refreshing dashboard on live data, use `live-kpi-dashboard`.
