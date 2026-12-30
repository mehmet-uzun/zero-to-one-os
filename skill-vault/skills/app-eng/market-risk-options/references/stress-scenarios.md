# Stress scenarios

Run at least 3 historical and 2 hypothetical scenarios. Report the scenario loss next to the risk budget and say whether any stop-loss threshold would trigger.

## 1. Historical replay (preferred)

When price history covers the episode, replay it instead of using a table:

1. Take each asset's actual returns over the episode window.
2. Apply today's weights (or exposures) to those returns, day by day, to get the portfolio path.
3. Report the path's maximum drawdown (`max_drawdown_analysis`) and the cumulative loss at the end of the window.
4. For assets that did not exist in the window, map them to the closest proxy and say so.

Replay keeps the real sequencing and the real crisis correlations, which a single shock vector loses.

## 2. Historical calibration points (fallback)

Use only when history for the window is missing. Values are rounded, approximate peak-to-trough moves within each episode, each market measured from its own peak to its own trough; verify against your data before quoting any of them as fact.

| Episode | Approx. window | Broad US large-cap equity | Mainland China equity | Bitcoin | US 10Y government yield |
|---|---|---|---|---|---|
| Global financial crisis | 2007-10 to 2009-03 | about -55% | about -70% | n/a | fell about 1.5-2.5 pp |
| China equity crash | 2015-06 to 2015-08 | about -12% | about -45% | not meaningful | fell about 0.4 pp |
| 2018 sell-off | 2018-01 to 2018-12 | about -20% (Q4) | about -30% | about -80% | mixed, roughly flat |
| COVID shock | 2020-02 to 2020-03 | about -34% | about -15% | about -50% | fell about 1 pp |
| Rate-hiking cycle | 2022-01 to 2022-10 | about -25% | about -20 to -30% | about -65% | rose about 2.5 pp |

Translate a yield move into a bond price shock with duration: `price change ≈ -modified_duration * yield change` (for example 8 years * +1 pp ≈ -8%).

## 3. Hypothetical scenarios

`risk.HYPOTHETICAL_SCENARIOS` holds four illustrative shock vectors (fractional price moves). Calibrate them to your own book; they are not forecasts.

| Scenario | equity | bond_10y | bond_2y | credit_bond | gold | oil | crypto | cash |
|---|---|---|---|---|---|---|---|---|
| `rate_shock_up_100bp` | -10% | -8% | -2% | | +5% | | -15% | |
| `credit_crisis` | -25% | +5% (safe haven) | | -15% | +10% | | -30% | |
| `liquidity_dry_up` | -20% | -5% (everything falls) | | | -5% | | -40% | 0% |
| `geopolitical_conflict` | -15% | +3% | | | +15% | +30% | -20% | |

Pass your own dict to `stress_test(exposures, scenarios)`; keys must match the exposure keys.

## 4. Computation

For linear positions:

```
P&L      = sum(exposure_i * shock_i)      # exposure = signed market value
loss     = -P&L                           # positive = money lost
```

`stress_test` returns each scenario's `pnl`, `loss`, per-asset `contributions` and an `unshocked` list. A non-empty `unshocked` list means an exposure had no shock in that scenario; map it or justify treating it as zero.

Do not multiply weight and position together: use either weights with a portfolio value of 1 (loss as a fraction) or market values (loss in currency), not both.

Non-linear positions (options, structured products) need full revaluation: shift the underlying (and implied volatility, which usually rises in a sell-off) and reprice with `options.scenario_grid` or `options.mark_value`. A delta-only shock understates the loss of short gamma positions.

## 5. Adequacy check

| Question | Action if yes |
|---|---|
| Scenario loss above the risk budget? | Reduce the exposure that dominates `contributions` |
| A stop-loss threshold would be hit? | State which one and the remaining buffer |
| Losses concentrated in one factor across scenarios? | Flag the concentration; diversification is weaker than it looks |
| Margin calls or forced selling likely (liquidity scenario)? | Add a liquidity buffer; short options need extra margin room |
