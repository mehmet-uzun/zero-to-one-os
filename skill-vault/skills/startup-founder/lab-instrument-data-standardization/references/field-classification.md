# Raw vs calculated values

- Raw: one hop from the detector (absorbance, fluorescence intensity, raw Ct/Cq, peak area or height, imaged cell count, optical density).
- Calculated: anything the instrument software or a formula computed from raw values (concentration from a standard curve, ratio, percentage, fold change, integrity number).
- When unsure, classify as raw with no source link. An untraceable "calculated" value is worse than an under-classified raw one.

## Typical calculated fields
| Instrument | Calculated fields | Derived from |
|---|---|---|
| Spectrophotometer | concentration, 260/280 and 260/230 ratios | absorbance at 260, 280, 230 nm |
| Plate reader, ELISA | concentration from standard curve, %CV, blank-corrected signal | raw absorbance or fluorescence per well |
| Cell counter | viability %, dilution-adjusted density | live and total counts |
| qPCR | relative quantity, fold change, efficiency-corrected quantity | raw Ct/Cq |
| Electrophoresis | integrity number, region % and size | raw trace intensity |
| Chromatography | purity %, quantified concentration | peak area or height vs calibration |

## Header heuristics (fallback parser)
- Likely calculated: conc, concentration, %, percent, ratio, cv, fold, rq, delta, normalized, corrected, purity, viability, din, rin.
- Likely raw: abs, absorbance, od, fluor, intensity, ct, cq, count, area, height, signal, raw.
- Identifier columns: header equals or ends with sample or well plus id, name, position or location (so "Sample Volume" is a measurement, not an ID).
- Numeric columns matching nothing are raw. Overrides: `--calculated`, `--raw`, `--source CALC=RAW`.
- Heuristic hits are printed as "likely"; they are never asserted as fact in the report.
