---
name: market-risk-options
description: "Use to measure risk of a return series, portfolio or position: VaR/CVaR, max drawdown, seeded Monte Carlo, tail risk, historical stress tests; options payoff, breakevens, Greeks, implied volatility. TR: portföy riski, maksimum düşüş, stres testi, opsiyon analizi."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Market risk and options analysis

Measure the risk of a return series, portfolio or strategy (VaR, CVaR, drawdown, Monte Carlo, tail shape, stress tests) and analyse option positions (payoff, breakevens, max profit and loss, Greeks, implied volatility) with tested scripts instead of hand-typed formulas.

## When to use

- "What is the 99% VaR / expected shortfall / max drawdown of this series or backtest?"
- Monte Carlo of a price or portfolio, with reproducible numbers.
- Is the loss tail fat? Stress the portfolio under past crises and hypothetical shocks.
- Check whether a VaR model holds up (exception count, Kupiec test).
- Option position analysis: payoff at expiry, breakevens, max profit or loss, Greeks, P&L under spot and implied-volatility scenarios, implied volatility from a quote.
- Choosing, rolling or hedging an option structure for a given market view and volatility regime.

## When not to use

- Valuing a company, DCF, comps or LBO: use `financial-modeling`; single-company fundamentals: `equity-research`.
- Deciding whether to make an investment or purchase (ROI, NPV, IRR): use `capital-allocation`.
- Writing a living investment thesis: `investment-thesis`.
- Placing or routing live orders. Output is analysis only, never trading instructions.
- Credit risk, counterparty exposure or bank regulatory capital calculations.

## Requirements

- Python 3.9+ with numpy. pandas is optional (dated drawdown fields). matplotlib is optional (charts only). No scipy, no API key, no network access.
- Data comes from the user (CSV of prices or returns, positions, option quotes) or any free daily price source the user chooses. No paid feed is required.
- Scripts: `scripts/risk.py`, `scripts/options.py`. Tests: `tests/`.

## Conventions (read before computing anything)

1. **Import, do not retype.** Every formula is implemented once in `scripts/` and pinned by tests. A hand-retyped VaR is where the sign silently flips; a hand-retyped Black-Scholes is where expiring ITM deltas become zero.
   ```python
   import sys; sys.path.insert(0, "<skill dir>/scripts")
   from risk import (historical_var, historical_cvar, parametric_var, parametric_cvar,
                     max_drawdown_analysis, monte_carlo_gbm, analyze_mc_results,
                     fit_gpd_tail, stress_test, var_backtest, describe_returns)
   from options import (Leg, payoff_summary, scenario_grid, portfolio_greeks,
                        bs_price, bs_greeks, implied_volatility)
   ```
2. **A loss is a positive number** in every risk function:

   | Value | Reads as |
   |---|---|
   | `historical_var(...) == 0.028` | a 2.8% loss |
   | `historical_cvar(...) == 0.042` | a 4.2% average tail loss |
   | `max_drawdown_analysis(...)["max_drawdown"] == 0.325` | 32.5% below the peak |
   | `analyze_mc_results(...)["var"] == 0.224` | a 22.4% loss |
   | `stress_test(...)[i]["loss"] == 92000` | 92,000 currency units lost |

   Returns keep their sign and are named `*_return`. Flip the sign once, when printing the report, never inside a calculation.
3. **`cvar >= var`** for the same sample and confidence, by construction. A CVaR below its VaR means the tail mask is wrong. Do not assert `var >= 0`: a tail without losses correctly reports a negative loss.
4. **Monte Carlo needs a seed.** `monte_carlo_gbm(..., seed=42)`; the parameter is keyword-only and has no default. Quote the seed in the report.
5. **Tail type is judged against its standard error**, not against zero: fat if `xi > 2 * stderr`, bounded if `xi < -2 * stderr`, otherwise exponential.
6. **Option legs:** `qty` is signed (long > 0, short < 0), `premium` is a non-negative per-unit price, `multiplier` applies to every leg (express stock in the same lot unit). Entry cost = `sum(qty * premium * multiplier)`: positive is a debit. Never sign both quantity and premium.
7. **Breakevens and max profit/loss come from the piecewise-linear payoff** (kinks at S = 0 and each strike, plus the right-tail slope), never from a chart grid.
8. **Greeks units:** theta per calendar day, vega and rho per 1 percentage point, delta and gamma per 1.0 of spot.

## Steps

### A. Risk of a return series, portfolio or strategy

