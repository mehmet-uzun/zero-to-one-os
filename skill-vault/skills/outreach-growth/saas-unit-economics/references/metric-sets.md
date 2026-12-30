# Metric sets by stage and business model

Pick 5-7 core metrics for the stage and model, track them intensely, and ignore the rest until they matter.

## Focus by stage

| Stage | Focus metrics | Not yet |
|---|---|---|
| Pre-product-market fit | active user growth, D7 and D30 retention, core engagement (sessions, key feature use), qualitative signal (interviews, NPS) | revenue, CAC, unit economics |
| Early (< ~2M ARR) | MoM MRR growth (15-20% target), baseline CAC and LTV, GRR > 85%, core engagement; start burn and runway | Rule of 40, magic number |
| Growth (~2M-10M ARR) | YoY ARR growth (3-5x), LTV:CAC > 3, payback < 18 months, NRR > 100%, burn multiple < 2, magic number > 0.5 | |
| Scale (10M+ ARR) | Rule of 40 > 40, magic number, path to profitability, NRR > 110%, sales efficiency by segment | |

## SaaS revenue composition

Track the four MRR movements every month, not just the net: new, expansion, contraction, churned. Net new MRR = new + expansion - contraction - churned. Logo retention = (customers at end - new) / customers at start.

## Marketplace

| Metric | Definition | Anchor |
|---|---|---|
| GMV and GMV growth | total transaction value | 20%+ MoM early stage |
| Take rate | net revenue / GMV | see benchmarks.md |
| Fill rate | share of requests that end in a transaction | > 80% strong liquidity |
| Repeat rate | share of users transacting more than once | > 60% strong retention |
| Time to transaction | listing to sale or match | falling over time |
| Supply / demand balance | relative growth of both sides | too much supply: low fill, frustrated suppliers; too much demand: long waits, frustrated buyers |

Analyze unit economics for supply and demand sides separately; watch take-rate compression.

## Consumer and mobile

| Metric | Anchor |
|---|---|
| DAU / MAU | > 50% exceptional (daily habit), 20-50% good, < 20% weak |
| D1, D7, D30 retention | D30 > 40% excellent, 25-40% good, < 25% weak |
| Retention curve shape | flattening = habit forming; steep continuous decline = weak product-market fit |
| K-factor (invites per user x invite conversion) | > 1 viral, 0.5-1 strong referrals, < 0.5 weak |
| Session frequency and duration | trend, segmented by cohort |

## B2B sales motion

| Metric | Anchor |
|---|---|
| Win rate (won / opportunities) | 20-30% new team, 30-40% mature |
| Sales cycle | SMB 30-60 days, mid-market 60-120, enterprise 120-270 |
| ACV | total contract value / contract years; rising = moving upmarket, falling = moving downmarket (check burn multiple) |
| Pipeline coverage (pipeline / quota) | 3-5x |
| Typical stage conversions | lead to opportunity 10-20%, opportunity to demo 50-70%, demo to proposal 30-50%, proposal to close 20-40% |

For forward-looking bookings and pipeline forecasts use the revenue-forecast method.

## Reporting cadence

| Cadence | What |
|---|---|
| Daily | MRR, active users, sign-ups, conversions |
| Weekly | growth rates, retention cohorts, pipeline |
| Monthly | full metric suite, board and investor update |
| Quarterly | trend analysis, benchmarking, strategy review, recompute unit economics |

Metric hierarchy for a board: existential (ARR, runway, NRR) before strategic (gross margin, burn multiple, LTV:CAC) before operational (payback, churn, ACV) before diagnostic (logo vs revenue churn, expansion rate). Do not lead with diagnostic metrics while an existential one is off track.

Dashboard line format: value, trend, target. Example: `MRR 250K (+18% MoM) | ARR 3.0M | CAC 1,200 | LTV 4,800 | LTV:CAC 4.0x | NRR 112% | burn 180K/mo | runway 18 mo`.

## Mistakes

- Vanity metrics: total users without retention, page views without engagement, downloads without activation.
- 50 metrics tracked loosely instead of 5-7 tracked well.
- Skipping unit economics at seed stage.
- No segmentation by customer segment, acquisition source or cohort.
- Optimizing the dashboard number instead of the business outcome.
