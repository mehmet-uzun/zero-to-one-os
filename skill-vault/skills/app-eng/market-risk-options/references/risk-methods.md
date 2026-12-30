# Risk methods reference

Every function named here lives in `../scripts/risk.py`. Import and call it; the formulas below document what it computes, they are not an instruction to retype it.

## VaR: three methods

| Method | How | Strength | Weakness | Function |
|---|---|---|---|---|
| Historical simulation | Sort returns, read the lower order statistic | No distribution assumption, keeps real fat tails | Only knows the history it saw; fails at structural breaks | `historical_var` |
| Parametric (normal) | `-(mu + z * sigma)`, `z = ppf(1 - c)` | Smooth, cheap, needs 2 observations | Sees only mean and variance | `parametric_var` |
| Monte Carlo | Simulate paths, read the same order statistic on terminal returns | Any model you can simulate | Model risk, compute cost; needs a seed | `monte_carlo_gbm` + `analyze_mc_results` |

Order statistic: element `ceil((1 - c) * n) - 1` of the ascending-sorted sample, negated. The product `(1 - c) * n` is rounded to 9 decimals before `ceil`, because `(1 - 0.95) * 100` evaluates to `5.000000000000004` and a bare `ceil` would take the 6th-worst return instead of the 5th and understate the loss.

Holding period: `horizon=h` multiplies by `sqrt(h)`. Valid only for i.i.d. returns; with autocorrelation or volatility clustering it is wrong in an unknown direction. Prefer computing h-day returns directly when the sample is long enough.

### Parametric is not always the lower figure

A fat tail inflates the fitted sigma, which pushes the normal quantile outward at moderate confidence while the empirical quantile is still in the body. Measured with `risk.py` on 300 samples of 750 daily Student-t(4) returns, two independent seeds:

| Confidence | Share of samples where parametric VaR > historical VaR |
|---|---|
| 90% | ~100% |
| 95% | ~89-95% |
| 97.5% | ~41-42% |
| 99% | ~6-7% |

So "parametric understates risk" is true only at 99% and deeper. A higher 95% parametric figure is not a bug and not evidence that the normal fit is conservative. When the point is the tail, compare both at 99%.

## CVaR / expected shortfall

Mean loss at and beyond the VaR order statistic (`historical_cvar`), or `-mu + sigma * pdf(z) / (1 - c)` under normality (`parametric_cvar`).

| | VaR | CVaR |
|---|---|---|
| Question answered | Loss not exceeded with probability c | Average loss when the VaR is exceeded |
| Typical ratio | 1 | about 1.3-1.8x VaR on daily equity data |
| Subadditive | No | Yes (usable for risk decomposition) |
| Regulatory direction | Older bank capital rules | Current bank capital rules use expected shortfall |

Invariant: same sample, same confidence means `cvar >= var`. A CVaR below its VaR means the tail mask is wrong. Do not assert `var >= 0`: a tail without losses legitimately gives a negative loss.

## Drawdown

`max_drawdown_analysis(equity)` on a strictly positive net-value series:

| Key | Meaning |
|---|---|
| `max_drawdown` | Worst decline below the running peak, positive fraction |
| `peak`, `trough`, `recovery` | Positions, or index labels for a pandas Series |
| `recovered` | True only if the series regains the peak value (a bounce is not recovery) |
| `peak_to_trough_periods`, `trough_to_recovery_periods` | Observation counts, always filled (recovery may be None) |
| `underwater_days`, `recovery_days` | Calendar days, only with a pandas DatetimeIndex |

Non-positive equity raises: a drawdown ratio is undefined at or below zero. Rebase a signed PnL series to `capital + cumulative PnL` first.

## Monte Carlo (GBM)

`monte_carlo_gbm(s0, mu, sigma, n_steps, n_paths, seed=...)`. `mu` and `sigma` are annualised; `steps_per_year` defaults to 252. Column 0 equals `s0`, so `paths[:, -1] / paths[:, 0] - 1` is the total return.