1. **Collect inputs.** Required: a price, net-value or return series (daily or higher frequency) and, for a portfolio, weights or market-value exposures. Optional: benchmark returns, risk budget, stop-loss levels.
2. **Prepare data.** Convert prices with `simple_returns`; drop NaN; check the frequency, gaps and obvious bad prints; note the sample period and length. For a signed PnL series, rebase to a positive net value before any drawdown.
3. **Describe.** `describe_returns`: volatility (and annualised), skewness, `excess_kurtosis` (normal = 0) and `tail_ratio`.
4. **VaR and CVaR.** At both 95% and 99%: `historical_var/cvar` and `parametric_var/cvar`; add Monte Carlo as the third method when a model is justified. Expect parametric to read above historical at 95% on fat-tailed data and below it at 99%; see [risk-methods.md](references/risk-methods.md).
5. **Drawdown.** `max_drawdown_analysis(equity)`: depth, peak, trough, recovery or "not recovered", durations.
6. **Monte Carlo.** `paths = monte_carlo_gbm(s0, mu, sigma, n_steps, n_paths=10_000, seed=...)`, then `analyze_mc_results(paths, 0.95)`. Use at least 10,000 paths; state that GBM has no jumps.
7. **Tail.** `fit_gpd_tail(returns, threshold_pct)` at 3-4 nearby thresholds; quote `shape_xi ± shape_stderr` and `tail_type` only if stable. Optional cross-check: `hill_tail_index`.
8. **Stress.** At least 3 historical and 2 hypothetical scenarios. Replay actual history for the window when available; otherwise use the calibration table and `HYPOTHETICAL_SCENARIOS` in [stress-scenarios.md](references/stress-scenarios.md). `stress_test(exposures, scenarios)` for linear exposures; options need full revaluation (step B5).
9. **Backtest the VaR** when a forecast history exists: `var_backtest(returns, out_of_sample_var, c)`; p < 0.05 rejects the model.
10. **Recommend.** Risk-management options tied to the numbers: stop-loss level, hedge size, exposure cut, liquidity buffer, each framed as a choice for the user to decide, not an instruction to trade or personalised investment advice. Note that correlations rise in a crisis.
11. **Report** with the template below.

### B. Option position or strategy

1. **Define legs.** `Leg("call"|"put"|"stock", qty, strike, premium=None, expiry=None, sigma=None)`. Use traded premiums when known; otherwise give `entry_spot`, `T` and `iv` and the legs are priced with Black-Scholes. Set the contract multiplier and commission rate.
2. **Expiry profile.** `s = payoff_summary(legs, entry_spot=..., T=..., r=..., iv=..., multiplier=..., commission_rate=...)` returns `net_premium` (debit > 0), `breakevens`, `zero_intervals`, `max_profit`, `max_loss` (signed P&L, -inf if unbounded) and the unbounded flags. Legs with different expiries (calendars, diagonals) raise; analyse them with `scenario_grid` at the near expiry.
3. **Implied volatility.** For each quoted option: `implied_volatility(price, S, K, T, r, type, q)`. A ValueError means the quote breaks no-arbitrage bounds; nan means the quote does not identify a volatility (deep ITM/OTM or near expiry). Report both as such; do not substitute a guess. Check quoted call/put pairs with `parity_gap`.
4. **Greeks.** `portfolio_greeks(legs, spot, T=..., r=..., iv=..., multiplier=...)` gives position-level delta, gamma, theta, vega, rho (already scaled by quantity and multiplier).
5. **Scenarios.** `scenario_grid(legs, spots, ivs, horizon=..., total_entry_cost=s.entry_cost, T=..., r=...)` with IVs at current x [0.5, 0.75, 1.0, 1.25, 1.5] and spots across the stress range; use this for stress tests of option books.
6. **Strategy fit and management.** Match the structure to the market view and IV regime (`iv_rank`, `iv_percentile`), and plan rolls, adjustments and hedges: [options-reference.md](references/options-reference.md), [hedging.md](references/hedging.md).
7. **Charts (optional).** [charts.md](references/charts.md); widen the plot range to include every breakeven.
8. **Backtests without option data** must be labelled synthetic and fill on the next bar; see options-reference.md section 7.

CLI equivalents (JSON output):

```bash
python3 scripts/risk.py report prices.csv --column close --kind price --confidence 0.95 0.99
python3 scripts/risk.py mc --s0 100 --mu 0.08 --sigma 0.20 --steps 252 --paths 10000 --seed 42
python3 scripts/risk.py stress --exposures exposures.json            # built-in hypothetical scenarios
python3 scripts/options.py price --S 100 --K 100 --T 0.25 --r 0.03 --sigma 0.2 --type put
python3 scripts/options.py iv --price 5 --S 100 --K 100 --T 0.25 --r 0.03 --type call
python3 scripts/options.py payoff --legs legs.json --multiplier 100
python3 scripts/options.py grid --legs legs.json --entry-spot 100 --T 0.25 --iv 0.2 --horizon 0.1
```

`legs.json`: `[{"type": "put", "strike": 90, "qty": -1, "premium": 1.5}, {"type": "stock", "qty": 1, "premium": 100}]`.

## Report template

