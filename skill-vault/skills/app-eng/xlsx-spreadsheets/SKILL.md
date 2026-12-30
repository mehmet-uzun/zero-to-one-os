---
name: xlsx-spreadsheets
description: "Create, edit or convert spreadsheets (.xlsx/.xlsm/.csv): formulas, formatting, charts, financial models, recalculation. Excel dosyası oluştur, tablo düzenle, formül ekle, finansal model kur."
metadata:
  source: "z2o-vault:core-skills"
  runtime: "antigravity"
---

# XLSX spreadsheets

Build, edit and convert spreadsheet files where the workbook is the deliverable. Formulas stay live, every file is recalculated before delivery, and an existing file's own conventions win over every default here.

## When to use

- The input or output is `.xlsx`, `.xlsm`, `.xltx`, `.csv` or `.tsv`: new workbook, edit, fix, clean, restructure, chart, convert.
- A financial or planning model with inputs, projections, checks and sensitivity tables.
- Insert or delete rows and columns in a workbook that has formulas, tables or merged cells.

## When not to use

- Read-only review or audit of an existing workbook: use `spreadsheet-auditor`.
- The deliverable is a Word file, HTML report, standalone script, database pipeline or a Google Sheets API integration.
- Legacy `.xls` binary: convert first with `python scripts/office/soffice.py --headless --convert-to xlsx old.xls`.

## Requirements

- Python 3 with `openpyxl` and `pandas` (`pip install openpyxl pandas`); `markitdown` is optional for a quick text dump.
- LibreOffice (`soffice`, open source, headless) for `recalc.py` and rendering. Optional `pdftoppm` (Poppler) for visual checks.
- If `soffice` fails only because Unix sockets are blocked, re-run with `OFFICE_ALLOW_SOCKET_SHIM=1` (Linux, needs `gcc`; see `scripts/office/soffice.py`). Never set it by default.
- Script paths below are relative to this skill's directory.

## Choose the tool

| Task | Approach |
|---|---|
| Create or edit with formulas and formatting | `openpyxl` (gotchas below) |
| Bulk data in or out, analysis | `pandas` (`read_excel`, `to_excel`), only into a NEW file |
| Quick look at a sheet | `markitdown file.xlsx` (no cell coordinates, never plan edits from it) |
| Read a model (formulas and values) | two `load_workbook` passes: `data_only=False` and `data_only=True` |
| Workbook from a JSON spec | `python scripts/xlsx_create.py spec.json out.xlsx` |
| Insert/delete rows or columns safely | `python scripts/xlsx_restructure.py` (updates references everywhere) |
| Recalculate and scan for errors | `python scripts/recalc.py out.xlsx [timeout]` |

A DataFrame is not a workbook. Writing a DataFrame over an existing file drops its sheets, formulas, charts and formatting. Write results into the intended ranges with openpyxl.

## Steps

1. Identify the job: create, edit, restructure or convert. For an existing file, first list sheets, designated input cells (distinct font colour, fill or shading), number formats and existing formulas. Match them exactly.
2. Write formulas, never Python-computed results: `ws["B10"] = "=SUM(B2:B9)"`. Put every assumption in its own labelled cell and reference it (`=B5*(1+$B$6)`, never `=B5*1.05`).
3. Lock the layout before writing formulas: decide all section row positions, write headers and labels, then write formulas against the fixed rows.
4. Test 2-3 formulas first and read their values before filling a grid (see [formula-checklist](references/formula-checklist.md)).
5. Save, then recalculate: `python scripts/recalc.py out.xlsx`. The file is rewritten in place and a JSON report comes back. Fix every cell it lists under `error_summary`, then run it again.
6. Prove correctness separately from "no errors": reopen with `data_only=True` and compare key totals with the source data or a hand calculation.
7. Layout or print requested: render to PDF then PNG and look at it (see Verification).
8. For models, add the checks tab and source comments as described in [financial-model](references/financial-model.md).

## Requirements for every output

- One professional font (Arial, Times New Roman, Calibri) throughout unless the user says otherwise.
- Zero formula errors. If you think an error predates you, prove it: load the original with `data_only=True` and read that cell. An error you introduced looks exactly like an inherited one.
- Follow the spec literally: exact tab names, exact headers, the formula the user spelled out.
- Document every assumption and hardcoded number where the reader sees it: a cell comment or an adjacent cell. Format: `Source: <system or document>, <date>, <reference>`. When the number came from the user, say so.
- A workbook you create for others to fill in needs a short legend naming the cells to edit and one example row of realistic values. Never add an example row to a file you were asked to edit.
- Editing an existing file: write only into its designated input cells and leave existing formulas untouched.

## Recalculate (mandatory when the file has formulas)

openpyxl writes formulas as strings with no cached values. Until recalculation, `pandas`, `load_workbook(data_only=True)` and most previewers read every formula cell as `None`.

`recalc.py` output: `status` (`success` or `errors_found`), `total_formulas`, `total_errors`, `error_summary` (up to 100 cells per error type, `locations_truncated` says how many were withheld; trust `total_errors`). JSON with an `error` key means nothing was recalculated and is the only case that exits non-zero. `errors_found` exits 0, so a clean exit is not a clean workbook.

A green recalc proves the formulas evaluate, not that they are right: an off-by-one range or a reference to the wrong row gives a clean file with wrong numbers.

External links: a workbook that links to another file loses those links when re-saved with openpyxl and then recalculated (`='[1]Sheet'!$B$2`: the `[1]` indexes a separate file on disk). `recalc.py` refuses to run in that state; copy the cached values out of the original first. `--force` accepts the loss.

## Choosing formulas that survive verification

