# Cash projector

`cash_projector.py` projects cash 6-7 months forward under adjustable assumptions so hire, distribute or cut decisions are made against scenarios, not just this month's snapshot.

## Layout

- **History** (optional in the config): the last 3 closed months from the close history, for context.
- **Today**: actual cash on cash accounts only (the reconciled balance from `eom_cash.py`, or the bank balance on run day).
- **Mo 1**: rest of the current calendar month (partial).
- **Mo 2-7**: next full calendar months; scenario changes apply from here.

Each month: `start + revenue - expenses = net -> end`. Mo 1 starts from today's actual cash; later months chain from the previous end. Six to seven months is long enough to see a cliff and short enough to stay credible.

## Config fields

| Field | Meaning | Source |
|---|---|---|
| `starting_cash` | today's cash, cash accounts only | reconciled close or bank on run day |
| `baseline_revenue` | monthly cash revenue net of processing fees | trailing actuals |
| `revenue_growth_pct` | monthly growth applied from Mo 2 | trailing trend, not targets |
| `expenses` | monthly baseline per category | trailing 3-month actual average |
| `payout_cadence` | monthly, weekly, daily, none | processor settings |
| `cash_floor` | minimum balance before action | company config |
| `mo1.remaining_inflow` / `remaining_outflow` | what is still to come this month | see calibration below |
| `net_new_arr_monthly` | optional, for burn multiple | revenue metrics |
| `scenarios` | named adjustments | the question being asked |

## Mo 1 calibration by run date

| Run date | remaining_inflow | remaining_outflow |
|---|---|---|
| Early (1st-3rd) | full month's expected revenue | full month's expenses |
| Mid-month | what the processor holds now + pro-rata remainder | outflows not yet paid |
| Late (25th+) | processor balance + pending payout | small remaining drip; today's cash is close to the low |

Divide by 100 if a processor reports cents. Without `mo1`, the script pro-rates by calendar days and says so.

## Scenario presets worth keeping

| Scenario | Config |
|---|---|
| Status quo | always included |
| Hire | `adjustments: [{from_month, category: team, delta}]` |
| Distribution cut | `adjustments: [{from_month, to_month, category: distributions, delta: -X}]` |
| Revenue optimism | higher `revenue_growth_pct` in a copy of the config |
| Churn spike | `revenue_pct: [{from_month, pct: -12}]` |
| Client loss | `revenue_delta: [{from_month, delta: -X}]` |
| Big one-time in or out | `one_time: [{month, amount, label}]` |

Each scenario starts from the baseline; adjustments do not stack across scenarios.

## Reading the output

- Floor status per month uses the intramonth low (`OK`, `WATCH` within 25% of the floor, `BREACH`).
- Runway = today's cash / average projected net burn. Triggers: 9 months start fundraising or financing, 6 months cost-reduction plan, 4 months execute cuts and explore bridge financing, 3 months emergency plan only. Define the actions for each trigger now, not in a crisis.
- Funding check: the lowest intramonth low over the first 3 and the first 6 months must stay above the floor. If it only holds for 3, you are already late: assume funding takes twice as long as planned.
- Burn multiple = net burn / net new ARR for the same period; above 2x spending outpaces growth.

## Monthly update checklist

1. Append the just-closed month to history; keep 3.
2. Set `starting_cash` to the reconciled cash.
3. Set `mo1` by run date.
4. Reset any category baseline that moved materially vs the trailing 3-month average.
5. Set `baseline_revenue` net of fees.
6. Check scenarios still match current plans (comp changes, hiring plans).

When a closed month is restated, rerun the close for every affected month and rebuild the history; never hand-patch one value.
