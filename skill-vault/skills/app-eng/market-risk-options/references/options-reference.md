# Options reference

Functions named here live in `../scripts/options.py`. For research and analysis only; do not turn the output into live order instructions.

## 1. Strategy catalogue

Notation: K1 < K2 < K3 < K4. "Debit" = net premium paid, "credit" = net premium received.

### Single leg

| Strategy | View | Premium | Max profit | Max loss | Breakeven |
|---|---|---|---|---|---|
| Long call | Bullish | Paid | Unlimited | Premium | K + premium |
| Long put | Bearish | Paid | K - premium | Premium | K - premium |
| Short call | Neutral to mildly bearish | Received | Premium | Unlimited | K + premium |
| Short put | Neutral to mildly bullish | Received | Premium | K - premium | K - premium |

### Verticals

| Strategy | Structure | View | Net |
|---|---|---|---|
| Bull call spread | +C(K1), -C(K2) | Moderately bullish | Debit |
| Bear put spread | +P(K2), -P(K1) | Moderately bearish | Debit |
| Bull put spread | -P(K2), +P(K1) | Moderately bullish | Credit |
| Bear call spread | -C(K1), +C(K2) | Moderately bearish | Credit |

### Volatility structures

| Strategy | Structure | View |
|---|---|---|
| Long straddle | +C(K), +P(K), at the money | Big move, direction unknown; implied vol cheap |
| Short straddle | -C(K), -P(K) | Range-bound; implied vol rich |
| Long strangle | +C(OTM), +P(OTM) | Big move, cheaper than a straddle |
| Short strangle | -C(OTM), -P(OTM) | Wide range; collect two-sided premium |
| Long call butterfly | +C(K1), -2C(K2), +C(K3) | Expires near K2; low cost |
| Long put butterfly | +P(K3), -2P(K2), +P(K1) | Same, built with puts |
| Iron butterfly | -C(K2), -P(K2), +C(K3), +P(K1) | Credit; max profit at K2 |
| Long call condor | +C(K1), -C(K2), -C(K3), +C(K4) | Stays between K2 and K3 |
| Iron condor | +P(K1), -P(K2), -C(K3), +C(K4) | Most common defined-risk neutral trade; K2, K3 usually OTM |

### Time and ratio structures

| Strategy | Structure | Feature |
|---|---|---|
| Calendar | -near(K), +far(K), same type | Range-bound near term, rising forward vol; profits from faster near-month theta |
| Diagonal | -near(K1), +far(K2) | Calendar with a directional tilt |
| Call ratio spread | +1 C(K1), -N C(K2), N > 1 | Capped upside profit; loses on an extreme rally |
| Put ratio spread | +1 P(K2), -N P(K1) | Mirror on the downside |
| Call back spread | -1 C(K1), +N C(K2) | Wins on an extreme rally, loses on a modest one |
| Put back spread | -1 P(K2), +N P(K1) | Mirror on the downside |

### With the underlying (use a `stock` leg)

| Strategy | Structure | Use |
|---|---|---|
| Covered call | +stock, -C(K) | Income; gives up gains above K |
| Protective put | +stock, +P(K) | Downside insurance |
| Collar | +stock, +P(K1), -C(K2) | Low- or zero-cost band |

## 2. Black-Scholes-Merton (European, continuous dividend yield q)

```
d1 = [ln(S/K) + (r - q + sigma^2 / 2) T] / (sigma sqrt(T))
d2 = d1 - sigma sqrt(T)
Call = S e^(-qT) N(d1) - K e^(-rT) N(d2)
Put  = K e^(-rT) N(-d2) - S e^(-qT) N(-d1)
Parity: Call - Put = S e^(-qT) - K e^(-rT)          # options.parity_gap
```

Assumptions: lognormal underlying, constant r and sigma, European exercise. American options with meaningful early-exercise value (deep ITM puts, calls before a large dividend) are mispriced by this model.

### Greeks (`bs_greeks`; units fixed by the module)

| Greek | Formula | Unit | Notes |
|---|---|---|---|
| Delta | call `e^(-qT) N(d1)`, put `e^(-qT)(N(d1) - 1)` | per 1.0 of spot | ATM about +/-0.5; at expiry ITM stays +/-1 |
| Gamma | `e^(-qT) N'(d1) / (S sigma sqrt(T))` | per 1.0 of spot | Same for call and put; peaks ATM, explodes near expiry |
| Theta | call `[-A - r K e^(-rT) N(d2) + q S e^(-qT) N(d1)] / 365`, put `[-A + r K e^(-rT) N(-d2) - q S e^(-qT) N(-d1)] / 365`, with `A = S e^(-qT) N'(d1) sigma / (2 sqrt(T))` | per calendar day | Usually negative for holders |
| Vega | `S e^(-qT) N'(d1) sqrt(T) / 100` | per 1 vol point | Same for call and put; largest ATM, goes to 0 at expiry |
| Rho | call `K T e^(-rT) N(d2) / 100`, put `-K T e^(-rT) N(-d2) / 100` | per 1 rate point | Small for short-dated options |

