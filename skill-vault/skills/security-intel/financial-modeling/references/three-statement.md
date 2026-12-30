# Integrated three-statement model

Income statement (IS), balance sheet (BS) and cash flow statement (CF) linked so that one assumption change flows through all three and every check stays at zero.

## Contents

- [Tab map](#tab-map)
- [Core linkages](#core-linkages)
- [Statement structures](#statement-structures)
- [Supporting schedules](#supporting-schedules)
- [Tax and loss carryforward](#tax-and-loss-carryforward)
- [Sign conventions](#sign-conventions)
- [Circularity](#circularity)
- [Checks tab](#checks-tab)
- [Scenarios](#scenarios)
- [Margins and credit metrics (on request)](#margins-and-credit-metrics-on-request)
- [Completing an existing template](#completing-an-existing-template)
- [Extracting historicals from filings](#extracting-historicals-from-filings)
- [Formatting](#formatting)

## Tab map

Templates name tabs differently; map them before touching a cell.

| Common tab names | Contents |
|---|---|
| Assumptions, Inputs, Drivers | Driver assumptions, scenario selector, currency and units |
| IS, P&L, Income Statement | Income statement |
| BS, Balance Sheet | Balance sheet |
| CF, CFS, Cash Flow | Cash flow statement |
| WC, Working Capital | Receivables, inventory, payables schedule |
| DA, D&A, PP&E | Fixed asset roll-forward and depreciation |
| Debt, Debt Schedule | Tranches, draws, repayments, interest |
| NOL, Tax, DTA | Loss carryforward and deferred tax asset |
| Checks, Audit, Validation | Every integrity test and the master check |

Flow is normally Assumptions -> schedules -> IS -> BS -> CF -> BS cash. Default horizon: 3-5 historical years (A) and 5 projected years (E), labelled FY2025A, FY2026E and so on, with a visible border between actuals and estimates.

## Core linkages

```
Balance sheet:        Assets = Liabilities + Equity
Net income:           IS net income -> first line of CF operations
Cash flow:            Change in cash = CFO + CFI + CFF
Cash tie-out:         CF ending cash = BS cash
Monthly vs annual:    closing cash (monthly build) = closing cash (annual build)
Retained earnings:    prior RE + net income - dividends = ending RE
Paid-in capital:      prior APIC + share-based compensation + equity issued (net) - buybacks = ending APIC
Equity raise:         change in common stock + APIC from issuance = equity issuance in CFF
Opening equity:       equity raised at formation = opening equity of year 1
```

Share-based compensation (SBC) is an expense in the IS, a non-cash add-back in CFO, and a credit to paid-in capital. It does not go through retained earnings; adding it to the RE roll-forward double counts equity.

Gross profit is computed from net revenue (gross revenue less returns, allowances and discounts), never from gross revenue.

## Statement structures

**Income statement**

```
Net revenue                        growth %
(-) Cost of revenue                % of net revenue
= Gross profit                     gross margin %
(-) Sales and marketing            % of net revenue
(-) General and administrative     % of net revenue
(-) Research and development       % of net revenue
(-) Share-based compensation       % of net revenue
(-) Depreciation and amortisation  from DA schedule
= EBIT                             EBIT margin %
EBITDA = EBIT + D&A                EBITDA margin %
(-) Interest expense               from debt schedule
= Pre-tax income (EBT)
(-) Loss carryforward used         from NOL schedule (reduces taxable income only)
= Taxable income
(-) Taxes = MAX(0, taxable income x tax rate)
= Net income                       net margin %
```

Operating expenses are driven as a percentage of revenue, never of gross profit.

**Balance sheet**

```
Cash (from CF ending cash)
Accounts receivable (WC)
Inventory (WC)
Total current assets
PP&E, net (DA schedule)
Deferred tax asset, loss carryforward (NOL schedule)
Total non-current assets
Total assets

Accounts payable (WC)
Current portion of debt (Debt)
Total current liabilities
Long-term debt (Debt)
Total liabilities

Common stock and paid-in capital (equity roll-forward)
Retained earnings (RE roll-forward)
Total equity
CHECK: assets - liabilities - equity = 0
```

**Cash flow statement**

```
CFO
  Net income (link IS)
  + D&A (link DA)
  + Share-based compensation (link IS)
  - Increase in deferred tax asset (link NOL)
  - Increase in receivables (link WC)
  - Increase in inventory (link WC)
  + Increase in payables (link WC)
CFI
  - Capital expenditure (link DA)
CFF
  + Debt issued, - debt repaid (link Debt)
  + Equity issued (link equity roll-forward)
  - Dividends paid (link RE roll-forward)
Net change in cash; beginning cash = prior ending cash; ending cash -> BS cash
```

## Supporting schedules

**Working capital**

```
DSO = receivables / revenue x 365        receivables = revenue x DSO / 365
DIO = inventory / COGS x 365             inventory = COGS x DIO / 365
DPO = payables / COGS x 365              payables = COGS x DPO / 365
Net working capital = receivables + inventory - payables
Change in NWC = current NWC - prior NWC
```

**Fixed assets**

```
Beginning gross PP&E + capex = ending gross PP&E
Beginning accumulated depreciation + depreciation = ending accumulated depreciation
Net PP&E = gross PP&E - accumulated depreciation
```

**Debt**

```
Beginning balance + new borrowing - repayment = ending balance
Interest = beginning balance x rate   (or average balance with iterative calculation, see Circularity)
```

Every roll-forward: opening balance = prior closing balance; beginning + additions - deductions = ending; the schedule total ties to the statement line.

## Tax and loss carryforward

```
Beginning loss balance (first modelled year of a new business = 0)
+ Loss generated = IF(EBT < 0, -EBT, 0)
- Loss used = IF(EBT > 0, MIN(beginning balance, EBT x utilisation cap), 0)
= Ending loss balance (never negative)

Taxable income = MAX(0, EBT - loss used)
Taxes = taxable income x statutory rate
DTA = ending loss balance x tax rate;  change in DTA flows through CFO
```

The utilisation cap is jurisdiction-specific (some regimes cap annual use at a percentage of taxable income, others allow full offset, others expire losses after a set number of years). Put the cap and the expiry rule in Assumptions with a source comment; do not hard-code one country's rule.

## Sign conventions

| Section | Item | Sign |
|---|---|---|
| CFO | D&A, SBC | Positive (add-back) |
| CFO | Increase in receivables or inventory | Negative (use of cash) |
| CFO | Increase in payables | Positive (source of cash) |
| CFI | Capex | Negative |
| CFF | Debt issued / repaid | Positive / negative |
| CFF | Dividends | Negative |

Follow a template's own convention if it differs, consistently.

## Circularity

Interest -> net income -> cash -> debt balance -> interest is circular. Default: compute interest on the beginning balance, which removes the loop. If average-balance interest is required, enable iterative calculation (maximum 100 iterations, maximum change 0.001) and add a circuit-breaker toggle in Assumptions that switches interest to the beginning balance when set to 1, so a corrupted loop can be reset.

## Checks tab

One section per category, each returning `OK` or `FAIL`, aggregated into a master check cell (for example `=IF(COUNTIF(B5:B20,"FAIL")=0,"ALL CHECKS PASS","ERRORS - SEE BELOW")`). Show component values next to each check for debugging.

1. Currency and units declared in Assumptions; every tab uses the same scale.
2. Balance sheet balances in every period.
3. Cash ties to BS; monthly closing cash equals annual closing cash; CF net income equals IS net income; D&A, SBC, working-capital changes and capex tie to their schedules.
4. Retained earnings and paid-in capital roll forward with zero difference.
5. Receivables, inventory and payables tie to BS; DSO, DIO, DPO inside a stated reasonable range.
6. Total debt ties to BS (current + long-term); interest ties to IS.
7. Equity issuance in CFF equals the paid-in capital increase; formation equity equals opening equity.
8. Loss carryforward: opening balance rule, never negative, generated only when EBT < 0, use within the cap, DTA ties to BS, tax is zero when taxable income is zero or negative.
9. Scenario hierarchy (see below).
10. Formula integrity: no hard-coded numbers in projection rows, identical formulas across projection columns, no error values.
11. Credit thresholds if covenants are known (flag green, amber, red).

Check rows use a number format that shows non-zero differences in red, for example `[Red][<>0]0.00;[Red][<>0](0.00);0.00`.

## Scenarios

A selector cell in Assumptions (1 downside, 2 base, 3 upside) feeds a consolidation column that pulls the active case with `CHOOSE` or `INDEX`; projection rows reference only the consolidation column. Drivers to sensitise: revenue growth, gross margin, operating expense ratios, DSO/DIO/DPO, capex %, interest rate, tax rate.

Audit every scenario, not only the base:

- the toggle switches all three statements;
- BS balances and cash ties out in each case;
- hierarchy holds: upside > base > downside for net income, EBITDA, free cash flow and margins;
- for leverage the order inverts: upside < base < downside for debt/EBITDA; coverage and liquidity follow upside > base > downside.

## Margins and credit metrics (on request)

Add only when asked or when the template has the rows.

| Metric | Formula |
|---|---|
| Gross / EBITDA / EBIT / net margin | metric / net revenue |
| Total debt / EBITDA | (current + long-term debt) / EBITDA |
| Net debt / EBITDA | (total debt - cash) / EBITDA |
| Interest coverage | EBITDA / interest expense |
| Debt / total capitalisation | total debt / (total debt + equity) |
| Current ratio | current assets / current liabilities |
| Quick ratio | (current assets - inventory) / current liabilities |

Indicative threshold colours (replace with covenant levels when known):

| Metric | Green | Amber | Red |
|---|---|---|---|
| Total debt / EBITDA | < 2.5x | 2.5-4.0x | > 4.0x |
| Net debt / EBITDA | < 2.0x | 2.0-3.5x | > 3.5x |
| Interest coverage | > 4.0x | 2.5-4.0x | < 2.5x |
| Debt / total cap | < 40% | 40-60% | > 60% |
| Current ratio | > 1.5x | 1.0-1.5x | < 1.0x |
| Quick ratio | > 1.0x | 0.75-1.0x | < 0.75x |

Reasonability flags: gross margin < 0% is an error (review COGS); gross margin > 80% or EBITDA margin > 50% needs verification; net margin above gross margin is a formula error.

## Completing an existing template

| Rule | Detail |
|---|---|
| Edit input cells only | Never overwrite a formula unless you intend to replace it; record the original first |
| Paste values only | Pasting with formatting can overwrite formulas and styles |
| Match units | Thousands vs millions vs units, before the first entry |
| Keep sign convention | Expenses positive or negative as the template does |
| Expect temporary errors | `#REF!` and `#DIV/0!` until all inputs exist; trace precedents rather than patching |
| Never delete rows or columns | without checking dependents on every tab |
| Merged cells | Write the value to the top-left cell, then merge and format the range; never write into a merged range as a block. Avoid merging inside data regions. |

Order: map tabs and named ranges -> enter historicals -> verify historical subtotals -> enter drivers -> review outputs -> run checks.

## Extracting historicals from filings

1. Locate the latest annual report and interim reports through the company's investor relations page or the market's public filing system (for US issuers, see the equity-research method's filings-access reference).
2. Identify reporting currency and scale from the statement headers and the accounting-policy note; set the model's currency to match and record it in Assumptions.
3. Pull statements from the audited financial statements section (in a US annual report this is Item 8; in a quarterly report, Item 1).
4. Map line items:

| Filing line | Model line |
|---|---|
| Revenue / net sales | Net revenue |
| Cost of sales | Cost of revenue |
| Selling, general and administrative | S&M and G&A (split from the notes if possible) |
| Depreciation and amortisation | D&A (from the CF statement if embedded in COGS or SG&A) |
| Interest expense, net | Interest |
| Income tax expense | Taxes |
| Cash and equivalents, receivables, inventories, PP&E net | Same |
| Payables, short-term debt, current portion, long-term debt | Same |
| Retained earnings, paid-in capital, total equity | Same |
| Capital expenditure, proceeds from share issuance, debt proceeds and repayments, dividends | CF lines |

5. Pull schedule detail from the notes: debt maturities and rates, PP&E gross and accumulated depreciation and useful lives, segment and geographic revenue, lease obligations.
6. Three years minimum. An annual report usually carries three years of IS and CF but two of BS: take the third BS year from the prior annual report.
7. Verify for each historical year: IS net income = CF net income; BS cash = CF ending cash. Note non-recurring items to normalise.

| Variation | Handling |
|---|---|
| D&A inside COGS or SG&A | Take D&A from the cash flow statement |
| Material "other" lines | Break out from the notes |
| Restatement | Use restated figures; note it in Assumptions |
| Non-calendar fiscal year | Label by fiscal year end (FYE Jan 2026) |
| Non-USD reporting | Model in the reporting currency |

## Formatting

| Element | Format |
|---|---|
| Hard-coded inputs | Blue font |
| Formulas | Black font |
| Links to other sheets | Green font |
| Negative values | Parentheses |
| Currency | No decimals for large figures, two for per-share |
| Percentages | One decimal |
| Multiples | One decimal with x |
| Totals and subtotals | Bold; single border for subtotals, double for grand totals |
| Units row | Under the headers (currency millions, %, x) |
| Historical vs projected | Thin vertical border between them |

Default fills, unless a template or user specifies otherwise: section headers dark blue `#1F4E79` with white bold text; column headers light blue `#D9E1F2`; inputs light grey `#F2F2F2` or white; check rows and key totals medium blue `#BDD7EE`. Font colour says what a cell is; fill says where you are.
