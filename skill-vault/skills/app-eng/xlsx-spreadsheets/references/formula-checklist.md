# Formula verification checklist

Run this before building a full grid and again before delivery. `recalc.py` proves formulas evaluate; this list proves they point at the right cells.

## Before filling a grid

- [ ] Write 2-3 formulas first, recalculate, and read the values. Confirm they match a hand calculation.
- [ ] Test on 2-3 cells before applying a formula to a whole range.
- [ ] Confirm every cell a formula depends on exists and holds the type you expect (number, not text).
- [ ] Test edge cases: zero, negative and very large values.

## Column and row mapping

- [ ] Column letters match the index: column 64 is `BL`, not `BK`. Compute with `openpyxl.utils.get_column_letter(n)`, do not count by hand.
- [ ] Excel rows are 1-indexed. A DataFrame row at position 5 (0-indexed, with a header row written) lives in Excel row 7 when the header occupies row 1: header offset plus zero-index offset.
- [ ] Period columns can sit far to the right (fiscal-year data often starts past column 50). Look up the header instead of assuming a column.
- [ ] Search every occurrence of a label, not only the first match; duplicates (subtotals, restated rows) are common.

## Data hygiene

- [ ] Null handling: check missing values with `pd.notna()` before writing; an empty source cell becomes a formula that reads 0 or `""`.
- [ ] Division: guard denominators that can be zero (`=IF(B5=0,0,A5/B5)` or `IFERROR`), but do not use `IFERROR` to hide a wrong reference.
- [ ] Cross-sheet references use `Sheet1!A1`; a name with a space needs quotes: `'Sheet 1'!A1`.
- [ ] Units are named in headers (`Revenue ($mm)`) and consistent across the references that feed a formula.

## After recalculation

- [ ] `recalc.py` shows `total_errors: 0` and the expected `total_formulas`.
- [ ] Open the file twice, `data_only=False` (formulas intact) and `data_only=True` (values present), and check both for the key cells.
- [ ] No unintended circular references.
- [ ] Formulas are consistent across every projection period; scan each row for one cell that differs from its neighbours.
- [ ] Totals equal the sum of the cells above them, and grand totals tie to the source.

## Reading `recalc.py` output

```json
{
  "status": "success",
  "total_errors": 0,
  "total_formulas": 42,
  "error_summary": {
    "#REF!": {"count": 2, "locations": ["Sheet1!B5", "Sheet1!C10"]}
  }
}
```

| Error | Usual cause |
|---|---|
| `#REF!` | deleted or invalid reference; row or column removed without `xlsx_restructure.py` |
| `#DIV/0!` | unguarded zero denominator |
| `#VALUE!` | text where a number is needed; unquoted sheet name with a space |
| `#NAME?` | unknown function, missing `_xlfn.` prefix, or a spilling function LibreOffice cannot evaluate |
| `#N/A` | lookup without a match |
