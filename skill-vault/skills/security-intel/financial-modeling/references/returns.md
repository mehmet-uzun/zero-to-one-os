# Returns analysis (IRR / MOIC)

Quick, auditable sponsor-return math for sizing a deal, stress-testing assumptions, or an investment committee exhibit. Use the full [LBO model](lbo.md) when a debt waterfall and a balance sheet are needed; use this when an entry-to-exit bridge is enough.

## Inputs

| Block | Inputs |
|---|---|
| Entry | Entry EBITDA (LTM or NTM, say which), entry multiple, entry EV, net debt at close, equity cheque, transaction fees and expenses (typically 2-4% of EV) |
| Financing | Senior debt (x EBITDA, rate, amortisation), subordinated or mezzanine debt, total leverage at entry, equity contribution, management rollover and co-invest |
| Operations | Revenue growth, EBITDA margin path, capex % of revenue, working-capital change, debt paydown schedule |
| Exit | Hold period, exit multiple, exit EBITDA (computed), exit fees |

## Base case

| Metric | Formula |
|---|---|
| Entry EV | entry EBITDA x entry multiple |
| Equity invested | entry EV - net debt at close + fees paid by equity |
| Exit EBITDA | entry EBITDA grown by the operating case |
| Exit EV | exit EBITDA x exit multiple |
| Net debt at exit | from the paydown schedule |
| Exit equity | exit EV - net debt at exit - exit fees |
| MOIC | (exit equity + interim distributions) / equity invested |
| IRR | `IRR` over the dated cash-flow row (or `XIRR` with dates): year 0 = -equity invested, interim dividends positive, exit year = +exit equity |

Show gross and, where relevant, net of fees and carried interest. Dividend recaps and interim distributions raise IRR materially relative to MOIC; include them when planned.

## Value-creation attribution

```
EBITDA growth      = (exit EBITDA - entry EBITDA) x exit multiple
Multiple change    = (exit multiple - entry multiple) x entry EBITDA
Deleveraging       = net debt at entry - net debt at exit
Fees and leakage   = - (entry fees borne by equity + exit fees)
Total equity gain  = exit equity - equity invested
```

Reconciliation check (must be zero): `growth + multiple + deleveraging + fees - (exit equity - equity invested)`. The first two terms sum exactly to exit EV - entry EV, so the bridge closes without a residual. Express each component in currency and as a share of total gain; divide by equity invested to show it in MOIC turns.

## Sensitivity tables (5x5, center = base case)

1. Entry multiple x exit multiple (fixed growth and leverage)
2. EBITDA growth x exit multiple (fixed entry)
3. Leverage at entry x exit multiple (fixed entry and growth)
4. Hold period x exit multiple

Axes symmetric around the base inputs; the center cell equals the base-case IRR and MOIC and is highlighted; each cell is a full recalculation formula. Show IRR and MOIC either in two paired grids or as "IRR / MOIC" text built from two formula cells. Colour scale for readability is optional; keep the palette restrained.

## Scenarios

| | Bull | Base | Bear |
|---|---|---|---|
| Revenue CAGR | | | |
| Exit EBITDA margin | | | |
| Exit multiple | | | |
| Exit EBITDA | | | |
| MOIC | | | |
| IRR | | | |

Hierarchy check: bull > base > bear for MOIC and IRR.

## Notes

- Management rollover and co-investment change the sponsor cheque; ask.
- Transaction structure (asset vs share purchase, step-up of tax basis where a jurisdiction allows it) changes after-tax cash flows; model it only with the jurisdiction's rule sourced.
- Output: Assumptions tab, returns calculation, the four sensitivity grids, scenario summary, and a one-page summary for the committee deck.
