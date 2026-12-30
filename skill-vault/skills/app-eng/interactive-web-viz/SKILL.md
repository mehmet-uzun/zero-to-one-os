---
name: interactive-web-viz
description: "Build interactive, explorable browser visualizations: d3, custom charts, force or network graphs, hierarchies, maps, simulations, zoom/pan/brush/tooltip, linked views, framework components. TR: etkileşimli grafik, ağ grafiği, keşfedilebilir açıklayıcı, tarayıcıda görselleştirme."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Interactive web visualization

Build browser visualizations a reader can explore (custom charts, networks, hierarchies, maps, simulations and explainers with zoom, pan, brush, tooltips and linked views), delivered as a safe single-file HTML page or a framework component and verified in a real browser.

## When to use

- A custom or novel chart form, or a standard one that needs real interaction (tooltip, zoom, brush, filter, drill-down).
- Network and force layouts, trees, treemaps, sunbursts, chord diagrams, geographic projections and choropleths.
- Explorable explainers and simulations with parameter controls.
- Linked views that cross-filter each other.
- A d3 chart inside React, Vue, Svelte or plain JavaScript, or a stand-alone HTML page someone will reopen.

## When not to use

- Choosing the chart form, takeaway title and encodings before code: the chart-design method first, then come back.
- A static figure for a paper, thesis or report (vector PDF, journal specs): publication-figures.
- A self-refreshing KPI or metrics page fed by live sources on a schedule: live-kpi-dashboard.
- Standalone conceptual or architecture diagrams without data interaction: editorial-diagrams; diagrams inside Markdown: docs-text-diagrams.
- A quick factual answer, a small table or code: no visual at all.

## Requirements

- d3 v7, from npm (`npm install d3@7`, pinned in the lockfile) or a version-pinned CDN URL.
- `python3` (standard library) for `scripts/viz_lint.py`; run `python3 scripts/viz_lint.py --help`.
- Optional: another charting or 3D library when the form calls for it (pinned); a real or headless browser for verification. No paid service is required.

## Steps

1. **Decide that interaction earns its place.** If a reader would only look once, a static chart (publication-figures) or a table is better. Pick the surface (inline explanation, single-file page, project component) and the technology from the matrix in [references/delivery-and-qa.md](references/delivery-and-qa.md). If static versus interactive is unclear, ask one short question.

2. **Fix the form and the claim.** Write the one-sentence takeaway that becomes the title, the question each interaction answers, and the encodings (position first; bars from zero; area scaled by area). Form choice and honest-encoding rules come from the chart-design method.

3. **Build the data layer separately.** Parse dates and numbers once, validate (drop or flag non-finite values, never coerce missing to zero), aggregate to what the view needs, and keep gaps as gaps. Separate observed data from illustrative or proposed data and label the latter. Round every displayed number (`Intl.NumberFormat`, `d3.format`).

4. **Choose the integration pattern.**
   - **A. d3 owns a DOM subtree** (selection, `.join()`, transitions): for zoom, brush, drag, force layouts and animated updates. In a framework, render into a ref inside an effect and return a cleanup.
   - **B. d3 computes, the framework renders**: scales and layouts from d3, elements from JSX or templates. For simple static marks.
   Never let d3 and the framework mutate the same nodes. Templates: [assets/single-file-template.html](assets/single-file-template.html) (vanilla, zoomable line chart with keyboard tooltips, data table, fallback) and [assets/chart-component.jsx](assets/chart-component.jsx) (React, pattern A, with pattern B notes).

5. **Write one render function with a fixed structure:**
   ```javascript
   function render() {
     const width = frame.clientWidth, height = frame.clientHeight;   // from the container
     const margin = { top: 16, right: 24, bottom: 36, left: 52 };
     const x = d3.scaleLinear().domain(d3.extent(rows, d => d.x)).range([margin.left, width - margin.right]);
     const y = d3.scaleLinear().domain([0, d3.max(rows, d => d.y)]).nice().range([height - margin.bottom, margin.top]);
     svg.attr("viewBox", [0, 0, width, height]);
     gx.call(d3.axisBottom(x)); gy.call(d3.axisLeft(y));
     marks.data(rows, d => d.id).join("circle").attr("cx", d => x(d.x)).attr("cy", d => y(d.y));
   }
   ```
   Axis titles carry units; a redraw updates existing elements through `.join()` and key functions instead of appending duplicates. Patterns for bars, lines, scatter, heatmap, hierarchies, chord, force, geo: [references/d3-patterns.md](references/d3-patterns.md).