Losses are printed with a minus sign here (flip once, at this layer).

```markdown
## Risk report: <portfolio or strategy>, <sample period>, <n> observations, <frequency>

### Core metrics
| Metric | Value |
|---|---|
| Volatility (daily / annualised) | 1.85% / 29.3% |
| Max drawdown | -32.5% (peak <date> → trough <date>; recovered <date> or "not recovered") |
| VaR 95% 1D (historical / parametric) | -2.8% / -3.0% |
| CVaR 95% 1D (historical) | -4.2% |
| VaR 99% 1D (historical / parametric) | -5.1% / -4.4% |
| Skewness / excess kurtosis | -0.45 / 2.2 |
| Tail (GPD, threshold 5%) | xi = 0.21 ± 0.08, fat |

### Monte Carlo (GBM, 252 steps, 10,000 paths, seed 42)
| Mean return | Probability of loss | VaR 95% | CVaR 95% | Worst 5% return |
|---|---|---|---|---|

### Stress tests
| Scenario | Type | Portfolio loss | Stop triggered |
|---|---|---|---|

### Options (if any)
Net premium (debit/credit), breakevens, max profit, max loss, position Greeks, IV used and its source.

### Recommendations
1. ... (sized, tied to a number above)

### Assumptions and limits
Method choices, i.i.d. scaling, synthetic data flags, unidentified IVs, unmapped exposures.
```

## Verification

- `python3 -m unittest discover -s tests` passes (run from the skill folder) before trusting any script output on a new machine.
- Every VaR/CVaR pair satisfies `cvar >= var`; every reported loss has the sign convention stated once.
- Re-running the Monte Carlo with the quoted seed reproduces the same numbers.
- The GPD shape is stable across nearby thresholds, or the report says it is not.
- Each breakeven re-evaluates to zero: `expiry_pnl(legs, [b], total_entry_cost=s.entry_cost, multiplier=m)` ≈ 0; max loss equals the minimum of `s.critical_points` when bounded.
- Each solved IV reprices its quote: `bs_price(..., iv)` within 1e-6 of the market price.
- `stress_test` results have an empty `unshocked` list, or each unshocked exposure is justified.
- Every figure in the report traces to a function call made in this session; nothing is estimated by eye from a chart.

## Pitfalls

- **Retyping formulas** instead of importing them: sign flips, missing dividend terms, zero delta at expiry.
- **Order-statistic float noise:** `(1 - 0.95) * 100` is `5.000000000000004`; a bare `ceil` reads the 6th-worst return instead of the 5th. The script rounds before `ceil`; replicate that if you ever port it.
- **Clipping VaR at zero** destroys the difference between "small loss" and "no loss".
- **Excess vs raw kurtosis:** most libraries report excess kurtosis (normal = 0); "> 3 means fat tails" applies to raw kurtosis only.
- **Assuming parametric VaR is conservative** because it reads higher at 95%: it understates at 99% and beyond on fat-tailed data.
- **Square-root-of-time scaling** under autocorrelation or volatility clustering.
- **Unseeded Monte Carlo** or too few paths (< 10,000) for a tail number.
- **Calling a tail fat** from the sign of a noisy shape estimate.
- **Double sign on premiums** (`direction * premium` with a premium that is already negative for shorts): it turns credits into debits.
- **Breakevens or max loss from a chart grid:** a grid of 0.7K-1.3K misses a breakeven at 1.6K.
- **IV floor on undiscounted intrinsic** rejects valid deep ITM European put quotes; a forced "converged" IV on a flat-vega quote is an artefact.
- **Black-Scholes on American options** with real early-exercise value, or on deep OTM strikes where the smile dominates.
- **Delta-only stress of short options:** understates losses; reprice with spot and IV shocks together.
- **Synthetic option backtests** reported as if traded: no smile, no spread, no liquidity limit; same-bar fills look better than reality.
- **Monte Carlo with GBM** for assets with jumps: treat its tail as a lower bound.
- **Presenting an option structure or hedge as a trade call:** state it as analysis conditional on the user's stated view and constraints; the user decides and executes.

## References

- [references/risk-methods.md](references/risk-methods.md): VaR methods, parametric vs historical evidence, CVaR, drawdown keys, Monte Carlo, EVT and Hill, descriptive tail metrics, Kupiec backtest.
- [references/stress-scenarios.md](references/stress-scenarios.md): historical replay, calibration table, hypothetical shock vectors, computation and adequacy checks.
- [references/options-reference.md](references/options-reference.md): strategy catalogue, Black-Scholes and Greeks, IV algorithm, payoff method, strategy selection, rolling, synthetic backtests.
- [references/hedging.md](references/hedging.md): delta re-hedge trigger, gamma scalping P&L, volatility trades, Greek exposure limits.
- [references/charts.md](references/charts.md): optional payoff and Greeks charts.
