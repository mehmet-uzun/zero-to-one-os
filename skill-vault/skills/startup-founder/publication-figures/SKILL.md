---
name: publication-figures
description: "Produce reproducible Python figures for papers, theses or technical reports: matplotlib, seaborn, plotly; multi-panel, error bars and CI, vector PDF export, DPI, journal specs, colorblind-safe palette. TR: yayın kalitesinde figür, makale grafiği, tez figürü."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Publication figures

Build Python figures for papers, theses and technical reports that make one claim honestly, are drawn at their final printed size, export as audited vector files with a provenance manifest, and regenerate from the data with one command.

## When to use

- A figure for a manuscript, thesis, preprint, poster or technical report, in Matplotlib, Seaborn or Plotly.
- Learning curves, scaling laws, benchmark or ablation comparisons, trade-off frontiers, heatmaps, confusion matrices, method diagrams for a LaTeX paper.
- Multi-panel layouts, error bars and confidence intervals, colorblind-safe palettes, vector PDF export, DPI and font embedding.
- Checking a figure against a journal's size, format and resolution rules, or an existing figure "looks unpolished".

## When not to use

- Deciding which chart form to use, the takeaway title or direct labels before any code: the chart-design method (then come back here to build it).
- Interactive, explorable browser visualizations (d3, zoom, brush, linked views): interactive-web-viz.
- A self-refreshing KPI or metrics page: live-kpi-dashboard.
- A standalone HTML/SVG concept or architecture diagram: editorial-diagrams; a diagram inside Markdown: docs-text-diagrams.

## Requirements

- Python 3.11+ with `matplotlib` and `numpy` (figstyle, export, previews). `palette_audit.py`, `export_plan.py --list` and `style_presets.py --list` need only the standard library.
- Optional: `pillow` (raster metadata), `pypdf` (PDF page size and fonts), `seaborn`, `plotly` with `kaleido` 1.x plus a local Chrome or Chromium for Plotly static export, a TeX installation for TikZ diagrams or `text.usetex`, `uv` for pinned replay (`uv run --isolated --no-project --with "matplotlib==3.11.2" ...`; direct pins reviewed 2026-10-01: matplotlib 3.11.2, plotly 7.1.0, kaleido 1.4.0, pypdf 6.19.0). A pin snapshot is not a transitive lock: create a lock in the consuming figure project for exact replay.
- All bundled tools are network-free, reject symlinked inputs and outputs, and refuse to overwrite without `--force`. No paid service is involved.

## Non-negotiables

1. **Never alter, hide, invent or selectively enhance data.** Every plotted number is read by the script from a data file (run log export, CSV, measurement file). Never plot a remembered, rounded or plausible value; never leave synthetic demo data in a script that ships.
2. **Build at the final printed size.** Pick the width from the document (`COLUMN` 3.25 in, `TEXT` 5.5 in, `WIDE` 6.75 in, or a publisher width via `mm()`); never build big and shrink. An 8-inch figure in a 3.25-inch column has 3 pt tick labels.
3. **Vector out.** PDF for `\includegraphics`, SVG for preview. A rasterized plot (axes, lines, text) is a defect; raster is only for genuinely raster content (photographs, image grids, pixel-level maps).
4. **The caption is the title.** No `ax.set_title` on a paper figure; panels are named with letters.
5. **Show uncertainty, or say there is none.** Name the interval (SD, SE, CI, percentile, posterior), state n and the unit of replication; one run is "single run", not a hidden interval.
6. **Label axes with units** and declare every transform (log base, normalization, smoothing, bins).
7. **Color is never the only cue.** Colorblind-safe palette plus markers, line styles or direct labels; never `jet`, `rainbow` or `hsv`.
8. **One sans-serif face across all figures, Type 42 fonts.** If the machine has no publication font, tell the user; do not install fonts without asking.
9. **Interactive and static outputs are separate deliverables.** Hover never replaces labels, alt text, a static fallback or the data.
10. **No compliance claims.** Publisher profiles are dated snapshots and the audits screen machine-readable properties only.

## Steps

1. **Define the evidence and the destination.** Record: audience and medium (manuscript, web, slide, poster, supplement); exact journal, article type, submission stage and final width; variables, units, sample and replicate structure, missing or censored values; estimator and interval; transformations (filtering, aggregation, normalization, smoothing, bins, image processing, seeds); source-data paths. If the journal is unknown, build a provisional general figure and label publisher choices as pending.

2. **Choose an honest encoding.** Position on a common scale first. Bars and areas start at zero; lines and points may use nonzero limits with context and declared breaks; scale area not radius; no decorative 3D; aligned panels instead of dual axes; gaps for missing data, never silent interpolation. Full checklist: [references/integrity-and-encoding.md](references/integrity-and-encoding.md).

