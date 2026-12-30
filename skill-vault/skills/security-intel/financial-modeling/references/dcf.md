# Discounted cash flow (DCF) model

Unlevered free cash flow projected for 5-10 years, discounted at WACC, plus a terminal value, bridged from enterprise value to value per share, with scenario cases and fully recalculating sensitivity tables.

## Contents

- [Workbook architecture](#workbook-architecture)
- [Build sequence with checkpoints](#build-sequence-with-checkpoints)
- [Revenue, costs and free cash flow](#revenue-costs-and-free-cash-flow)
- [Cost of capital](#cost-of-capital)
- [Discounting and terminal value](#discounting-and-terminal-value)
- [Enterprise value to equity value](#enterprise-value-to-equity-value)
- [Scenario blocks and the consolidation column](#scenario-blocks-and-the-consolidation-column)
- [Sensitivity tables](#sensitivity-tables)
- [Variations by company type](#variations-by-company-type)
- [Most common errors](#most-common-errors)
- [Validation](#validation)
- [Troubleshooting](#troubleshooting)

## Workbook architecture

Two sheets:

1. **DCF**: header and case selector, market data, scenario assumption blocks, historical and projected financials, free cash flow build, discounting, valuation summary, and the sensitivity tables at the bottom of the same sheet.
2. **WACC**: cost of equity, cost of debt, capital structure weights, WACC.

File name: `[Ticker]_DCF_Model_[YYYY-MM-DD].xlsx`.

Plan every section's row position before writing any formula: write all headers and labels first, then section dividers and blank rows, then formulas against the locked rows. Inserting a header after formulas exist shifts references and produces `#REF!` or, worse, silently wrong links.

DCF sheet layout:

```
1  [Company] DCF Model
2  Ticker | Date | Fiscal year end | Currency and units
4  Case selector (1 = Bear, 2 = Base, 3 = Bull)
5  Case name  =CHOOSE(selector,"Bear","Base","Bull")
   MARKET DATA (not case dependent): price, diluted shares, market cap, net debt
   BEAR / BASE / BULL ASSUMPTION BLOCKS + consolidation column
   HISTORICAL AND PROJECTED FINANCIALS
   FREE CASH FLOW BUILD
   DISCOUNTING AND TERMINAL VALUE
   VALUATION SUMMARY
   SENSITIVITY TABLES (three, stacked, one or two blank rows apart)
```

Borders: thick around each major section (key inputs, assumptions, cash flow projection, terminal value, valuation summary, each sensitivity table); medium between sub-sections; thin around data tables; none between cells inside a table.

## Build sequence with checkpoints

Stop and show the user after each step; a wrong margin found after the sensitivities are built means rebuilding everything downstream.

1. **Inputs.** Revenue history, margins, diluted shares, net debt or net cash, price. Confirm before projecting. Validate: net debt vs net cash sign, diluted share count after recent buybacks or issuance, margins consistent with the business model, tax rate equal to the local statutory or normalised effective rate.
2. **Historical analysis (3-5 years).** Revenue CAGR and drivers, gross / EBIT / FCF margin trend, D&A and capex as % of revenue, NWC change as % of revenue change, ROIC trend. Show a summary block.
3. **Revenue projection.** Show the top line and growth rates; confirm.
4. **Free cash flow build.** Show the full schedule; confirm the logic.
5. **WACC.** Show inputs and calculation; confirm.
6. **Terminal value, discounting and bridge.** Show EV -> equity -> per share; confirm.
7. **Sensitivity tables.** Center cells equal the model output.
8. **Recalculate and validate** (see Validation).

## Revenue, costs and free cash flow

```
Revenue(t) = Revenue(t-1) x (1 + growth(t))          growth shown on its own row
Gross profit = revenue x gross margin
S&M, R&D, G&A = revenue x % (operating leverage: % declining as revenue scales)
EBIT = gross profit - total opex
Taxes = EBIT x tax rate
NOPAT = EBIT - taxes
(+) D&A          = revenue x D&A %
(-) Capex        = revenue x capex %   (state the maintenance vs growth split)
(-) Change in NWC = (revenue(t) - revenue(t-1)) x NWC % of revenue change
= Unlevered free cash flow = NOPAT + D&A - capex - change in NWC
```

Growth framework: years 1-2 reflect near-term visibility (guidance, backlog, consensus), years 3-4 moderate toward the industry rate, the final years approach the terminal rate. A positive NWC change is a use of cash; negative is a release.

## Cost of capital

```
Cost of equity = risk-free rate + beta x equity risk premium (+ size or country premium if used, sourced)
After-tax cost of debt = pre-tax cost of debt x (1 - marginal tax rate)
WACC = E/(D+E) x cost of equity + D/(D+E) x after-tax cost of debt
```

| Input | Source rule |
|---|---|
| Risk-free rate | Yield on the long-dated government bond in the currency of the cash flows, with its date |
| Beta | Regression beta (state window and index) or an industry beta unlevered and relevered at the target structure: beta_L = beta_U x (1 + (1 - t) x D/E) |
| Equity risk premium | State the source and date; add a country risk premium only with a sourced figure |
| Pre-tax cost of debt | Yield on the company's traded debt, rating-implied spread over the risk-free rate, or interest expense / average debt as a last resort |
| Weights | Market value of equity; market (or book as proxy) value of debt; prefer the long-run target structure |

Net cash companies: use a debt weight of zero (WACC = cost of equity) rather than a negative weight, and add the net cash in the bridge. Indicative ranges, local market overrides: large stable companies 7-9%, growth companies 9-12%, high growth or high risk 12-15%. Document every input with a source comment on the WACC sheet.

## Discounting and terminal value

Mid-year convention: cash flows arrive mid-period, so discount periods are 0.5, 1.5, 2.5, ...; discount factor = 1 / (1 + WACC)^period. Use end-of-period (1, 2, 3, ...) only if the user asks, and say which.

Projection length: 5 years standard, 7-10 for high growth with a long runway, 3 for mature and stable businesses.

**Perpetuity growth (Gordon):**

```
Terminal FCF = final-year FCF x (1 + g)          (normalise the final year: capex >= D&A, steady-state margin)
Terminal value = terminal FCF / (WACC - g)       requires g < WACC
```

g at or below long-run nominal GDP growth of the cash-flow currency and not above the risk-free rate. Indicative: conservative 2.0-2.5%, moderate 2.5-3.5%; above that only for durable market leaders with a stated reason.

**Exit multiple:** terminal value = final-year EBITDA x exit multiple from trading or transaction comparables (source it). Cross-check the two methods: the implied perpetual growth of the exit-multiple value and the implied multiple of the perpetuity value should both be plausible.

Discount period for the terminal value: with mid-year discounting, discount a perpetuity-growth terminal value at N - 0.5 (its flows are mid-year too) and an exit-multiple terminal value at N (a sale at year end). State the choice in a comment.

Sanity check: PV of terminal value typically 50-70% of EV. Above 75% the answer rests on the perpetuity; below 40% check for over-conservative terminal assumptions.

## Enterprise value to equity value

```
Sum of PV of projected FCF
+ PV of terminal value
= Enterprise value
- Total debt (including finance leases if FCF is before lease payments)
+ Cash and equivalents (net of trapped or operating cash if material)
- Minority interest, preferred equity, pension deficit, other debt-like items
+ Non-consolidated stakes at fair value
= Equity value
/ Diluted shares (treasury-stock method for options; include RSUs and in-the-money convertibles)
= Implied value per share;  implied upside = value / price - 1
```

## Scenario blocks and the consolidation column

Each case has its own block: a merged section header (BEAR CASE ASSUMPTIONS), a column header row with the projection years (mandatory: without it nobody can tell which value is which year), and data rows across the years: revenue growth, EBIT margin, tax rate, D&A %, capex %, NWC % of revenue change, terminal growth, WACC.

A consolidation ("Selected case") column or block pulls the active case:

```
=CHOOSE($B$4, bear_cell, base_cell, bull_cell)      (stacked case blocks, e.g. =CHOOSE($B$4,E14,E22,E30))
or =INDEX($B12:$D12, 1, $B$4)                     (only when the three case values sit side by side)
```

Projection formulas reference only the consolidation cells, for example revenue `=E29*(1+$F$12)`. Do not scatter nested IFs through the projections; the consolidation block is the single place scenario logic lives.

Case design: Bear = low end of historical growth, margin compression or no expansion, higher WACC, lower terminal growth, higher capex. Base = guidance or consensus growth, moderate operating leverage, market-implied WACC, GDP-aligned terminal growth. Bull = high-end growth, larger margin expansion, lower WACC, higher terminal growth, lower capex intensity.

## Sensitivity tables

Three tables at the bottom of the DCF sheet, each returning implied value per share:

1. WACC (rows) x terminal growth (columns)
2. Revenue growth x EBIT margin
3. Beta x risk-free rate (or WACC x exit multiple when the exit method is used)

Rules:

- Odd dimensions, 5x5 standard (7x7 if asked), so there is a true center.
- Axes symmetric around the model's actual inputs: `[base - 2*step, base - step, base, base + step, base + 2*step]`.
- Center cell output must equal the model's implied value per share; highlight it (medium blue `#BDD7EE`, bold). If it does not match, the table is wired wrong.
- Every cell holds a formula that recomputes the full DCF for its row and column values (mixed references such as `$A88` and `B$87`). Write them in a loop with openpyxl.
- Do not use the spreadsheet's Data Table feature (it needs manual interaction and does not survive headless generation), linear approximations such as `=B88*(1+(0.096-0.116))`, placeholder notes, or blank cells.
- Every cell should differ, and values must move in the expected direction (higher WACC lowers value).

Pattern for one cell (WACC from `$A88`, growth from `B$87`):

```
=( SUMPRODUCT(FCF_row, 1/(1+$A88)^period_row)
   + (final_FCF*(1+B$87)/($A88-B$87)) / (1+$A88)^(N-0.5)
   - net_debt ) / diluted_shares
```

For the revenue growth x margin table, the cell must rebuild revenue, EBIT and FCF for each combination; a helper block per table row is acceptable if a single-cell formula becomes unreadable.

## Variations by company type

| Type | Adjustments |
|---|---|
| High-growth technology | 7-10 year projection, 20-30% initial growth fading, margin expansion with a stated path, higher WACC, model unit economics (users, ARPU) |
| Mature, stable | 3-5 years, GDP plus 1-3% growth, stable margins, lower WACC, focus on cash generation and capital allocation |
| Cyclical | Model through a cycle, normalise margins at mid-cycle, show trough and peak cases, beta adjusted for cyclicality; never capitalise peak earnings |
| Multi-segment | Separate DCF per segment, then sum of the parts less holding costs |

## Most common errors

1. Formula row references off after headers were inserted. Lock the layout first.
2. Hard-coded inputs without source comments. Add the comment as each value is entered.
3. Simplified or empty sensitivity tables. Every cell is a full recalculation.
4. Scenario references pointing at the wrong block. Test by flipping the selector.
5. No borders and no font-colour distinction. Not reviewable.

Also: book and market values mixed in the weights; equity beta used where an unlevered beta was needed; tax not applied to cost of debt; stale risk-free rate; net cash treated as debt; terminal growth above WACC or above nominal GDP; terminal margin inconsistent with steady state; wrong terminal discount period; opex driven off gross profit; D&A and capex out of line with the business; tax rate changing between years without reason.

## Validation

```bash
D=<directory of this skill>
python3 <xlsx skill dir>/scripts/recalc.py model.xlsx 30     # status must be "success", total_errors 0
python3 "$D/scripts/validate_dcf.py" model.xlsx               # PASS required; read every warning
```

`validate_dcf.py` checks: DCF and WACC sheets present; workbook recalculated (cached values exist); no error values; every terminal growth label on the DCF sheet (one per scenario block) below the WACC of its own block, or the WACC sheet's result; WACC within 5-20%; PV of terminal value 40-75% of EV. Avoid reference unions such as `INDEX((A1,B1,C1),...)`: the headless recalculation engine does not parse them. It does not check the sensitivity center: confirm by hand that each center cell equals the valuation summary's value per share.

Spot checks before delivery: one FCF formula references the right assumption rows; changing the selector updates the consolidation column and the output; revenue formulas reference the consolidation column, not nested IFs.

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `#REF!` | Rows inserted after formulas | Rebuild with the locked layout |
| `#DIV/0!` | Empty or zero divisor in early periods | Guard with `IF(divisor=0,0,num/divisor)` and find the empty input |
| `#VALUE!` | Text in a numeric input | Re-enter as a number |
| Value far too high | TV > 80% of EV, g >= WACC, optimistic growth or margins | Revisit terminal and margin assumptions |
| Value far too low | Net cash entered as debt, WACC too high, terminal too low | Check the bridge sign and WACC inputs |
| Case selector does nothing | Consolidation formulas not referencing the selector, relative reference to it | Use an absolute reference to the selector and test each case |
