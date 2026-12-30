# Health scoring framework

How the default health score is built, how to read it, and how to calibrate it. The weights, targets and thresholds below are the scripts' defaults: a starting point to propose to the user, not facts about any account.

## Dimensions and default weights

### Usage (30%)

The most objective leading indicator: customers who do not use the product are not getting value.

| Metric | Definition | Scoring | Sub-weight |
|---|---|---|---|
| Login frequency | % of expected login days with a login | actual / target x 100, capped at 100 | 35% |
| Feature adoption | % of available core features in use | actual / target x 100, capped | 40% |
| DAU/MAU | daily / monthly active users | actual / target x 100, capped | 25% |

Not weighted higher because some customers have seasonal usage.

### Engagement (25%)

Participation in the relationship beyond product use.

| Metric | Definition | Scoring | Sub-weight |
|---|---|---|---|
| Support ticket volume | tickets in the period | inverse: (1 - actual / max) x 100 | 20% |
| Meeting attendance | % of scheduled meetings attended | actual / target x 100, capped | 30% |
| NPS | response 0-10 | actual / target x 100, capped | 25% |
| CSAT | 1-5 | actual / target x 100, capped | 25% |

A customer who attends meetings but does not use the product may still be evaluating. One who uses it but skips meetings may be self-sufficient, or disengaging: check usage trend before deciding which.

### Support (20%)

A lagging indicator (the problem already exists), but unresolved issues combined with falling engagement strongly predict churn.

| Metric | Scoring | Sub-weight |
|---|---|---|
| Open tickets | inverse against segment max | 35% |
| Escalation rate | inverse against segment max | 35% |
| Average resolution hours | inverse against segment max | 30% |

### Relationship (25%)

The main defence against competitive displacement; strong relationships buy time to fix problems.

| Metric | Scoring | Sub-weight |
|---|---|---|
| Executive sponsor engagement (0-100) | actual / target x 100, capped | 35% |
| Multi-threading depth (contacts) | actual / target x 100, capped | 30% |
| Renewal sentiment | positive 100, neutral 60, negative 20, unknown 50 (flagged) | 35% |

## Segment thresholds and benchmarks

| Segment | Green | Yellow | Red |
|---|---|---|---|
| Enterprise | 75-100 | 50-74 | 0-49 |
| Mid-market | 70-100 | 45-69 | 0-44 |
| SMB | 65-100 | 40-64 | 0-39 |

| Target | Enterprise | Mid-market | SMB |
|---|---|---|---|
| Login frequency | 90 | 80 | 70 |
| Feature adoption | 80 | 70 | 60 |
| DAU/MAU | 0.50 | 0.40 | 0.30 |
| Max tickets per period | 5 | 8 | 10 |
| Meeting attendance | 95 | 85 | 75 |
| NPS | 9 | 8 | 7 |
| CSAT | 4.5 | 4.0 | 3.8 |
| Max open tickets | 10 | 15 | 20 |
| Max escalation rate | 0.25 | 0.30 | 0.40 |
| Max resolution hours | 72 | 96 | 120 |
| Exec sponsor engagement | 90 | 75 | 60 |
| Multi-threading contacts | 5 | 3 | 2 |

Enterprise accounts have a higher bar for "healthy" because deployments are deeper and expectations higher.

## Alternative rubric (when the user tracks commercial health)

Some teams score commercial signals inside health rather than only in churn risk. If the user prefers this, propose it and get the weights confirmed before use; the scripts do not compute it, so apply it by hand or adapt the config.

| Dimension | Example weight | Signals |
|---|---|---|
| Product usage and adoption | 30% | Logins, core-feature use, active-seat ratio |
| Engagement and relationship | 20% | Meeting cadence, stakeholder breadth, champion responsiveness |
| Sentiment | 20% | NPS, CSAT, qualitative feedback trend |
| Support health | 15% | Volume, severity mix, escalation velocity, resolution time |
| Commercial | 15% | Payment timeliness, contract status, expansion and contraction history |

## Trend

| Trend | Rule (default band 5 points) | Meaning |
|---|---|---|
| Improving | current > previous + 5 | Reinforce what works |
| Stable | within +/- 5 | Keep approach |
| Declining | current < previous - 5 | Investigate and intervene |
| No data | no previous period | Establish a baseline |

Act on trends, not snapshots: a declining Green is more urgent than a stable Yellow.

### Follow-up priority (script field `follow_up_priority`)

| Classification | Overall trend | Priority |
|---|---|---|
| Green | Declining | High: intervene before it drops further |
| Yellow | Declining | Critical: trajectory leads to Red |
| Yellow | Improving, stable or no data | Medium |
| Red | Improving | High: support the recovery |
| Red | Stable, declining or no data | Critical: needs a new intervention |
| Green | Improving, stable or no data | Standard |

## Calibration

Recalibrate after major product changes, for seasonal businesses, when the segment mix shifts, and after every churn event.

1. Export health scores for all customers over the past 12 months.
2. List every churn event in the same period.
3. Compute the average health score of churned customers 90, 60 and 30 days before churn.
4. Adjust thresholds so churned customers would have been Yellow or Red at least 60 days before churn.
5. Validate on a holdout of recent data; record the new values in the config file and date it.

Pitfalls:
- Threshold creep: lowering Green thresholds so the portfolio looks healthier
- Over-weighting lagging indicators: support metrics react after the damage
- One threshold for all segments
- Over-relying on subjective renewal sentiment

## Implementation checklist

1. Name the data source for each metric (CRM, product analytics, helpdesk).
2. Set refresh frequency (usage daily, engagement weekly).
3. Configure segment benchmarks for the user's base.
4. Start with the defaults above, labelled as defaults.
5. Pilot 30 days with manual review of edge cases.
6. Calibrate from the pilot.
7. Automate scoring and alerts.
8. Recalibrate quarterly.
