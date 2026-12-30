# Monthly snapshot template

Template the monthly mode fills. Copy, fill, trim. Save as `$CASH_CLOSE_ROOT/reports/monthly/YYYY-MM.md`. Commit only the filled snapshot, never the raw data behind it.

## Status thresholds (defaults; override in the company config)

| Metric | GREEN | YELLOW | RED |
|---|---|---|---|
| Runway at average projected net burn | > 12 months | 6-12 months | < 6 months |
| Intramonth low vs cash floor | > 125% of floor | 100-125% | below floor |
| Budget variance, any category | within materiality | material, explained | > 20% unexplained |
| Burn multiple (net burn / net new ARR) | < 1.5x | 1.5-2x | > 2x |
| Largest customer share of revenue | < 15% | 15-25% | > 25% |

```markdown
# <YYYY-MM> cash snapshot

Date: <YYYY-MM-DD> · Prepared by: <who ran the close> · Data through: last day of <month>
Reconciliation: all cash accounts reconciled to the cent; month-over-month chain OK

## TL;DR

| Metric | Value | vs prior month | Status |
|---|---|---|---|
| Net cash change | +/-X | +/-Y | GREEN / YELLOW / RED |
| Ending balance (EOM) | X | +/-Y | |
| Intramonth low | X on <date> | | vs floor <F> |
| Monthly recurring revenue (net of fees) | X | +/-Y | |
| Trailing 3-month average net | X | | |
| Runway | N months | | trigger: <none / START FUNDING / COST PLAN / EXECUTE CUTS / EMERGENCY> |

Recommendation: <1-2 sentences: what leadership should decide this month>

## Cash in

| Source | Amount | Notes |
|---|---|---|
| <main processor> | X | <count, average> |
| <other revenue channel> | X | |
| One-time inflows | X | <what> |
| Refunds, chargebacks | -X | |
| **Total in** | X | |

## Cash out

| Category | Amount | vs prior month | Notes |
|---|---|---|---|
| Distributions | X | +/-Y | <N of N expected> |
| Team | X | +/-Y | <employee / contractor split> |
| Software | X | +/-Y | <card autopay> |
| Reimbursements | X | +/-Y | |
| Benefits | X | +/-Y | |
| Other | X | +/-Y | |
| **Total out** | X | +/-Y | |

## Budget variance

Material lines from `budget_variance.py`, each with its reason. No INVESTIGATE line without an explanation.

## Payroll check

| Line | Bank total | Payroll tool total | Residual |
|---|---|---|---|
| Contractors | X | X | X |
| Employees | X | X | X (held deductions) |
| Platform fees | X | | |

Currency notes: <which payments were converted, at what source amounts>

## Distributions

Expected: <N> partners. Received: <list by role, amount>. Anomalies: <deferred, rerouted, missing>.

## Revenue metrics

Recurring revenue now X (prior Y, +/-Z). Active subscriptions N (+/-M). Churned this month: <count, amount, reasons>. New: <count, amount, channel>. For deeper unit economics use the saas-unit-economics method.

## Forward projection

From `cash_projector.py` (link the config and output):

| Scenario | Month 3 end / low | Month 6 end / low | Runway | Trigger |
|---|---|---|---|---|
| Status quo | | | | |
| <scenario B> | | | | <when to commit> |
| <scenario C> | | | | <when to worry> |

Funding check: if funding takes 6 months instead of 3, do we stay above the floor? <yes/no>

## Recommended actions

1. <action, owner, deadline>
2. <action, owner, deadline>

## Open items

- [ ] <question to resolve next month>
- [ ] <data to verify>

## Why (plain English)

2-4 paragraphs: what happened vs last month and why, with continuity from earlier months. Leadership reads this first.
```

## Adapt to the business

- Services or agency: expand distributions; split retainer, one-off and pass-through revenue.
- Subscription: expand revenue metrics (cohort retention, payback) via the saas-unit-economics method.
- E-commerce: add cost of goods, inventory and advertising as top-level categories.
- Marketplace: separate gross volume from take-rate revenue.

## Keep out of the snapshot

- Raw bank transaction lists (they stay in `data/`).
- Customer names on churn if the snapshot is shared widely; anonymize.
- Individual pay; aggregate to category level for broad audiences.
- Promises: projections are estimates, frame them that way.
