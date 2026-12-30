# Publisher figure rules: dated snapshots

**Snapshots accessed 2026-10-01 from official pages (per-profile `accessed` and `source_status` in the JSON; `science` keeps its 2026-07-23 snapshot because live access was blocked, and `acs` is legacy 2006-era general guidance). Verify against the live source before every submission.** Rules depend on journal, article type, figure type and submission stage. The machine-readable subset is `assets/publisher_profiles.json`; `scripts/export_plan.py` plans and screens against it and never claims compliance.

## Workflow

1. Identify the exact journal, article type, figure type and current stage.
2. Open the live official page and record its URL and access date.
3. `python3 scripts/export_plan.py --publisher <key> --figure-type <line-art|photo|combination> --width <name> --phase <stage>`
4. Export with explicit dimensions and settings (`save()` or `export_figure()`).
5. Screen the delivered file: `python3 scripts/export_plan.py ... --input figs/fig1.pdf` (exit 1 on any fail) and `python3 scripts/image_metadata.py figs/fig1.tiff --target-width-mm 85 --min-dpi 300`.
6. Review fonts, embedded rasters, image integrity, accessibility, caption and source data by hand.
7. Re-check the official page immediately before upload.

If the target is unknown, build a provisional general figure (`COLUMN`/`TEXT` widths, vector PDF) and label every publisher choice as pending verification.

## Profiles at a glance (keys for `--publisher`)

| Key | Scope of snapshot | Widths (mm) | Raster minimum | Notes |
|---|---|---|---|---|
| `nature` | Flagship journal, final submission | 89 / 120-136 / 183, depth 247 | Photos 300-600 dpi at max size | Panel labels lowercase bold 8 pt, other text 5-7 pt; Type 42 fonts; keep text editable; sister journals differ |
| `science` | Flagship journal, revised manuscript | 57 / 121 / 184 | 300 dpi at final size, no upsampling | Lettering about 7 pt, never below 5 pt; vector preferred; initial submission may embed figures at 300 dpi |
| `cell` | Publisher-wide production files | 85 / 114 / 174 (two-column formats) | Color 300, black-and-white 500, line art 1000 dpi | 16.5 by 20 cm is a recommendation (`recommended_max_height_mm`), no hard height limit; max file 20 MB; Arial, capital panel letters, 6-8 pt, 0.5-1.5 pt strokes; RGB |
| `plos` | Research journals after provisional accept | 66.8 to 190.5 (789-2250 px at 300 dpi), height 222.3 | 300-600 dpi | TIFF or EPS only; RGB 8-bit or grayscale, TIFF without alpha, LZW, single frame; under 10 MB (the summary says under, the detail page says 10 MB or less: the screen uses the stricter); Arial/Times/Symbol 8-12 pt |
| `elsevier` | Publisher defaults, journals may override | 30 / 90 / 140 / 190 | Halftone 300, combination 500, line art 1000 dpi | Lettering about 7 pt, 6 pt floor for sub/superscripts |
| `ieee` | Journal graphics guidance | 88.9 / 182 | Above 300 dpi color, above 600 dpi line art | PS, EPS, PDF vector formats |
| `bmc` | One BMC journal as example | 85 / 170, height 225 | About 300 dpi | Fonts embedded, lines above 0.25 pt; 10 MB |
| `acs` | General graphics page only | 82.55 / 177.8, length 241.3 | Not stated universally | Lettering at least 5 pt, lines at least 1 pt; use the target journal's guidelines |

## Official sources (as accessed)

- `nature`: https://www.nature.com/nature/for-authors/final-submission and https://research-figure-guide.nature.com/figures/preparing-figures-our-specifications
- `science`: https://www.science.org/content/page/instructions-preparing-initial-manuscript and https://www.science.org/content/page/instructions-preparing-revised-manuscript
- `cell`: https://www.cell.com/information-for-authors/figure-guidelines
- `plos`: https://journals.plos.org/ploscompbiol/s/figures
- `elsevier`: https://www.elsevier.com/about/policies-and-standards/author/artwork-and-media-instructions/artwork-sizing
- `ieee`: https://journals.ieeeauthorcenter.ieee.org/create-your-ieee-journal-article/create-graphics-for-your-article/resolution-and-size/
- `bmc`: https://bmcbioinformatics.biomedcentral.com/submission-guidelines/preparing-your-manuscript
- `acs`: https://pubs.acs.org/page/4authors/submission/graphics_prep.html

## Stage-specific details worth knowing

- **Flagship final artwork (`nature`)**: the companion figure guide recommends image exports at 450 dpi or above because online proofs top out there; this sits on top of the 300 dpi minimum, it is not a universal 450 rule. High-quality JPEG is accepted when it is the only option for a photograph. Extended Data has its own rules (RGB, max 300 ppi, max 10 MB, JPEG preferred).
- **Revised manuscript (`science`)**: upload each figure separately; vector PDF, EPS or AI; photographs TIFF; mixed PDF or EPS; office-embedded figures not accepted at that stage.
- **Production (`cell`)**: one file per main figure with all panels, legends stay in the manuscript; the 16.5 x 20 cm overall size is a recommendation; exceptions exist for some journals and article types; AI-assisted alteration of research images is prohibited.
- **Post-accept (`plos`)**: formatting requirements are waived until provisional editorial accept; filenames `Fig1.tif`, `Fig2.eps`; original uncropped blot and gel images are required for manuscripts submitted from 2026-04-01.

## Rules that are not universal

Never present these as cross-publisher law:

- "JPEG is never accepted": several publishers accept it for photographs.
- "All line art must be 1000/1200 dpi": vector output is often preferred, and some stages ask only 300 dpi when no vector exists.
- "All publishers require grayscale compatibility": guidance varies; use redundant encoding regardless.
- "All figures must be RGB": often preferred, not universal.
- "All figures need error bars or significance stars": the display depends on the estimand and the analysis.
- "A matching DPI and width means compliant": metadata is one part of submission review.
