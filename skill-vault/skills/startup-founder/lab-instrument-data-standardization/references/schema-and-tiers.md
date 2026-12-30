# Output schema and tiers

## Document shape (fallback tier)
```json
{
  "asm_like": true,
  "tier": "fallback",
  "note": "not ASM-validated, best-effort structural parse",
  "source_file": "run1.csv",
  "detected_instrument": "generic-tabular",
  "skipped_cells": 0,
  "measurement_documents": [
    {"measurement_identifier": "M0001",
     "sample_document": {"sample_identifier": "S1", "well_location_identifier": "A1"},
     "raw_measurements": {"Abs 450": {"value": 0.842, "unit": "AU"}},
     "measurement_time": null}
  ],
  "calculated_data_aggregate_document": {"calculated_data_document": [
    {"calculated_data_identifier": "C0001_01", "calculated_data_name": "Conc",
     "calculated_result": {"value": 12.4, "unit": "ng/uL"},
     "link_basis": "same-row-heuristic",
     "data_source_aggregate_document": {"data_source_document": [
       {"data_source_identifier": "M0001", "data_source_feature": "Abs 450"}]}}
  ]}
}
```

## Field rules
- `raw_measurements`: only values read directly from an instrument channel column.
- `calculated_data_document`: only values derived from other columns; each has at least one `data_source_document`. `link_basis` is `same-row-heuristic` (all raw columns of the row are listed as candidate sources; the true formula is unknown) or `user-declared` (the user named the sources with `--source CALC=RAW`).
- Unknown values are omitted or `null`, never invented. `skipped_cells` counts non-empty cells that were not numeric.
- Fallback documents always carry `tier: "fallback"` and a `note`.

## Tiers
| Tier | When | Output |
|---|---|---|
| native | `allotropy` installed, `--vendor` given and the file matches | `tier: "native"`, allotropy's own ASM document under `allotropy_document` |
| fallback | allotropy missing, no vendor, or native conversion failed | generic tabular parse, `tier: "fallback"` |

`allotropy` is optional, versioned and changes its vendor list between releases. Enumerate the installed list instead of trusting a hardcoded one:
```bash
python3 -c "from allotropy.parser_factory import Vendor; [print(v.name) for v in Vendor]"
```
Categories usually covered: cell counters, spectrophotometers, plate readers, ELISA readers, qPCR, electrophoresis, chromatography. The flat CSV exists only for fallback documents; for native documents use allotropy's own utilities.

## Fallback input support
CSV, TSV, delimited text (delimiter sniffed among comma, semicolon, tab), XLSX (first sheet or `--sheet`), PDF with a real text table (first table found; no OCR).