3. **Set up once per project.** Copy the helpers next to the figure scripts so the figure survives this session:
   ```bash
   mkdir -p figs
   cp <skill>/scripts/figstyle.py <skill>/scripts/figure_export.py <skill>/scripts/_common.py figs/
   cp <skill>/assets/color_palettes.py figs/     # only if a script imports a named palette
   ```
   Run figure scripts in the project environment when they import project code; otherwise `python3 figs/<name>.py` (or `uv run --no-project --with matplotlib --with numpy python figs/<name>.py`).

4. **Read exactly one reference, chosen by the question the figure answers:**

   | The figure answers | Read |
   |---|---|
   | How does a metric move over training or time, and is the gap bigger than run noise? | [references/curves.md](references/curves.md) |
   | How does performance change with scale, and what does the trend predict? | [references/scaling.md](references/scaling.md) |
   | Which method wins across benchmarks, or which ablated component mattered? | [references/comparison.md](references/comparison.md) |
   | What is traded off against what (quality vs cost, reward vs divergence)? | [references/pareto.md](references/pareto.md) |
   | What does this 2D grid, sweep or confusion matrix look like? | [references/matrix.md](references/matrix.md) |
   | What is the method, architecture or pipeline (inside a LaTeX paper)? | [references/diagram.md](references/diagram.md) |

   Anything else (photograph panel, qualitative sample grid, map) still obeys the non-negotiables and the style module. Library specifics: [matplotlib.md](references/matplotlib.md), [seaborn.md](references/seaborn.md), [plotly.md](references/plotly.md).

5. **Implement with the style module.**
   ```python
   import sys
   from figstyle import COLUMN, PALETTE, figure, save, use_style

   use_style()                                   # Agg backend, Type 42, sans stack, cvd palette
   fig, ax = figure(width=COLUMN, ratio=0.68)    # or figure_grid(nrows, ncols, width=TEXT, sharey=True)
   ...
   save(fig, "figs/loss_curve", overwrite="--force" in sys.argv,
        provenance={"data": "figs/loss_curve.csv", "uncertainty": "95% t-interval, 5 seeds"})
   ```
   Helpers: `band()` (mean plus 95% t-interval), `mean_ci()`, `diff_ci()` (Welch interval of a difference), `label_ends()` (direct labels), `family()` (shades of one hue), `pareto_front()`, `si_ticks()` (1k, 100M, 7B), `annotate_matrix()`, `panel_labels()`, `mm()`. Reference elements (baselines, chance) are grey `BASELINE`; colors belong to the things compared. Without figstyle, use `style_presets.style_context("compact")` and `figure_export.export_figure()` directly (see [matplotlib.md](references/matplotlib.md)).

6. **Compose multi-panel figures deliberately.** Label every panel (`panel_labels()`), share the axis when panels share a quantity (`sharey=True`, one label on the panel that shows ticks), one legend for the figure, panels in argument order, and if the panels do not support one claim they are separate figures.

7. **Write the caption with the figure.** Bold claim first, then the detail a reader needs to trust it; roughly 25-40 words for one panel, more for multi-panel (a clause per panel):
   ```latex
   \caption{\textbf{Method A reaches the plateau in a third of the compute.}
   Held-out reward against training compute for Method A and two baselines; mean of 5 seeds,
   bands are 95\% intervals. The dotted line is the starting model.}
   ```
   Put method facts here: n, what bands or bars mean, smoothing, normalization, fitted versus excluded points, whether a frontier line is measured or a guide, and what is not shown (single run, truncated axis, run cut short). Do not restate axis labels.

8. **Export and place the files.** `save()` writes atomically, refuses to overwrite unless `overwrite=True` (scripts pass `--force`), keeps the physical page size (no `bbox_inches="tight"`), writes `<stem>.export.json` with settings, package versions and your provenance, then prints the audit line. Each file is published atomically (a multi-format batch is not a transaction). Matplotlib writes TIFF as RGBA even on white: non-transparent TIFF output is flattened to RGB on white, and `figure_export.export_figure(..., formats=("tiff",), tiff_rgb=True)` makes that a strict requirement (it checks the rendered background is opaque first, keeps the ICC profile, and fails on `transparent=True`). Output bytes can vary with timestamps and backend versions, so identical inputs do not guarantee byte-identical files. Destinations:

   | Figure is for | Write it to | Include as |
   |---|---|---|
   | A LaTeX paper | `figs/` beside the `.tex` | `\includegraphics[width=\linewidth]{figs/name.pdf}` |
   | A report or document | the report's own figures folder | relative link from the report |

   Keep the generating script beside its output (`figs/loss_curve.py` next to `figs/loss_curve.pdf`). Never write a deliverable figure to a temporary directory. Build at the column width **and** include with `width=\linewidth`: at the right size it scales by 1.0, and it still fits if the column is narrower than assumed. A `WIDE` figure needs `figure*` in a two-column paper.

