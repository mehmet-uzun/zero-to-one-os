# Integrity, honest encoding and accessibility

Reviewed 2026-07-23. General scientific-communication principles, not publisher requirements; date-sensitive rules live in [journal-snapshots.md](journal-snapshots.md).

## Preserve evidence before styling

Keep three layers separate:

1. **Raw/source data**: immutable originals, acquisition metadata, exclusions and missing-value codes.
2. **Transformation record**: executable code or a machine-readable log of filtering, normalization, aggregation, statistical estimation, image processing and random seeds.
3. **Presentation output**: the figure plus an export manifest (dimensions, format, package versions, source references). `save()` and `export_figure()` write it as `<stem>.export.json`; they cannot confirm that the provenance you pass is complete.

Every plotted number is read by the script from a data file. Never plot a remembered, rounded or plausible value, and never leave synthetic demo data in a script that ships.

Do not overwrite raw images or tables. Keep native-resolution images. Upsampling changes pixel count, not information; several publishers explicitly forbid presenting it as improved quality.

For experimental or observational images:

- Apply brightness, contrast and color adjustments consistently to the whole image unless a disclosed method requires otherwise.
- Never selectively erase, obscure, clone or enhance features. Preserve background and nonspecific signal.
- Mark and explain splices, omitted lanes, composites and stitched fields.
- Retain originals and the exact processing steps; some publishers request them during review.

## Avoid visual deception

### Baselines and context

- **Bars and filled areas** encode length or area from a baseline: show the zero baseline. If a nonzero reference is scientifically meaningful, make it explicit and do not imply absolute magnitude.
- **Points and lines** encode position: a nonzero limit can be valid, but show enough context, disclose breaks, and never choose limits only to magnify a small effect.
- Panels meant for direct comparison share limits. If limits differ, make it unmistakable.
- Do not extend axes far beyond the data just to flatten visible variation.

### Uncertainty and raw observations

- Show uncertainty when an estimate is displayed; show spread when the distribution is the question. Do not add error bars mechanically.
- Name the interval: SD, SE, percentile interval, parametric CI, bootstrap CI, posterior interval.
- State n, the unit of replication, the estimator, the interval level and how dependence or repeated measures were handled.
- Bootstrap displays use a fixed seed (seaborn: `seed=` and `n_boot=`).
- Show raw observations when feasible; never jitter so far that category or value becomes ambiguous.
- Significance stars are not uncertainty. Add them only for a reported analysis, name the test and multiplicity handling, and give exact values where practical.

### Missing, excluded and censored data

- Keep missing distinct from zero, below-detection-limit and excluded.
- Never silently connect across missing points: leave a gap, use an explicit interpolation style, or plot a model curve labelled as modeled.
- Give missing values their own legend entry or a neutral `bad` colormap color.
- Record exclusions and their rationale outside the plotting code and in the caption or methods.

### Area, volume and 3D

- Prefer position on a common scale.
- If area encodes magnitude, scale area, not radius; for volume, scale volume, not diameter.
- No perspective 3D bars, pies or surfaces for simple comparisons. For a true 3D structure add orthogonal views, scale and orientation cues, and an accessible alternative.

### Logarithms and other transforms

- Label the transformed scale and base; say whether values, axes or model outputs were transformed.
- A log axis needs a declared policy for zero and negative values; never drop them silently.
- Equal distances on a log axis are ratios, not differences.
- Signed data around zero: `SymLogNorm` or a symmetric-log axis with a disclosed linear region. Unequal ranges around a meaningful center: `TwoSlopeNorm`.
- Power or arbitrary transforms need strong justification and conspicuous disclosure.

### Binning, smoothing and aggregation

- Record bin edges, inclusion convention, bandwidth or window, smoothing method, and whether the choice was made before seeing the result.
- Show sensitivity to reasonable bin or bandwidth choices when conclusions depend on them.
- Never use interpolation or smoothing to imply observations between measured points.

### Normalization and color limits

- State the formula and reference: per-capita, percent of baseline, z-score, library-size factor, min-max.
- Fit normalization parameters on the right data partition (no leakage).
- Use the same normalization and color limits across directly compared panels.
- A diverging map needs a scientifically meaningful center. `Normalize`, `LogNorm`, `CenteredNorm`, `SymLogNorm`, `TwoSlopeNorm` and `BoundaryNorm` encode different assumptions.
- Label colorbars with quantity, units and transform.