Second-order Greeks worth naming when relevant: vanna (delta sensitivity to vol; drives skew trades) and volga or vomma (vega sensitivity to vol; matters when vol moves sharply).

Degenerate inputs never raise: `T <= 0`, `S <= 0` or `K <= 0` returns intrinsic value with the point-mass delta; `sigma <= 0` with time left returns discounted forward intrinsic value.

## 3. Implied volatility (`implied_volatility`)

1. Reject quotes outside the no-arbitrage interval: below the discounted forward intrinsic (`max(S e^(-qT) - K e^(-rT), 0)` for a call) or at or above the ceiling (`S e^(-qT)` call, `K e^(-rT)` put). Using undiscounted `K - S` as the floor wrongly rejects deep ITM European puts, which really trade below it.
2. Seed Newton with `sigma0 = sqrt(2 pi / T) * price / S`, clamped to [0.001, 5].
3. Iterate `sigma -= (BS(sigma) - price) / vega` until `|BS - price| < tol` (default 1e-6).
4. If vega collapses (deep ITM/OTM, near expiry), fall back to bisection on [1e-6, 10].
5. Return the result only if one vol point moves the price by more than `tol`; otherwise return nan. Where the price is flat in sigma, every vol in a wide band "converges", and the number would be an artefact of the search.

Treat solved IV above 5.0 (500%) as a bad print until checked.

## 4. Payoff analysis

- Expiry payoff is piecewise linear in the spot. Kinks occur only at S = 0 and each strike. `payoff_summary` evaluates P&L at those points, solves each segment's root linearly, extends the right tail with its slope, and merges flat zero segments into `zero_intervals`.
- Max profit and max loss are the max and min over those points; right-tail slope > 0 means unlimited profit, < 0 unlimited loss, 0 flat. Never read extremes or breakevens off a sampled chart grid; a narrow grid misses roots outside it.
- Theoretical (pre-expiry) value: reprice every leg with BS at the remaining time (`mark_value`, `scenario_grid`). The gap between the theoretical curve and the expiry curve is the remaining time value.
- Volatility scenarios: current IV x [0.5, 0.75, 1.0, 1.25, 1.5]; one curve per scenario shows vega exposure.
- Entry cost: `sum(qty * premium * multiplier)` plus commission `sum(|qty| * premium * multiplier * rate)`; positive = debit.

## 5. Choosing a strategy

### By market view

```
Market view
├── Strongly bullish
│   ├── willing to pay premium → long call
│   └── want lower cost        → bull call spread
├── Moderately bullish
│   ├── hold the underlying    → covered call
│   └── no position            → bull put spread (credit)
├── Moderately bearish
│   ├── hold the underlying    → protective put or collar
│   └── no position            → bear call spread (credit)
├── Strongly bearish
│   ├── willing to pay premium → long put
│   └── want lower cost        → bear put spread
├── Range-bound (implied vol rich)
│   ├── wide range             → short strangle
│   ├── narrow range           → short straddle
│   └── want capped risk       → iron condor or iron butterfly
└── Large move expected (implied vol cheap)
    ├── direction unclear      → long straddle or long strangle
    └── slight directional tilt → call or put back spread
```

### By implied-volatility regime

`iv_rank = (current - 52w low) / (52w high - 52w low) * 100`; `iv_percentile` = share of the last 252 days with lower IV.

| Regime | IV rank | Suitable | Avoid |
|---|---|---|---|
| Low | < 20 | Long straddle or strangle, back spreads | Short premium (too thin) |
| Normal | 20-80 | Verticals, calendars, diagonals | Naked single legs with asymmetric risk |
| High | > 80 | Short straddle, iron condor, covered call | Long single legs (premium rich) |

## 6. Rolling and adjusting

- Roll when delta leaves the target band or fewer than 21 days remain. Roll up or down (new strike, same bias) or out (later expiry, more time value). Compare the roll's net debit or credit with simply holding to expiry.
- Re-hedge to delta neutral when portfolio delta drifts more than about +/-0.10 per unit from target (see `hedging.md` for a cost-based trigger).
- Common stop for short premium (iron condors): close when the loss reaches 2x the premium received.
- Iron condor breached on the call side: close the call spread and realise the loss; if still neutral-to-bullish, re-centre with a higher put spread, otherwise close everything.
- Covered call near the strike: accept assignment if you are willing to sell there; otherwise roll up and out.

## 7. Backtesting without real option data

When no historical option chain is available, prices can be synthesised from the underlying with Black-Scholes:

- Volatility input: rolling 30-day historical volatility of the underlying (`risk.rolling_volatility`). During warm-up or gaps use a fixed default (for example 0.30) that must be finite and positive, and say so.
- Fill rule: a signal dated T fills at the next bar's close by default. A same-bar fill uses the very close and volatility that produced the signal and inflates results.
- Signal format: date, action (open/close), underlying, and legs with `type`, `strike`, `expiry`, signed `qty`.
- Set the contract multiplier for the market (often 100 for listed equity options; exchange- and product-specific elsewhere).
- Label every result "synthetic". It has no volatility smile, no bid-ask spread, no liquidity limit and European exercise only, so deep OTM legs and short-premium strategies look better than they would trade.