9. **Plan and screen against the target journal** (dated snapshots, verify live, see [references/journal-snapshots.md](references/journal-snapshots.md)):
   ```bash
   python3 scripts/export_plan.py --list
   python3 scripts/export_plan.py --publisher plos --figure-type combination --width full --phase post-provisional-accept
   python3 scripts/export_plan.py --publisher plos --figure-type combination --width full --input figs/fig1.tiff   # exit 1 on fail
   python3 scripts/image_metadata.py figs/fig1.pdf                                   # page size, font embedding
   python3 scripts/image_metadata.py figs/fig2.tiff --format tiff --mode RGB --min-dpi 300 --target-width-mm 85 --alpha-policy forbid
   python3 scripts/palette_audit.py --palette cvd5_on_white --background FFFFFF --role graphical
   ```
   Palette choice and WCAG targets: [references/color-and-contrast.md](references/color-and-contrast.md).

## Verification

- `save()` printed `figure audit <stem>: clean`. Any other line is a defect to fix (width, Type 3 fonts, axes title, missing axis label, text under 5 pt, overlapping or clipped text); the only finding you report instead of fixing is a missing publication font.
- The PDF opened at 100% printed size is readable: every tick label, legend entry and annotation.
- `image_metadata.py` and, when the target is known, `export_plan.py --input` exit 0; `palette_audit.py` shows no `review` for the colors actually used, or the redundancy that covers them is stated.
- The claim in the caption is visible in the figure without the prose; uncertainty is shown with n; no unexplained series or legend entry for something cut.
- `python3 figs/<name>.py --force` reruns from scratch, reproduces the files, and `<stem>.export.json` names the data file.
- Tool smoke test (writes only under the given path, whose parent must exist): `mkdir -p "$TMPDIR/pf-smoke"`, then `python3 scripts/figure_export.py --demo "$TMPDIR/pf-smoke/fig" --manifest`, then `python3 scripts/image_metadata.py "$TMPDIR/pf-smoke/fig.pdf"`.

## Pitfalls

- Building at screen size and shrinking in LaTeX; `bbox_inches="tight"` silently changing the width.
- `tight_layout()` after `layout="constrained"` (turns it off); a title on the axes duplicating the caption.
- Truncated bar axes; autoscaled diverging maps whose neutral color is not zero; separate colorbars on panels meant to be compared.
- Plotting one seed, or a +/- 1 SD band captioned as uncertainty of the mean; overlapping per-arm intervals read as "no difference".
- Steps on the x-axis when the runs do different work per step; smoothing without saying so; smoothing sparse evaluations.
- Light palette colors (orange, sky blue, yellow) as thin lines on white; color as the only cue.
- Dropping zeros from a log axis or adding a tiny offset; connecting across missing points.
- Upsampling a raster or editing a DPI tag and calling it higher resolution; transparent backgrounds on submission files.
- Treating a profile snapshot, a palette name or a clean audit as journal compliance; reusing a flagship journal's profile for its sister journals.
- `sns.load_dataset()` in private or offline work (it downloads); `sns.set_theme()` after a style context (overwrites it).
- Plotly `scale=3` taken as 300 dpi; interactive HTML delivered without a static fallback.
- Installing fonts or a headless browser without asking the user.

## References

- [references/integrity-and-encoding.md](references/integrity-and-encoding.md): evidence layers, deceptive encodings, uncertainty, missing data, transforms, WCAG targets, vector and raster output.
- [references/color-and-contrast.md](references/color-and-contrast.md): palette semantics, bundled palette table, contrast roles, redundant encoding, color management.
- [references/journal-snapshots.md](references/journal-snapshots.md): dated publisher profiles, sources, stage details, non-universal rules.
- [references/curves.md](references/curves.md), [scaling.md](references/scaling.md), [comparison.md](references/comparison.md), [pareto.md](references/pareto.md), [matrix.md](references/matrix.md), [diagram.md](references/diagram.md): one per figure question, each with a template and checklist.
- [references/matplotlib.md](references/matplotlib.md): OO API, scoped styles, layout, honest patterns, plot-type table, backends and troubleshooting.
- [references/seaborn.md](references/seaborn.md): axes vs figure level, function choice, 0.12/0.13 API changes, publication pattern.
- [references/plotly.md](references/plotly.md): px vs go, subplots, HTML vs static export, Kaleido facts.
- `scripts/`: `figstyle.py` (style, helpers, audited save), `figure_export.py` (atomic export, manifest, `--demo`), `style_presets.py`, `style_preview.py`, `palette_audit.py`, `image_metadata.py`, `export_plan.py`, `_common.py`. All run with `--help`.
- `assets/`: `color_palettes.py`, `publisher_profiles.json` (dated snapshot), `publication.mplstyle`, `compact.mplstyle`, `presentation.mplstyle`, `tikz-preamble.tex`.
