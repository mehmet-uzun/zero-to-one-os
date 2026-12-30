---
name: lab-instrument-data-standardization
description: "Use to convert lab instrument exports (plate reader, NanoDrop, qPCR, cell counter, chromatography; CSV, TSV, XLSX, text PDF) into standard JSON plus flat CSV with raw vs calculated values kept traceable. Cihaz çıktısı, LIMS yükleme."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Lab instrument data standardization

Turn a lab instrument export into an Allotrope Simple Model (ASM) inspired JSON document and a flat 2D CSV, keeping raw detector readings apart from calculated values, with every calculated value linked to the raw values it came from, and without inventing a number.

Paths below are relative to the directory that contains this SKILL.md; run scripts as `python3 <this directory>/scripts/<script>.py`.

## When to use
- "Convert this plate reader / NanoDrop / qPCR / cell counter / HPLC export to a standard format", LIMS or ELN upload prep, data lake ingestion.
- "Which columns are raw and which are calculated in this export?"
- Validating that a standardized document is traceable and numeric.

## When not to use
- Generic tabular cleaning, joins, pivots or format conversion unrelated to instruments: data-wrangling.
- Judging whether the data is fit for analysis (missingness, outliers, drift): data-profiling-quality.
- Choosing or running a statistical test, fitting a standard curve: statistical-analysis.
- Domain formats such as FASTQ, VCF, mzML or single-cell matrices: use a bioinformatics tool built for them.

## Requirements
- Python 3.10+. CSV and TSV need only the standard library. XLSX needs `openpyxl`; text-extractable PDF tables need `pdfplumber` (install in your own environment; scripts never install packages and exit with a clear error when one is missing).
- Optional native tier: `allotropy` (open source, pin a version, install only after the user approves). No paid service. Files may hold sample or patient data: process locally, never upload to an external service.

## Honesty contract
1. Never fabricate a value. Every number comes from the source file; unparseable cells are omitted and counted, never guessed.
2. Never present fallback output as certified. Native (`allotropy`) output is `tier: "native"`; the generic parser output is always `tier: "fallback"` with a `note`.
3. A value counts as calculated only when it can be linked to at least one raw value in the same row. Otherwise it stays raw and unlinked.
4. If `allotropy` or a reader library is missing, say so and use the fallback or stop; never pretend a tier ran.

## Steps
1. Identify the file, instrument type and, for XLSX, the sheet. Keep the original read-only; write to a new output directory.
2. Inspect the header and the first rows, plus the units and any metadata block above the table (the script takes `--header-row N` when the table does not start at row 1).
3. Convert: `python3 scripts/convert_instrument_data.py <file> --output-dir <out> [--sheet NAME] [--header-row N]`. It writes `<stem>_asm.json` and `<stem>_flat.csv` and prints the tier, row, raw, calculated and skipped-cell counts. Zero measurements is a warning, not a success.
4. Review the column classification printed by the script against [references/field-classification.md](references/field-classification.md). Header-name heuristics are guesses: override with `--calculated COL ...` and `--raw COL ...` instead of hand-editing JSON.
5. Validate: `python3 scripts/validate_output.py <out>/<stem>_asm.json --strict` (non-zero exit on any error or warning).
6. Regenerate the CSV from edited JSON when needed: `python3 scripts/flatten_to_csv.py <json> -o <csv>`.
7. Optional native tier: with the user's approval, `pip install allotropy==<pinned>`, list vendors (see [references/schema-and-tiers.md](references/schema-and-tiers.md)), then `--vendor <NAME>`. If native conversion fails the script reports it and falls back, labelled as fallback.
8. Report: tier, counts, columns treated as calculated and why, warnings, output paths. Say explicitly that fallback output is not ASM certified.

## Verification
- `validate_output.py --strict` exits 0 and `python3 tests/test_smoke.py` passes after any change to the scripts.
- Spot-check three source cells against the JSON values and the flat CSV rows (value, unit, well).
- Number of flat CSV rows equals raw plus calculated values; skipped-cell count explains any shortfall against the source cell count.
- Every calculated entry names the raw measurement it came from.

## Pitfalls
- Header heuristics misclassify: "Corrected Abs" is raw signal after blank subtraction, "Count" in "Viable count" is raw, "Conc." from a standard curve is calculated. Confirm against the instrument manual.
- Units hide in the header ("Abs (AU)", "Conc [ng/uL]"); the parser reads trailing parentheses or brackets only. Missing units are warned about, never defaulted.
- European decimal commas and thousands separators: the parser refuses ambiguous numbers ("1,234") instead of guessing; pass `--decimal comma` when the whole file uses commas.
- Metadata block above the table (instrument serial, run date) is not parsed into measurement fields; copy it into the report by hand and say so.
- Scanned PDFs have no extractable table: export CSV or XLSX from the instrument software.
- Plate layouts (grid of wells) are not a flat table: reshape to one row per well first (data-wrangling), then convert.

## References
- [references/schema-and-tiers.md](references/schema-and-tiers.md): JSON shape, field rules, what each tier covers, optional `allotropy` use.
- [references/field-classification.md](references/field-classification.md): raw vs calculated rule, typical calculated fields per instrument, heuristic patterns.
