# Delivery, safety and quality checks

## Choose the surface

| The need | Surface | Notes |
|---|---|---|
| Explain one result in a conversation or a code review | Inline, one-off visual | Show the real owners, measured values or states; mark proposed designs and illustrative data as such |
| Something people will reopen and explore | Single-file HTML page | Self-contained, works offline when libraries are inlined or cached |
| Part of an application | Framework component in the project | Follows the project's build, tests and design tokens |
| Data that must refresh on a schedule | Not this method | Use live-kpi-dashboard |
| Implementation request ("build the app") | The project itself | A visual can illustrate the design but does not complete the implementation |

A prose answer, a table or a Markdown diagram is often enough: ask whether a reader would actually interact with or screenshot the visual before building one.

## Question to output to technology

| The reader asks | Output | Technology |
|---|---|---|
| How does X work (abstract process) | Interactive explainer with steps | HTML + inline SVG + small JS |
| Trend, comparison, distribution with exploration | Chart with tooltip, zoom, filters | d3 (custom) or a charting library (standard forms) |
| Relationship between many entities | Network or chord view plus a list | d3 force or chord |
| Hierarchy or part of whole | Tree, treemap, sunburst with drill-down | d3 hierarchy |
| Where | Map with projection, legend, missing-data color | d3-geo with local GeoJSON |
| What happens if parameter changes | Simulation or function plotter with controls | Canvas or SVG + JS |
| Which rows match | Sortable, filterable table | HTML + JS |
| 3D structure | 3D scene with orbit controls and orthogonal views | A 3D library |

Static answer, print or paper: the publication-figures method instead.

## Single-file HTML rules

- One root element with a unique ID; scope every CSS rule and selector to it so the page can be embedded.
- Libraries from an allowed CDN origin with an exact version (`https://cdn.jsdelivr.net/npm/d3@7.9.0/dist/d3.min.js`), `crossorigin="anonymous"`, and a Subresource Integrity hash when the hosting policy requires one (compute it from the exact file, never guess). Never `@latest`, never an unpinned URL, no eval-based libraries.
- Prefer native SVG and CSS for simple visuals; load a library only when its scales, layouts or interactions earn it.
- Embed data as inert JSON (`<script type="application/json">` + `JSON.parse`), aggregated to what the view needs; never interpolate data into executable code.
- Write every label and data-derived string with `textContent` or d3 `.text()`; validate and sanitize external data before rendering.
- No credentials, tokens or private endpoints in the HTML. A CDN is for public assets only; authenticated data needs a server-side binding, not a key in the page.
- Show a readable fallback while loading and a visible error state if a library fails, with the data table still usable.
- Separate the data transformation layer (parse, validate, aggregate) from rendering so it can be tested.
- Keep a useful initial state in the markup; local JS handles filters, selections and parameter changes.
- Write behavior as named, parameterized functions (`drawSeries(key, color)`), so a later fix is one changed call instead of a rewrite.
- Canvas charts with `responsive: true, maintainAspectRatio: false` need a wrapper `div` with `position: relative` and a fixed height; without it the resize loop grows the chart without bound. Never size layout with the canvas `height` attribute.
- 3D scenes: know the library's axis convention (a right-handed Y-up system means the long axis of a vehicle runs along Z, wings along X); verify orientation in the rendered view.
- End reports with a collapsible method section: source, period, filters, formulas, what the marks mean.

## Performance thresholds

| Situation | Action |
|---|---|
| More than about 1,000 animated DOM elements | Reduce, aggregate, or stop animating |
| More than about 5,000 marks | Canvas (or WebGL) instead of SVG; `d3.quadtree` for hit testing |
| Dense data at overview zoom | Aggregate per zoom level (bins, hexbin, summary lines); reveal detail when zoomed |
| Resize, brush, pointer handlers | Debounce or batch to one `requestAnimationFrame` |
| Large dataset in the page | Pre-aggregate before embedding; keep the page within a few MB |
| Target | 30 fps or better while interacting with the largest expected dataset |

## Quality checklist

Function
- [ ] Every control has a handler and a visible label; keyboard reaches every interactive mark (`tabindex`, `aria-label`) with a visible focus ring.
- [ ] Information is never hover-only; touch can reach it; targets are at least 44 px.
- [ ] All displayed numbers are rounded and carry units.
- [ ] The chart fits its container at 375, 768 and 1440 px wide without horizontal page scroll; labels stay readable rather than shrinking.
- [ ] Resize, unmount and page hide clean up observers, simulations, timers and listeners.

Visual
- [ ] Encodings are honest: bars from zero, area scales by area, no smoothing of measured points, diverging centers meaningful.
- [ ] Colors from a colorblind-safe set, paired with shape, dash or label; contrast meets the targets in both light and dark schemes.
- [ ] One accent at most; legends replaced by direct labels where few series.
- [ ] Reduced motion respected: transitions off or instant, simulations settled before drawing.

Content
- [ ] The title states the finding or the question; subtitle gives units, period and source.
- [ ] Proposed or illustrative data is labelled; observed data is traceable to its source.
- [ ] A data table or download and a short method note are present.

## Verify in a real browser

Hosting or writing a file proves neither rendering nor data access. Before calling it done:

1. `python3 scripts/viz_lint.py page.html --strict` exits 0.
2. Open the page in a real or headless browser (the platform's browser tool or a headless automation library). Check the console has no errors, the library loaded, and the chart shows data.
3. Spot-check three rendered values against the source data.
4. Resize to 375, 768 and 1440 px; switch light and dark color schemes; enable reduced motion.
5. Keyboard only: Tab through marks and controls, read tooltips, reset zoom.
6. Block the CDN (offline mode) once: the fallback message and the data table must remain.
7. Load the largest expected dataset and watch interaction smoothness.

Report any check you could not run as not verified, and do not promise that PNG exports keep externally loaded fonts or styles without checking the exported image.