### Dual axes

Prefer aligned panels or a common unit. Two y-axes can make unrelated series look correlated because each range can be tuned. If unavoidable: justify the shared x-domain and the distinct units, label each axis and series directly, do not rely on matching colors alone, choose limits independently of the desired visual relationship, and provide the data.

### Image contrast and channels

- Inspect histograms and clipped-pixel counts before and after adjustment; process compared images identically.
- State channel assignment, lookup table, projection, denoising, deconvolution, thresholding and contrast limits.
- Scale bars come from calibration, not magnification text.
- Do not rely on red/green channel identity alone: use accessible channel combinations, outlines, labels or separate grayscale panels.

## Encoding and color

- **Qualitative** palette for unordered categories, **sequential** for ordered magnitude, **diverging** only with a meaningful midpoint, **cyclic** for periodic variables.
- Use hue consistently across a manuscript. Rainbow maps create false edges and fail for some color-vision conditions.
- Color is never the only cue: add marker shape, line style, hatching, direct labels or panel separation; audit contrast against the actual background; keep legends in data order or direct-label.

Details and exact palette values: [color-and-contrast.md](color-and-contrast.md).

## Accessibility (web and interactive delivery)

WCAG 2.2 is a web standard, not a print specification, but gives useful targets for figures shown on the web:

| Criterion | Level | Target |
|---|---|---|
| SC 1.4.1 Use of color | A | Color is not the only visual means of conveying information |
| SC 1.4.3 Contrast (minimum) | AA | Normal text 4.5:1, large text 3:1 |
| SC 1.4.11 Non-text contrast | AA | Graphical objects needed to understand content 3:1 against adjacent colors |
| SC 1.1.1 Non-text content | A | Text alternative for every figure |
| SC 1.4.5 Images of text | AA | Real text instead of images of text where possible |

For web or interactive figures also provide: alt text naming chart type, variables, main pattern and the important exception; a long description for complex figures; the underlying data as a table or download; keyboard-operable interaction with visible focus and non-hover access to values; a static fallback that keeps the message. A passing palette audit does not prove WCAG conformance.

## Layout, typography, annotation

- Design at final physical size; judge labels, symbols and line weights there.
- One legible font family, restrained size hierarchy, units in every axis and colorbar label, abbreviations defined.
- Panel labels consistent and outside dense data.
- `layout="constrained"` handles nested grids and colorbars; calling `tight_layout()` afterwards turns it off.
- `bbox_inches="tight"` changes the physical page size; avoid it when width matters.
- Decorative ink stays subordinate to data, uncertainty and annotation. Light, sparse gridlines can help value lookup.

## Static, vector, raster and interactive output

- **Vector** (PDF, SVG, EPS) for text and line art. A vector file can still contain rasterized artists, whose resolution is set by `dpi`. Rasterize only dense artists (`rasterized=True` on a 100k-point scatter) to control file size while text and axes stay vector.
- **Fonts**: PDF/PS Type 42 embeds TrueType. `svg.fonttype="none"` keeps SVG text editable but not embedded (depends on installed fonts); `svg.fonttype="path"` keeps appearance but loses editable text.
- **Raster**: required pixels = final width (inches) x target pixels per inch. Changing a DPI tag adds no detail. TIFF and PNG are lossless; JPEG suits photographs at best, never line art. Keep bit depth and color profile when scientifically relevant.
- **Transparency**: `transparent=True` makes figure and axes patches transparent; blending with an unknown background changes contrast. Submit opaque unless transparency is required.
- **Interactive** HTML and static export are separate deliverables; export a captioned static fallback and the data alongside any interactive version.

## Final scientific review

- [ ] Raw data and native images are preserved; transformations, exclusions, normalization, bins and seeds are recorded.
- [ ] Missing and censored values are explicit.
- [ ] Baselines, limits, log scales and breaks are justified.
- [ ] Uncertainty and n are defined.
- [ ] Area, volume and color normalization encode magnitude correctly.
- [ ] Color is redundant; foreground/background contrast was reviewed.
- [ ] Alt text, long description and data are available for web delivery.
- [ ] Physical size, raster pixels, fonts, transparency and format were inspected after export.
- [ ] The live target-journal instructions were checked for the right submission stage.
