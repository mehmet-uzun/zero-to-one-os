# Lead scoring models

Fit, engagement and negative scoring templates, example models by motion, and threshold calibration.

## Fit (explicit) scoring

### Company

| Attribute | Criteria | Points |
|---|---|---|
| Company size | 1-10 | +5 |
| | 11-50 | +10 |
| | 51-200 | +15 |
| | 201-1000 | +20 |
| | 1000+ | +15 (enterprise-focused: +25) |
| Industry | Primary target | +20 |
| | Secondary target | +10 |
| Revenue | under 1M | +5 |
| | 1M-10M | +10 |
| | 10M-100M | +15 |
| | 100M+ | +20 |
| Geography | Primary market | +10 |
| | Secondary market | +5 |

### Contact

| Attribute | Criteria | Points |
|---|---|---|
| Title | C-level | +25 |
| | VP | +20 |
| | Director | +15 |
| | Manager | +10 |
| | Individual contributor | +5 |
| Department | Primary buying department | +15 |
| | Adjacent | +5 |
| Buying role | Decision maker | +20 |
| | Influencer | +10 |
| | End user | +5 |

### Technology

| Attribute | Criteria | Points |
|---|---|---|
| Stack | Uses the tool you replace | +20 |
| | Uses a complementary tool | +15 |
| | Uses a competitor (understands the category) | +10 |
| Maturity | Modern cloud stack | +10 |
| | Legacy stack | +5 |

## Engagement (implicit) scoring with decay

| Signal | Points | Decay |
|---|---|---|
| Demo request | +30 | none |
| Contact-sales form | +30 | none |
| Free trial signup | +25 | none |
| Pricing page visit | +20 | -5 per week |
| ROI calculator used | +20 | -5 per 2 weeks |
| Comparison page visit | +15 | -5 per week |
| Case study pages (2+) | +15 | -5 per 2 weeks |
| Webinar attendance | +15 | -5 per month |
| Webinar registration | +10 | -5 per month |
| Whitepaper download | +10 | -5 per month |
| Blog visits (3+ in a week) | +10 | -5 per 2 weeks |
| Email click | +5 each | -2 per month |
| Email opens (3+) | +5 | -2 per month |
| Single blog visit | +2 | -2 per month |
| Homepage only | +1 | -1 per week |

### Product usage (product-led)

| Signal | Points | Decay |
|---|---|---|
| Created account | +15 | none |
| Completed onboarding | +20 | none |
| Core feature used 3+ times | +25 | -5 per inactive month |
| Invited a team member | +25 | none |
| Hit a usage limit | +20 | -10 per month |
| Connected an integration | +15 | none |
| Exported data | +10 | -5 per month |
| Active 5+ days | +20 | -10 per 2 inactive weeks |

## Negative scoring

| Signal | Points | Note |
|---|---|---|
| Spam complaint | -100 | Remove from all sequences |
| Competitor email domain | -50 | Flag for review |
| Hard bounce | -50 | Remove from scoring |
| Student email domain | -30 | Sometimes valid; review |
| Careers page only | -30 | Likely a job seeker |
| Student or intern title | -25 | |
| Unsubscribe | -20 | |
| No visit in 90 days | -15 | Decay |
| Personal email domain | -10 | Less relevant for SMB motions |
| Consultant title | -10 | May be evaluating for a client |
| Invalid phone | -10 | Data quality signal |

A model without negative scoring lets bad leads through; add it from day one.

## Example models

| Model | ACV | Weighting | Threshold | Recalibrate |
|---|---|---|---|---|
| Product-led | small | 30% fit / 70% engagement; heavy product-usage signals; negatives: personal email -10, no login in 14 days -15, competitor -50 | 60 | Monthly |
| Mid-market hybrid | mid | 50 / 50; demo or trial +25, pricing +15; negatives: personal email, 30 days silent, competitor, student title | 65 | Quarterly |
| Enterprise sales-led | large | 60% fit / 40% engagement; multiple stakeholders engaged +20; negatives: company under 100 -30, IC only -15, competitor -50 | 75 | Quarterly to semi-annually |

## Threshold calibration

### Initial threshold

1. Pull closed-won and closed-lost records from the last 6-12 months.
2. Score each record retroactively with the new model.
3. Find the breakpoint that separates wins from losses.
4. Set the threshold just below the score that 80% of closed-won records reached.
5. Check closed-lost: if many score above the threshold, tighten criteria.

### Recurring calibration

1. Pull MQL-to-outcome data for the period.
2. High score and won: correct. High score and lost: possible false positive, tighten. Low score and won: possible false negative, loosen.
3. Re-weight the attributes that actually correlated with wins.
4. Raise the threshold if MQL volume is too high for sales capacity; lower it if too low.
5. Document the change and tell sales; then run the readback loop.

### Warning signs

- MQL-to-SQL acceptance below 30%.
- Sales routinely rejects MQLs as "not ready".
- High scorers do not convert while low scorers do.
- MQL volume rises without revenue following.
- Product or market changed since the last calibration.

### Common mistakes

- Weighting content downloads like buying intent (research is not intent).
- Scoring every page view equally (pricing is not a blog post).
- No negative scoring.
- Set and forget: buyer behavior drifts, recalibrate on the cadence above.
