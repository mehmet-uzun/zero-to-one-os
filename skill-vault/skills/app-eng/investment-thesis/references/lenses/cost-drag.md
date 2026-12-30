# Lens: cost drag and mean reversion

Style: allocation, cost. Markets: any; the lens evaluates the activity and its costs, not a security.

**Optimises for** keeping the return the underlying asset produces. Its structural claim: costs are certain and compounding, excess return is uncertain and mean-reverting, so the cost side deserves the first and most precise look. It asks whether the whole exercise is worth doing.

## Market-fit note

- Cost structures differ by market and must be listed locally: transaction or stamp taxes (on one or both sides), exchange, clearing and regulatory fees, spreads on small caps, payment-for-order-flow execution costs in commission-free markets, taker fees, funding and slippage in crypto.
- Turnover multiplies all of it: a strategy's cost depends on how often it trades, not on its headline fee.

## Priority signals (in order)

1. **Enumerate every cost**:
   - explicit: management fee, performance fee, custody, commission;
   - transaction: bid-ask spread, market impact, exchange and clearing fees;
   - statutory: transaction taxes, stamp duty, dividend withholding;
   - hidden: cash drag, turnover-driven tax realisation, borrow cost, leverage financing spread, currency conversion.
2. **Convert to an annual drag** using actual turnover; gross return minus all-in drag is the only number to compare.
3. **Name the passive benchmark**: the cheapest reachable broad exposure to the same risk, net of its own costs.
4. **Compound the drag over the holding horizon** and state the terminal-value difference.
5. **Discount past outperformance toward the mean**: what remains if the excess halves? Still worth the cost?
6. **Decompose the return**: dividend yield, earnings growth, change in valuation multiple. The multiple change is the speculative part and is not extrapolated.
7. **Behavioural cost**: the gap between time-weighted and likely money-weighted return for strategies that invite trading at the wrong moments.

## Disqualifiers

- Gross returns compared with a net benchmark, or headline fees quoted without turnover costs.
- No passive alternative named.
- Historical excess return extrapolated without a mean-reversion haircut.
- Returns attributed mostly to multiple expansion and projected forward.
- All-in drag above the plausible excess return: a decisive no.

## Rubric

| Item | Value |
|---|---|
| Gross expected return | stated |
| All-in annual drag (turnover-adjusted) | stated |
| Net expected return | gross - drag |
| Passive alternative, net | stated |
| Net advantage | difference |
| Net advantage after halving the excess | difference |

If the last row is not positive, the lens returns no.

## Typical misuse

- Used to judge a company: it evaluates activities, strategies and vehicles.
- Read as "passive always wins": it is an arithmetic test, and can pass where dispersion is high and skill is cheap to access.
- Minimising cost at the expense of the right exposure: fix the exposure first.
- Ignoring capacity and liquidity: illiquid segments charge through tracking error and spread.
- Applied to genuine hedges as if they were substitutes: a risk-reducing hedge can be worth a negative expected return.

## Falsifiers

- Measured all-in drag after a year of real turnover is materially below the estimate.
- The excess return persists at full size across an independent later period with the same process.
- The passive alternative fails to track its own exposure.
