# Financial model conventions

Apply to new models unless the user or the existing file says otherwise. An existing template's conventions always override these.

## Colour roles

| Role | Font colour | Notes |
|---|---|---|
| Hardcoded input, scenario lever | blue `0000FF` | a human typed it |
| Formula, calculation | black | every derived cell is a live formula |
| Link to another sheet in the workbook | green `008000` | |
| Link to another file | red `FF0000` | |
| Key assumption or cell the user must fill | yellow fill `FFFF00` | |

Extended roles when no style guidance exists: grey for static constants, orange for review or caution, light red for error or flag.

## Number formats

- Currency `$#,##0` with the unit in the header (`Revenue ($mm)`).
- Zeros render as `-`, including in percentages: `$#,##0;($#,##0);-`.
- Negatives in parentheses, not a minus sign.
- Percentages `0.0%`, stored as fractions.
- Valuation multiples `0.0x`.
- Years as text.

## Structure

- Every assumption in its own labelled cell, referenced by every formula that uses it.
- Define named ranges for any figure referenced from another sheet, a deck or a memo:
  ```python
  from openpyxl.workbook.defined_name import DefinedName
  wb.defined_names["WACC"] = DefinedName("WACC", attr_text="Inputs!$C$8")
  calc["D30"] = "=D29/WACC"
  ```
- Lock row positions before writing formulas: define all section rows, write headers, labels, dividers and blank rows first, then formulas. Inserting a header after formulas shifts every downstream reference.
- Source every hardcode as you create it, never later: a cell comment such as `Source: annual report FY2024, p.47, revenue line`. Never write "TODO: add source".
- Raw historicals, user-flexed drivers and current market data are the only permitted hardcodes.

## Checks tab

Add a `Checks` sheet that surfaces TRUE or FALSE for each tie-out:

- balance sheet balances (assets = liabilities + equity)
- cash flow ties to the period-over-period change in cash
- sum of parts ties to the consolidated total
- no hardcodes hiding inside calculation ranges

```python
chk = wb.create_sheet("Checks")
chk["A2"] = "Balance sheet balances"
chk["B2"] = "=ABS(BS!D20-BS!D21-BS!D22)<0.01"
```

## Sensitivity tables

- Use an odd number of rows and columns (5x5 or 7x7) so there is a true centre cell.
- The centre row and column headers equal the model's actual inputs, so the centre cell equals the base-case output. That equality is the sanity check.
- Highlight the centre cell (light blue fill `BDD7EE`, bold).
- Fill every cell with a full recalculation formula, built in a loop, never an approximation.
- `=TABLE` data tables are not supported; write explicit formulas.

## Layout (banker style, optional)

- Hide gridlines; use horizontal borders above totals across the relevant columns.
- Section headers as merged cells with dark fill and white text. When merging, set the value on the top-left cell and style the whole range separately.
- Column labels for numbers right-aligned, row labels left-aligned; indent sub-items under their parent line.
- Totals are simple sums of the cells directly above.
- Do not put borders around every filled cell; separate sections with whitespace.

## Pacing on large models

For a DCF, three-statement or LBO model, stop after each block and show the user the intermediate result before building on it: inputs, then revenue and top line, then free cash flow schedule, then discount rate inputs, then the equity bridge, and only then the sensitivity tables. A wrong margin caught early saves rebuilding everything downstream.
