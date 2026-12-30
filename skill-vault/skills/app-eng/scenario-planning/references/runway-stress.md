# Runway stress: base, slow, crisis

A fixed three-case cash projection that answers "when does the money run out, and when must we start raising" before any what-if storytelling. `scripts/runway_stress.py` computes it month by month.

## Contents
- [The three cases](#the-three-cases)
- [Outputs and how to read them](#outputs-and-how-to-read-them)
- [Inputs: direct](#inputs-direct)
- [Inputs: from launch-unit-economics numbers.json](#inputs-from-launch-unit-economics-numbersjson)
- [Commands](#commands)
- [Pitfalls](#pitfalls)

## The three cases

| Case | Growth | Costs | FX shock on foreign-currency cost share |
|---|---|---|---|
| base | as planned | as today | none |
| slow | half the planned growth | +10% | +5% |
| crisis | no growth | +20% | +10% |

In direct mode the planned monthly growth fades by 3% a month (`growth_decay` 0.97), because early growth rates rarely hold; set it to 1.0 to switch the fade off. Override any case, or add one (for example a hiring freeze with `cost_change: -0.15`), with the `scenarios` list. Keep the three defaults in every report so runs stay comparable.

Turkish companies: put the USD-priced share of costs (cloud, imported parts, foreign salaries) in `fx_cost_share`; the shocks then reflect a weaker lira. Inflation on TRY costs belongs in `cost_change` or in the full model.

## Outputs and how to read them

| Field | Meaning |
|---|---|
| `runway_months` | First month the cash balance is at or below zero; `none` if it lasts the horizon |
| `static_runway_months` | Cash / first-month net burn, no growth: the floor under the projection |
| `decision_month` | Runway minus the fundraising lead time (default 12 months); the last month to start raising or cutting |
| `breakeven_month` | First month inflow covers costs |
| `default_alive` | Breakeven is reached before cash runs out |
| `lowest_cash`, `lowest_cash_month` | The trough; size a raise or a credit line on it |
| `risk` | critical under 6 months, high under 12, elevated under 18, low otherwise or when default alive |

Read the crisis case first: if it ends inside the fundraising lead time, the decision month is now. Report projected and static runway together; a projection that turns "default alive" only because costs stay flat while revenue grows is an optimistic reading, say so. Each case is a scenario, not a forecast; no probabilities are attached.

## Inputs: direct

```json
{"currency": "USD", "cash": 1800000, "monthly_revenue": 40000, "monthly_costs": 150000,
 "growth_monthly": 0.08, "growth_decay": 0.97, "fx_cost_share": 0.0, "horizon": 36, "lead_months": 12}
```

`monthly_costs` is every cash cost of the month (payroll with employer load, rent, software, cost of revenue); `monthly_revenue` is cash collected, net of KDV or sales tax. Horizon up to 60 months.

## Inputs: from launch-unit-economics numbers.json

The launch-unit-economics library method writes `numbers.json` (`schema: launch-unit-economics/1`) for a single launch. The script reads it directly:

| numbers.json field | Used as |
|---|---|
| `currency` | Report currency; `--currency` must match if given |
| `startup_cost` | Spent before month 1: starting cash = `--cash` minus this |
| `monthly[].contribution` | Month t inflow (net revenue minus variable cost) |
| `monthly[].fixed` | Month t cost |

- Months after the 12 in the file repeat month 12 (the plan covers year 1 only); the output says so.
- "Slow" and "crisis" scale the ramp above month 1: `c_t = c_1 + factor x (c_t - c_1)` with factor 0.5 and 0. Costs take the +10% and +20% steps.
- When `--cash` does not cover `startup_cost`, runway is 0 and the output flags it; the launch cannot start on that cash.
- Pass the available cash the founder actually has (bank balance plus committed funds). Do not use `cash_needed` from numbers.json as the starting cash: that is what the plan needs, not what exists.

## Commands

```bash
python3 scripts/runway_stress.py --example > runway.json            # edit
python3 scripts/runway_stress.py --input runway.json                # table
python3 scripts/runway_stress.py --input runway.json --json         # for a report or model
python3 scripts/runway_stress.py --numbers founder/acme/numbers.json --cash 1500000 --currency TRY
python3 scripts/runway_stress.py --numbers numbers.json --cash 1500000 --horizon 24 --lead 9
```

Exit 0 on success, 2 on unusable input (missing field, growth of 100% or more a month, horizon over 60, currency mismatch, wrong schema).

## Pitfalls

- Treating the base case as the plan: the base case is the plan's own assumptions, not evidence for them.
- Using revenue that includes KDV or sales tax as inflow.
- A fundraising lead time shorter than the market allows. Keep the 12-month default unless there is a stated reason (a committed lead, an agreed bridge).
- Running only the stress cases and skipping the compound cascade (mode 2) when two risks share a cause.
