# Choosing and governing KPIs

## Level, cadence and audience

| Level | Focus | Typical refresh | Audience |
|---|---|---|---|
| Strategic | Long-term goals | Monthly or quarterly | Leadership |
| Tactical | Department goals | Weekly or monthly | Managers |
| Operational | Day-to-day work | Daily, hourly, near real time | Teams |

Refresh no faster than the sources change and their rate limits allow. A monthly metric refreshed every ten minutes only adds load and noise.

## Choosing the numbers

- **5 to 7 headline KPIs.** The rest belong in a section or detail view. The script enforces at most 7.
- Each KPI is specific, measurable, tied to a goal, and defined for a period. If nobody would act differently when it moves, it is a vanity metric: drop it.
- Every KPI card shows its formula (`formula` field), its source and when it was read. Hidden methodology is the most common reason two dashboards disagree.
- Show context: the previous reading (delta with direction), a target where one exists, and a short trend (sparkline). A number without context cannot be judged.
- Pair infrastructure health with what users experience:

  | Infrastructure (often green) | Add the user-perceived side |
  |---|---|
  | API uptime 99.9% | p95 page load time |
  | Error rate 0.1% | Task completion rate |
  | Queue depth normal | Support ticket volume |

- Track the right grain: rows are the unit the user reasons about (an application, an order, a shipment), not whatever the source happens to list.

## Hierarchy of a page

```
Summary: purpose, freshness, needs-attention list, 5-7 headline KPIs
  Sections: one per area (orders, shipping, support), each with its own few numbers
    Detail: the tracked-items table, recent changes, method and sources
```

Needs-attention comes first because it is the reason to open the page. Status color is always paired with words (and in this template, a text tag): never red/green alone.

## When numbers disagree

- **Recurring revenue disagrees with finance.** Usually annual and quarterly plans are normalized differently (daily proration vs monthly). Agree on one formula and print it on the card:

  ```sql
  CASE subscription_interval
      WHEN 'monthly'   THEN amount
      WHEN 'quarterly' THEN amount / 3.0
      WHEN 'yearly'    THEN amount / 12.0
  END AS normalized_monthly_amount
  ```

- **Cohort retention looks flat.** Cohorts were grouped by day instead of month, producing cohorts too small to show a trend: use `DATE_TRUNC('month', created_at)`, not `DATE_TRUNC('day', ...)` or a plain date cast.
- **Two sources report different totals.** Check filters (test or internal records), time zone of the day boundary, and late-arriving data. Record the reconciliation rule in `provenance.json` transformations.

## Do not hammer production

A refresh that runs heavy analytical queries on the production database every few minutes degrades the system it reports on. Let a scheduled job write pre-aggregated values into a small summary table (or export file) and point the dashboard source at that summary. The dashboard reads one cheap, read-only query per tick.

## Thresholds that stay meaningful

Static thresholds set once and never reviewed produce alerts people ignore. For metrics with a stable baseline use a dynamic rule: alert when the reading is more than 2 standard deviations from the mean of the last 30 readings (`"op": "sigma", "k": 2, "window": 30`). Keep static rules for real limits (a contractual target, a hard capacity). Review every rule that fired without leading to action.

## Layout notes

- Cards in a responsive grid; one accent color used in at most two places (page header and the attention block in the bundled template).
- Sparklines are small inline SVG polylines with a text alternative; no chart library and no external requests.
- Tables: sticky header, tabular numbers, stale cells marked in text as well as color.
- Avoid 3D charts, dual axes and gauges; a number, a delta and a short trend do the work.
- Check the page at phone width: cards stack, the table scrolls horizontally inside its own container.
