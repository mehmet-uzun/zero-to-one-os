# Delta hedging and gamma scalping

Helpers in `../scripts/options.py`: `rehedge_due`, `gamma_scalp_pnl`, `portfolio_greeks`. Both formulas below are approximations for reasoning about a hedged book, not P&L forecasts.

## When to re-hedge delta

Hedging more often reduces unhedged gamma risk but pays more transaction cost:

```
hedging cost per interval   ≈ cost of one rebalance (spread + fees + slippage)
expected gamma P&L          ≈ 0.5 * |Gamma| * S^2 * sigma^2 * dt
rule of thumb: re-hedge when |Gamma| * S^2 * sigma^2 * dt > 2 * cost_per_rebalance
```

`rehedge_due(gamma, spot, sigma, dt_years, cost_per_rebalance)` evaluates this. It is a cost-versus-variance heuristic, not an optimal hedging band; utility-based band models exist when precision matters.

Practical defaults:

| Position | Typical cadence |
|---|---|
| Near the money, large gamma, last weeks before expiry | Daily, or on a spot-move threshold |
| Out of the money, small gamma | Weekly or on a delta threshold (for example +/-0.10 per unit) |
| Expiry week, short gamma | Reduce size early; pin risk around the strike |

Use position Greeks (`portfolio_greeks`, already scaled by quantity and multiplier) rather than per-option Greeks when sizing the hedge: hedge quantity = -position delta in underlying units.

## Gamma scalping P&L

For a delta-hedged option position held over time T with roughly constant gamma:

```
P&L ≈ 0.5 * Gamma * S^2 * (RV^2 - IV^2) * T
```

- RV is realised volatility over the holding period, IV the implied volatility paid or received.
- Long gamma (long options, delta-hedged) earns when RV > IV; short gamma earns when RV < IV.
- Per hedge interval the long-gamma position breaks even when the move is about `|dS| / S ≈ IV * sqrt(dt)`; smaller moves lose theta, larger moves earn more than theta.
- RV must beat IV by enough to cover hedging costs; the formula ignores costs, discrete-hedging error and changes in gamma as spot moves.

`gamma_scalp_pnl(gamma, spot, realized_vol, implied_vol, T)` returns this approximation.

## Volatility trades built on it

| Trade | Setup | Earns when | Main risk | Control |
|---|---|---|---|---|
| Long gamma | Buy ATM straddle, delta-hedge | Realised vol > implied | Theta bleed in a quiet market | Size so the theta budget survives the expected quiet period |
| Short gamma | Sell ATM straddle, delta-hedge | Realised vol < implied | Gap moves, vol spikes | Hard stop at 2x premium received |
| Calendar | Sell near month, buy far month, same strike | Spot stays near the strike; near-month theta decays faster | Big breakout; term-structure inversion | Enter 20-30 days before near expiry with near IV <= far IV; exit if loss > 50% of the debit or near IV rises above far IV |
| Risk reversal (skew) | Sell OTM put, buy OTM call | Put skew normalises from a steep level | Sharp sell-off | Keep delta neutral; cap size |
| Butterfly (local skew) | Centre on a strike whose IV looks off | That strike's IV reverts | Wrong read of the surface | Sell the middle if its IV is high, buy it if low |

## Exposure limits for an options book

Express limits as P&L per unit of move so they compare across positions:

| Greek | Limit form |
|---|---|
| Delta | Maximum underlying-equivalent units, long or short |
| Gamma | Daily gamma P&L for a 1-sigma move at most a set % of equity (for example 2%) |
| Vega | P&L for a 1 vol point move at most a set % of equity (for example 1%) |
| Theta | Daily decay within the income or bleed budget |

When a limit is breached, hedge in the market first, then adjust quoting or new risk. Keep more than 30% margin headroom on short options, because their margin grows as the underlying moves against them.
