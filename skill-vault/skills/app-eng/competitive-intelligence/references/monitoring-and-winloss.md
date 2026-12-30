# Monitoring and win/loss

## Watch mode

Purpose: collect a fixed set of signal types on a schedule, compare with the previous snapshot, and report only what changed.

Signal types: web page (pricing, homepage message, feature pages, changelog), social, news, hiring, financial.

1. Capture a JSON snapshot per run, one file per competitor per date, never overwritten (`snapshots/<slug>/<YYYY-MM-DD>.json`). Format: see `assets/snapshot-example-old.json`.
2. Compare against the previous snapshot:

```bash
python3 scripts/snapshot_diff.py snapshots/acme/2026-01-15.json snapshots/acme/2026-02-15.json
```

3. If no signal changed, write no report (the script prints nothing). If signals changed, the script prints an intelligence card; fill in "so what", evidence label and response deadline.
4. Scheduling is the user's own scheduler (cron, a task runner, a calendar reminder). This skill does not create schedules itself.

## Eight tracking dimensions and cadence

| Dimension | Typical sources | Cadence |
|---|---|---|
| Product moves | Changelog, reviews, announcements | Monthly |
| Pricing changes | Pricing page, sales feedback, customers | Triggered |
| Funding | Public filings, press | Triggered |
| Hiring signals | Public job postings | Monthly |
| Partnerships | Press releases, co-marketing | Triggered |
| Customer wins | Case studies, review sites | Monthly |
| Customer losses | Win/loss interviews, churned accounts | Ongoing |
| Messaging shifts | Homepage, public ad libraries | Quarterly |

Hiring read: engineering volume (scaling or consolidating), named technologies (stack), sales to support ratio (product-led or sales-led), data and ML roles (upcoming features), compliance roles (regulatory expansion).

## Cadence

- Monthly: review tier-1 competitors (top 3 direct threats), refresh battlecards, publish a one-page summary.
- Quarterly: full landscape review, update the positioning map and threat matrix, refresh the tracked list.
- Triggered response times: funding within 48 hours; price change or major release within 1 week; customer loss to a competitor, interview within 2 weeks.

## Win/loss analysis

The highest-signal competitive data. Interview:

- every lost deal above a size threshold you set;
- every churn after meaningful tenure;
- every competitive win (the reason is often not what you think).

The interviewer is not the person who worked the deal (too close; the buyer will not be candid). Customer success, product or an external researcher.

Six questions:

1. Walk me through your evaluation process.
2. Who else were you considering?
3. What were the top three criteria in the decision?
4. Where did we fall short?
5. What was the deciding factor?
6. What would have changed your decision?

Aggregate monthly: win reasons and loss reasons ranked by frequency, win rate by competitor and segment, trend over time. Use the action table in `frameworks.md`. Interview notes are internal; do not put personal data in shared reports.

## Over-tracking and under-tracking

Over-tracking signs: roadmap driven mainly by "they just shipped X", morale swings with competitor funding news, shipping features you do not believe in to match a checklist, every pricing talk starting with their price.

Under-tracking signs: sales blindsided on calls, prospects know more about competitors than your team, you learn of a launch from customers, positioning unchanged for 12+ months despite market moves.

Right posture: know them well enough to win, do not let them set your agenda, lead the roadmap with customer problems informed by competitive gaps.

## Distribution

| Audience | Format | Cadence |
|---|---|---|
| Sales | Battlecards | Monthly plus triggered |
| Product | Feature gap summary | Quarterly |
| Marketing | Positioning brief (messages to start or stop) | Quarterly |
| Leadership | One-page summary: who moved, what it means, response | Monthly |
| Board | Landscape slide | Quarterly |

Keep one source of truth. Chat-only distribution disappears.
