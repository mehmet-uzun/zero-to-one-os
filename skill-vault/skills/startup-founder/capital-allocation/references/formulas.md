# Formulas

Every formula `scripts/invest_calc.py` uses, so the math can be audited. Round to whole units in output; carry full precision inside.

## Time value

```
monthly rate        r_m = (1 + r_annual)^(1/12) - 1
NPV                 = sum over months t of CF_t / (1 + r_m)^t      (CF_0 = -upfront)
IRR                 = the rate where NPV = 0; solved on monthly flows, reported annualized
equivalent annual   EAV = NPV / annuity(r_m, n) x 12,  annuity(r_m, n) = (1 - (1 + r_m)^-n) / r_m
```

- Discount rate: your cost of capital. If the investment is debt-financed, never below the borrowing rate.
- Hurdle rate: the minimum IRR you accept. Rough bands: stable business 10-15%, growth investment 20-25%, high risk 30%+.
- Run NPV for anything material in size or longer than 12 months; ROI alone ignores timing.
- Use EAV to compare options with different horizons.

## Return and payback

```
ROI (over horizon)  = (sum of net inflows - sum of net outflows) / sum of net outflows      (monthly net flows)
simple payback      = month in which cumulative net cash turns non-negative (interpolated)
discounted payback  = same on discounted flows
hire payback        = (loaded salary + onboarding) / annual revenue or saving attributable to the hire
```

Simple payback rule of thumb: under 3 years for most small and mid-size business investments; payback at 80%+ of the useful life is marginal; beyond the useful life it never pays back.

## Scenarios

| Case | Default |
|---|---|
| Base | the user's projections |
| Upside | benefits +20% |
| Conservative downside | benefits start 6 months later, all costs +30%, benefits -20% |
| Break-even | the benefit level (share of plan) at which NPV = 0 |
| Probability-weighted NPV | weights 0.3 downside / 0.5 base / 0.2 upside unless the user gives better ones |

## Housing

```
mortgage payment    M = P x r(1+r)^n / ((1+r)^n - 1),   r = annual rate / 12, n = years x 12
balance after k     B_k = P(1+r)^k - M((1+r)^k - 1) / r
PITI                = M + property tax / 12 + insurance / 12  (+ HOA, + mortgage insurance)
effective rent      = gross rent x (1 - vacancy) x (1 - management fee)
net monthly cost    = PITI + HOA + owner utilities + maintenance reserve - sum of effective rents
                      (negative = positive cash flow)
maintenance reserve = annual % of price / 12   (default 1%/yr; 2% for older property)
renovation per month (for comparison only) = renovation total / (horizon years x 12)
cap rate            = net operating income / (price + closing + renovations)   (NOI excludes mortgage P&I)
cash-on-cash        = annual pre-tax cash flow / cash invested (down + closing + renovations + reserves)
equity at year N    = value_N - balance_N,   value_N = price x (1 + appreciation)^N
own vs keep renting = (equity_N - selling costs - upfront cash - cumulative net cost)
                      - (upfront cash x ((1 + alt return)^N - 1) - cumulative current housing cost)
```

Worked check: 680,000 borrowed at 6.5% over 30 years gives M of about 4,298 per month.

The comparison with renting is simplified on purpose: monthly cost differences are not reinvested, and taxes are excluded. State both simplifications in the report.

## Tax effects (estimate only)

Interest deductibility, depreciation of a rented portion, recapture on sale and limits on deductions depend on the jurisdiction and change over time. Model them only when the user supplies the rule and rates (for example as `tax.adjustment_monthly`), label the number an estimate, and tell the user to verify it with an accountant. A generic depreciation form:

```
building basis      = price - land value
rented fraction     = rented floor area / total floor area
annual depreciation = building basis x rented fraction / recovery period (years, per local law)
```

## Refinance

```
monthly saving      = current payment - new payment
break-even months   = closing costs / monthly saving
```

It pays only if you keep the loan longer than the break-even. A longer new term can lower the payment and still raise total interest; show both.

## Sensitivity set

| Variable | Stress |
|---|---|
| Interest rate | +1 point, +2 points |
| Rent or revenue | -10%, -20% |
| Vacancy | 2x baseline |
| Renovation or capex | +30% |
| Appreciation | 0%, -2% |
| Maintenance | 2% of price per year |

Report the three variables the decision is most sensitive to; those are the ones that flip it.
