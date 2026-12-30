# Approved cleaning playbook

## 1. Detect (read-only)
| Issue | Look for |
|---|---|
| Whitespace | leading, trailing, double spaces |
| Casing | `usa` / `USA` / `Usa` in categorical columns |
| Number as text | `$`, `,`, `%` inside numeric cells; 98% numeric column with a few text entries |
| Dates | mixed formats in one column; timezone-naive values |
| Duplicates | exact rows and near duplicates (case or whitespace differences) |
| Blanks | empty cells in otherwise populated columns |
| Encoding | mojibake (`Ã©`, `â€™`), non-printing characters |
| Errors | `#REF!`, `#N/A`, `#VALUE!`, `#DIV/0!` |
| Silent nulls | `N/A`, `null`, `-1`, `9999` used as unknown |

## 2. Issue table (shown before any change)
| Column | Issue | Count | Proposed fix | Confidence |
|---|---|---|---|---|

## 3. Apply in fixed order
Whitespace, then casing, then number-as-text, then dates, then duplicates. After each category show a before/after sample and wait for confirmation before the next. Destructive steps (removing duplicates, filling blanks, overwriting originals) need their own explicit confirmation.

## 4. Transparency rules
- Spreadsheets: write the cleaned value as a formula in an adjacent helper column (`=TRIM(A2)`, `=VALUE(SUBSTITUTE(B2,"$",""))`, `=UPPER(C2)`, `=DATEVALUE(D2)`) instead of overwriting. Overwrite in place only when asked, or when no formula exists (mojibake repair). Inside an Office add-in use the host scripting API with `range.formulas`; on a standalone .xlsx use openpyxl and save to a new file.
- Tables: apply cleaning with a logged script on a derived copy; log rule, affected row count and a sample hash, not raw values.
- Add `<col>_was_null` when imputing more than 1%.
- Confirm the uniqueness key before dedup; keep-last for events, keep-first for slowly changing dimensions.
- Final report: before/after counts per category, items intentionally left, DQS before and after.

## 5. Sensitive data
Keep direct identifiers, raw values and full paths out of reports and logs. Tokens are pseudonyms, not anonymization.
