# Organizational health check

Eight dimensions, each scored 1-10 with a traffic light, using editable thresholds. It surfaces problems nobody is looking at; a single dimension can also be deep-dived.

```bash
python3 scripts/health_scorer.py --metrics metrics.json        # input format: --sample
python3 scripts/health_scorer.py --metrics metrics.json --profile my-profile.json --json
```

Thresholds and stage weights are in `assets/health-profiles.json` (copy it, then edit green/red per metric and per stage, or the weights). The shipped values are starting points for subscription software companies, not universal benchmarks; adjust them to the sector and stage before trusting a score. Stages: early, growth, scaling, mature.

## Dimensions and key metrics

| Dimension | Owner role | Metrics |
|---|---|---|
| Financial | Finance | Runway, burn multiple (net burn / net new recurring revenue), gross margin, monthly growth, top-customer revenue share |
| Revenue | Revenue | Net revenue retention, logo churn, pipeline coverage next period, payback period, win rate |
| Product | Product | NPS, daily/monthly active ratio (compare with the category), core feature adoption, CSAT, time to value |
| Engineering | Technology | Deployment frequency, change failure rate, time to recover, share of capacity on debt, severe incidents per month |
| People | People | Regrettable attrition (the ones you would rehire), engagement score, time to fill, internal promotion rate |
| Operations | Operations | Goal completion rate, decision cycle time, process maturity (1-5), cross-functional on-time delivery |
| Security | Security | Incidents in 90 days, compliance status, critical fixes within SLA, training completion, months since last penetration test, MFA coverage |
| Market | Marketing | Acquisition cost trend, organic share of pipeline, win rate, win rate vs main competitors |

Scores: green 7-10 maintain; yellow 4-6 watch the trend; red 1-3 act within 30 days. The overall score is a weighted average with stage weights; dimensions with no data are excluded, not scored as zero. A metric with no value is shown as `[data needed]`, so partial data still produces a valid diagnostic.

## Reading the numbers carefully

- Net revenue retention can hide problems: 110% with 25% logo churn means large customers expand while small ones leave; check both.
- Goal completion of 100% means goals were too easy; 60-70% is an appropriate stretch; under 40% means strategy and capacity are disconnected or goals lack buy-in.
- People health is a leading indicator; by the time attrition shows in the numbers, the next wave is decided. Watch engagement quarterly.
- Compare engagement ratios with the category, not absolutes.
- A product with a bus factor of one on critical systems, no on-call rotation, or no staging environment carries unmeasured risk; note it.

## Cascade: if a dimension is red, watch these next

| Red dimension | Then watch |
|---|---|
| Financial | People (hiring freeze), engineering (infrastructure freeze), product (scope cut) |
| Revenue | Financial (cash gap), people (attrition risk), market (lost positioning) |
| People | Engineering (velocity drops 60-90 days later), product (quality), revenue (churn) |
| Engineering | Product (features slip), revenue (deals stall) |
| Product | Revenue (retention drops, churn rises), market (acquisition cost rises) |
| Operations | All dimensions degrade over time |
| Security | Revenue, financial, people (breach to churn to cash to morale) |

Prevention: fix people and engineering problems first, financial problems immediately (no lag), treat revenue problems as symptoms of upstream product or people problems.

## Output

```
ORG HEALTH: <company>  stage: <stage>  overall: <n>/10  trend: <improving|stable|declining>
<dimension>  <light>  <score>  <one-line reason>
TOP PRIORITIES (max 3): problem, why it matters, owner, action, deadline
WATCH: cascade risks
DATA GAPS: metrics to collect next cycle
```

Every priority names an owner and a first action; a score without an action is a report, not a diagnostic.
