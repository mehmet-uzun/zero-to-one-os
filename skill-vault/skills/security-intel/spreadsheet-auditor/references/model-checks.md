# Model integrity checks

Run these only for the `model` scope, after the formula-level checks. Identify the model type first (DCF, LBO, 3-statement, merger, comps, custom). If the balance sheet does not balance, quantify the gap per period and trace where it first breaks; nothing downstream is trustworthy until that is explained.

## Structure

| Check | Look for |
|---|---|
| Input and formula separation | Inputs in labelled cells, not buried in calculations |
| Colour roles | Blue input, black formula, green link to another sheet, red link to another file (or the workbook's own legend), applied consistently. Colour is evidence of intent: a blue cell holding a formula, or a black cell holding a typed number, is a finding |
| Tab flow | Assumptions, then statements, then valuation |
| Period headers | Same dates and period order on every tab; periods in the same columns across tabs |
| Units | Thousands, millions and actuals not mixed; percentages stored as fractions |
| Named ranges | Figures referenced from other sheets are named or at least consistently addressed; names point at the intended cells |

## Balance sheet

| Check | Test |
|---|---|
| Balances | Assets = Liabilities + Equity in every period, with a tolerance (for example 0.01) |
| Retained earnings roll | Prior RE + Net income - Dividends = Current RE |
| Goodwill and intangibles | Flow from the acquisition assumptions (M&A) |

## Cash flow

| Check | Test |
|---|---|
| Cash tie-out | Cash-flow ending cash = balance sheet cash, every period |
| Sums | CFO + CFI + CFF = change in cash |
| D&A | Same on cash flow and income statement |
| CapEx | Matches the PP&E roll-forward |
| Working capital | Sign of each change matches the balance sheet movement (an increase in receivables is a cash outflow) |

## Income statement

Revenue ties to segment or product detail. Tax expense = pre-tax income x rate (allow for deferred tax). Share count ties to the dilution schedule.

## Circular references

Interest, debt balance, cash and interest again is a common intentional loop. If intentional, confirm an iteration toggle exists and that switching it off yields a stable result. If unintentional, trace the loop and name the cell where to break it. A recalc copy showing `Err:522` or `Err:523` is a circularity signal.

## Reasonableness

| Flag | When |
|---|---|
| Growth | Over 100 percent revenue growth with no explanation |
| Margins | Far outside plausible range for the business |
| Terminal value | More than about 75 percent of DCF enterprise value (yellow flag) |
| Hockey stick | Out-year ramp with no driver |
| Compounding | A line compounds to an absurd size by year 10 |
| Edge cases | Zero or negative growth, negative EBITDA, leverage below zero break the model |

## Checks tab and sensitivity tables

- If a `Checks` sheet or check cells exist, read their cached TRUE/FALSE results; any FALSE is critical. Also test whether the checks themselves are meaningful (a check hardwired to TRUE, or comparing a cell to itself, proves nothing).
- A sensitivity table has an odd number of rows and columns; the centre cell must equal the base case output and its axis headers must equal the model's live inputs. Every cell should be a full recalculation, not an approximation or a pasted value.

## Model-type specific bugs

**DCF:** discount factor applied to the wrong period (mid-year versus end-year); terminal value not discounted back; WACC built on book instead of market values; free cash flow containing interest (should be unlevered); tax shield counted twice.

**LBO:** debt paydown disagrees with the cash-sweep rule; PIK interest not accruing to principal; management rollover missing from returns; exit multiple applied to the wrong EBITDA (LTM versus NTM); fees not deducted from day-one equity.

**Merger:** accretion or dilution on the wrong share count (pre versus post deal); synergies not phased; purchase price allocation does not balance; foregone interest on cash missing; fees missing from sources and uses.

**3-statement:** working-capital sign errors; depreciation disagrees with the PP&E schedule; debt maturities disagree with principal payments; dividends above net income without explanation.

## Common spreadsheet mistakes (all types)

- Column letter versus index slips (column 64 is BL, not BK); row offsets between a data frame and the sheet (data frame row 5 is sheet row 6).
- Period columns far to the right of the visible area (fiscal-year data in columns 50+) missed by a range that stops early.
- Lookups that take the first of several matches; lookups on unsorted data with approximate match.
- Division by zero unguarded; blank cells treated as zero in averages.
- Sign convention: cash outflows mixed positive and negative.
- Macro-driven calculations cannot be audited from formulas; say so.