LibreOffice implements fewer functions than Excel; one it cannot evaluate becomes a literal `#NAME?` in the delivered file.

- Prefer Excel-2007-era functions: `SUMIFS`, `INDEX`, `MATCH`, `IFERROR`, `SUMPRODUCT`.
- Six newer functions work only with the `_xlfn.` prefix (openpyxl writes the formula verbatim): `_xlfn.TEXTJOIN`, `_xlfn.CONCAT`, `_xlfn.IFS`, `_xlfn.SWITCH`, `_xlfn.MAXIFS`, `_xlfn.MINIFS`. Written bare they yield `#NAME?`.
- Never use `XLOOKUP`, `XMATCH`, `SORT`, `FILTER`, `UNIQUE`, `SEQUENCE`. Spilling array functions have no spill metadata in an openpyxl-written file, so only the top-left cell gets a value and `recalc.py` still reports 0 errors on the truncated result. Use `INDEX`/`MATCH`; sort, filter and de-duplicate in Python before writing cells.
- A formula LibreOffice could not parse is written back lowercased: a quick tell next to a `#NAME?`.
- Avoid volatile `INDIRECT`/`OFFSET` unless required; no `=TABLE` data tables.

## openpyxl gotchas

- Reading a model takes two loads: `data_only=True` gives values without formulas, the default gives formulas without values.
- `data_only=True` then save is destructive: every formula becomes a literal, permanently.
- `data_only=True` on a file openpyxl just wrote returns `None` everywhere until `recalc.py` has run. A formula whose result is `""` also reads back as `None`.
- Merged cells: write the top-left anchor only; other cells are read-only `MergedCell`.
- `.xlsm` loses its macros unless `load_workbook(..., keep_vba=True)`; macros are neither run nor edited.
- openpyxl does not round-trip charts or images: loading and saving a charted workbook drops them. Re-add charts after editing, or avoid re-saving that file.
- A sheet name with a space must be quoted in cross-sheet references: `='Assumptions Inputs'!$B$5`. Sheet names are capped at 31 characters and reject `[ ] : * ? / \`.
- Sheet protection is a "please don't edit" signal, not security: anyone can strip it from the XML.
- Dates are `datetime` objects; Excel stores serial numbers. Percentages are stored as fractions (`0.15` renders `15.0%`; storing `15` renders `1500.0%`). Years are text (`"2024"`, never `2,024`).

## CSV and encodings

- Pass an explicit encoding (`utf-8`, `utf-8-sig` for Excel-friendly BOM, `cp1252` for legacy Windows exports).
- European CSVs often use `;` as delimiter and `,` as decimal mark: pass `sep=";"` and `decimal=","` to pandas, and expect strings like `"12,5"` to stay strings otherwise.
- Keep identifiers (zip codes, IDs with leading zeros) as text: `dtype={"id": str}`.
- Only the first sheet lands in a CSV from `soffice --convert-to csv`; export other sheets with pandas.

## Create from a JSON spec

`scripts/xlsx_create.py` builds a styled multi-sheet workbook from a JSON spec: rows (scalars or styled cell objects), sparse `cells`, `column_widths`, `merges`, `freeze_panes`, `autofilter`, `conditional_formats`, `charts` (bar, line, pie), `validations` (list dropdowns), native `tables`, `defined_names`, `full_calc_on_load`. The full schema is in the script docstring (`python scripts/xlsx_create.py --help`). Formulas in a spec still need `recalc.py` afterwards.

## Insert or delete rows and columns

```bash
python scripts/xlsx_restructure.py book.xlsx --sheet Data --insert-rows 3:2 --out new.xlsx
python scripts/xlsx_restructure.py book.xlsx --sheet Data --delete-cols B
```

One operation per run. It rewrites formula references on all sheets (absolute, range and cross-sheet), merges, autofilter, freeze panes, validations, conditional-format ranges, tables, defined names and row/column dimensions, then prints a JSON report. Read its `not_shifted` list (chart anchors, images, conditional-format rule formulas) and fix those by hand. Rules and limits: [restructuring](references/restructuring.md).

## Verification

1. `python scripts/recalc.py out.xlsx` reports `status: success`, and `total_formulas` matches what you expect.
2. Reopen with `data_only=False` and `data_only=True`; confirm formulas and their values together, and compare totals with the source.
3. After `xlsx_restructure.py`, re-read its report, then spot-check three moved formulas.
4. Only when format, layout, charts or print layout were asked for: render once and inspect.
   ```bash
   python scripts/office/soffice.py --headless --convert-to pdf out.xlsx
   pdftoppm -png -r 100 out.pdf sheet
   ```
   A blank or fully transparent image is a renderer failure, not proof the workbook is wrong: stop visual checks, finish the data checks and report the visual check as unavailable. Data-only and formula-only work needs no render.
5. Tests for the bundled scripts: `python -m unittest discover -s tests`.

## Pitfalls

- Hardcoding a Python result instead of a formula; the sheet then no longer recalculates.
- Shipping while `recalc.py` reports `errors_found`, or treating a clean exit code as a clean workbook.
- Using a spilling or post-2007 function without the prefix rules above.
- Re-saving a linked or charted workbook through openpyxl and losing links or charts silently.
- Imposing this skill's formatting on a file that already has its own conventions.
- A lone edited cell in the middle of a projection row: the commonest silent error. Keep formulas consistent across periods and guard denominators that can be zero.

## References

- [formula-checklist](references/formula-checklist.md): verification checklist for column mapping, row offsets and sample tests.
- [financial-model](references/financial-model.md): colours, number formats, layout, checks tab, sensitivity tables.
- [restructuring](references/restructuring.md): exact rewrite rules for `xlsx_restructure.py`.