6. **Make it responsive and clean up.** Observe the container with `ResizeObserver`, batch redraws into one `requestAnimationFrame`, give the frame an explicit height, and disconnect observers, stop simulations and remove listeners on unmount or `pagehide`. Reduce label density and switch legends to direct labels or stacking on narrow widths instead of shrinking text.

7. **Add interaction with equivalents for every input.**
   - Tooltip text through `.text()`/`textContent` only, never `.html()` or `innerHTML` with data; every focusable mark has `tabindex="0"` and an `aria-label` carrying the same content; nothing is hover-only.
   - Zoom and pan rescale the axes (`transform.rescaleX`), with `translateExtent` and a visible reset button.
   - Brush and linked views share one selection state; each view redraws from that state; highlight and dim instead of removing.
   - Controls are real buttons, inputs and selects with visible labels and at least 44 px targets.

8. **Use motion only for state changes.** Transitions keep object constancy when data filters, re-sorts or updates; no decorative entrances. Honor `prefers-reduced-motion` (instant updates, force layouts settled before drawing).

9. **Color and accessibility.** Colorblind-safe palette with a redundant cue (shape, dash, direct label), a neutral missing-data color with a legend entry, contrast at least 4.5:1 for text and 3:1 for marks and focus rings, light and dark schemes, `role="img"` plus an accessible name on the SVG, a data table or download, and a short method note. Details: [references/scales-and-color.md](references/scales-and-color.md).

10. **Respect performance thresholds.** SVG up to a few thousand marks; canvas beyond about 5,000 with quadtree picking; aggregate per zoom level; debounce handlers; keep frame rate at or above 30 fps with the largest expected dataset.

11. **Deliver safely.** Pinned library versions from an allowed CDN origin with `crossorigin`, no `@latest`, data embedded as inert JSON, no tokens or private endpoints in the page, a visible fallback if a library fails to load. Full rules: [references/delivery-and-qa.md](references/delivery-and-qa.md).

## Verification

- `python3 scripts/viz_lint.py page.html --strict` exits 0 (pinned origins, no unsafe sinks or embedded credentials, accessible name, data table, reduced motion, resize cleanup, canvas wrapper rule).
- The page was opened in a real or headless browser: no console errors, library loaded, data visible. If no browser was available, say "rendering not verified" instead of claiming it works.
- Three rendered values match the source data; units and rounding are right.
- Checked at 375, 768 and 1440 px widths, in light and dark schemes, with reduced motion on, and keyboard-only (Tab through marks, tooltip content readable, reset works).
- With the CDN blocked, the fallback message and data table remain.
- Interaction stays smooth with the largest expected dataset.

## Pitfalls

- `.html()` or `innerHTML` with data-derived strings (cross-site scripting); tokens or private URLs embedded in the page.
- Unpinned or `@latest` library URLs; libraries from arbitrary hosts.
- `d3.curveMonotoneX` or other curve interpolation on measured points, presenting invented shape as data.
- Bar or area domains not starting at zero; radius instead of area for bubbles; Mercator choropleths of raw counts.
- `schemeCategory10` or red-green status colors as the only cue; rainbow or turbo ramps for ordered data.
- Hover-only information, no keyboard path, tiny touch targets.
- Appending on every redraw instead of `.join()` with keys; no cleanup, so observers and simulations leak.
- Zooming by transforming the whole group (strokes and text scale too) instead of rescaling axes; no reset.
- Canvas chart with `maintainAspectRatio: false` and no fixed-height wrapper: infinite growth.
- Thousands of SVG nodes animating; recomputing layouts on every pointer move.
- Calling it done because the file was written or hosted, without opening it in a browser.

## References

- [references/d3-patterns.md](references/d3-patterns.md): integration patterns A and B, bar, line, area, scatter, heatmap with legend, hierarchies, chord, force, geo, safe tooltip, zoom, brush and linked views, enter/update/exit, common problems.
- [references/scales-and-color.md](references/scales-and-color.md): scale chooser, number display, colorblind-safe categorical values, sequential and diverging interpolators, semantic color, contrast targets.
- [references/delivery-and-qa.md](references/delivery-and-qa.md): surface choice, question to technology matrix, single-file rules, performance thresholds, quality checklist, browser verification steps.
- [assets/single-file-template.html](assets/single-file-template.html), [assets/chart-component.jsx](assets/chart-component.jsx), [scripts/viz_lint.py](scripts/viz_lint.py).