- `seed` is keyword-only and required. Quote it in the report.
- Use at least 10,000 paths before reading a 95% tail, more for 99%.
- Terminal mean is `s0 * exp(mu * T)`; the median is `s0 * exp((mu - sigma^2 / 2) * T)`. The gap is volatility drag.
- GBM has no fat tails or jumps. Treat its VaR as a lower bound for assets with jump risk, or bootstrap historical returns instead.

`analyze_mc_results(paths, confidence)` returns `var`, `cvar` (positive losses, same convention as historical), `mean_return`, `median_return`, `std_return`, `prob_loss`, `worst_5pct_return`, `best_5pct_return` (signed returns).

## Tail analysis (extreme value theory)

Peaks over threshold: `fit_gpd_tail(returns, threshold_pct=5.0)`.

- Exceedances are `threshold - return` for returns below the threshold percentile, so they are non-negative and the GPD location is fixed at 0. Letting the location float lets the optimiser absorb tail mass and biases the shape.
- The fit is maximum likelihood by profile likelihood over `theta = xi / sigma`, restricted to `xi >= -1`. On samples with xi from -0.4 to +0.5 it matches an independent two-parameter Nelder-Mead maximum likelihood to 5 decimals in xi and sigma.
- `tail_type` uses a 2-standard-error band, `shape_stderr = |1 + xi| / sqrt(n_exceedances)`:

| Label | Rule | Meaning |
|---|---|---|
| `fat` | `xi > 2 * stderr` | Power-law tail; losses scale without bound |
| `exponential` | within the band | Indistinguishable from a thin (exponential) tail at this sample size |
| `bounded` | `xi < -2 * stderr` | Tail has a finite end point |

On 200 synthetic exponential tails (1,500 exceedances each) the band labels about 97% of fits "exponential" while still catching xi = +0.4 and xi = -0.35 in every one of 50 refits. A shape of 0.03 with stderr 0.02 is not a fat tail.

- Threshold choice is the real judgement: too high leaves too few points (fewer than 2 raises), too low breaks the limit theorem. Refit at 3-4 nearby `threshold_pct` values (for example 2.5, 5, 7.5, 10) and quote the shape only if it is stable.
- Quote `shape_xi` with `shape_stderr`, never alone. The stderr is reliable only for `xi > -0.5`.

`hill_tail_index(returns, k)`: tail index alpha from the k largest losses. `alpha < 2` means infinite variance; daily equity returns usually land around 3-5. Plot alpha against k and pick a stable region.

### Descriptive tail metrics (`describe_returns`)

| Metric | Reading |
|---|---|
| `skewness` | < 0: large drops more common than large rallies |
| `kurtosis` | Raw fourth moment; normal = 3. > 3 means fat tails |
| `excess_kurtosis` | Kurtosis minus 3; normal = 0. Most libraries report this one |
| `tail_ratio` | abs(5th percentile) / 95th percentile; > 1 means a wider downside tail |

## VaR backtesting

`var_backtest(returns, var_forecasts, confidence)` counts days where the realised loss exceeded the out-of-sample VaR forecast and runs the Kupiec proportion-of-failures test (`kupiec_pof`). The likelihood ratio is chi-square with 1 degree of freedom; `p_value < 0.05` rejects the VaR model. With 250 days at 99%, about 2.5 exceptions are expected; 10 is a clear rejection. The forecasts must be estimated before each day, otherwise the test is meaningless.

## Volatility inputs

`rolling_volatility(returns, window=30)` gives annualised rolling volatility (NaN during warm-up). It is the usual input for synthetic option pricing when no option chain exists; see `options-reference.md`.

## Limits worth stating in every report

1. VaR is not the maximum loss; the remaining (1 - c) of outcomes can be much worse.
2. History is not the future; historical simulation misses events that never happened in the sample (for example, a first-ever negative price).
3. Correlations measured in calm markets rise toward 1 in a crisis; diversification benefits shrink exactly when needed.
4. Square-root-of-time scaling assumes i.i.d. returns.
