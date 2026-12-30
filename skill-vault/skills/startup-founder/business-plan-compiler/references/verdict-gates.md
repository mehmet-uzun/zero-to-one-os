# Verdict gates

The verdict in `verdict.json` comes only from `scripts/compile_plan.py`. A model never writes, rounds or softens it.

## Inputs

| File | Required | Used for |
|---|---|---|
| `idea.md` | yes | title, "The idea" section |
| `numbers.json` (`launch-unit-economics/1`) | yes | money gates, key numbers, sensitivity, red flags |
| `panel/tally.json` (`synthetic-buyer-panel/1`) | no | panel gates and the panel section |
| `board.md`, `competitors.md`, `pricing.md`, `offer.md`, `numbers.md`, `launch.md`, `ops.md`, `brand.md`, `panel/pitch.md` | no | plan sections; a missing one goes to "Not done yet" |

A missing required file gives `Incomplete`. A file that exists but is broken (bad JSON, wrong `schema`, non-numeric field, `buy_rate` outside 0 to 1, currency other than TRY or USD) stops the run with exit code 2 and writes nothing: fix the producing stage, do not hand-edit numbers to pass.

## Gates and defaults

| Gate | Passes when | Flag | Unknown when |
|---|---|---|---|
| `year1_after_startup` | value > 0 | `--min-year1` | numbers.json missing |
| `payback_months` | month <= 12; `null` always fails | `--max-payback` | numbers.json missing |
| `cash_needed` | cash_needed <= available cash | `--available-cash` | the flag is not given |
| `panel_buy_rate` | buy_rate >= 0.25 | `--min-buy-rate` | no panel/tally.json |
| `panel_n_valid` | n_valid >= 20 | `--min-panel-n` | no panel/tally.json |

Each gate in `verdict.json` carries `gate`, `pass` (bool), `status` (`pass`, `fail`, `unknown`), `value` and `threshold` as display strings. `pass` is true only for `status: pass`.

Changing any threshold needs `--threshold-reason "<why>"`; the reason is printed in the plan and stored under `thresholds.reason`. Good reasons are tied to the business (an equipment lease longer than a year, a funded pilot), not to the result you want.

## Verdict order

`Profitable` > `Not yet (unvalidated)` > `Not yet` > `Incomplete`. The verdict starts at `Profitable` and only moves down:

1. Any required file missing: `Incomplete`.
2. Any gate `fail`: at most `Not yet`.
3. A money gate `unknown` (no `--available-cash`): at most `Not yet`.
4. No panel: at most `Not yet (unvalidated)`.

So no panel plus no available cash gives `Not yet`; no panel with every money gate passing gives `Not yet (unvalidated)`.

## The fix over the source compiler

The source tool passed a plan on year 1 operating profit, which ignores startup spend, and never checked payback or cash. It added the panel check only when a panel file existed, so a plan with no panel could still come out profitable. Here:

- The money gate reads `year1_after_startup`, not `year1_profit`.
- Payback is a gate, and `null` (not earned back within 12 months) fails.
- Cash needed is a gate; without available cash the gate is unknown and the verdict cannot be `Profitable`.
- A missing panel caps the verdict at `Not yet (unvalidated)`.

## Consistency warnings

`numbers.json` is checked for two contradictions and a warning is printed (the gates still decide):

- `year1_after_startup` positive while payback is `null` or past month 12.
- payback within 12 months while `year1_after_startup` is zero or negative.

Either one means the numbers stage should be rerun. A panel currency that differs from the numbers currency is also flagged.

## Money display

Raw numbers decide the gates; formatting is display only. TRY: `₺12.345,67`, percent `%45,0`. USD: `$12,345.67`, percent `45.0%`. Tax collected is shown as its own line, never as revenue, with the tax kind, rate and `as_of` date and a note to confirm the rate.

## Versioning

Before writing, existing `business-plan.md`, `summary.md` and `verdict.json` move together to `_versions/<DDMMYY>-<n>/` (n counts up per day). If all three would be identical, nothing is written and the run prints `unchanged`.
