# Scales and color in d3

## Scale chooser

| Data to position or size | Scale | Rules |
|---|---|---|
| Quantity on an axis or bar length | `d3.scaleLinear()` | Bars and areas: domain starts at 0. `.nice()` for round ticks |
| Values spanning orders of magnitude | `d3.scaleLog()` | Domain strictly positive; decide and disclose what happens to zeros |
| Signed values spanning orders of magnitude | `d3.scaleSymlog()` | Disclose the linear region (`.constant()`) |
| Circle size from a value | `d3.scaleSqrt()` | Area encodes the value; radius from 0 |
| Time | `d3.scaleTime()` / `d3.scaleUtc()` | Parse dates once in the data layer; prefer UTC for data from servers |
| Categories as bands (bars, heatmap cells) | `d3.scaleBand()` | `.padding()`, `.bandwidth()` |
| Categories as points | `d3.scalePoint()` | Categorical axis for dots or lines |
| Category to color or shape | `d3.scaleOrdinal()` | Fix `.domain()` so colors stay stable across filters; `.unknown(grey)` |
| Continuous to classes, equal width | `d3.scaleQuantize()` | `.thresholds()` for the legend |
| Continuous to classes, equal counts | `d3.scaleQuantile()` | Classes differ in width: label the breaks |
| Continuous to classes, chosen breaks | `d3.scaleThreshold()` | Domain = breakpoints, range = one more color than breaks |
| Continuous to color | `d3.scaleSequential(interp)` | Sequential interpolator, explicit domain |
| Continuous around a meaningful center | `d3.scaleDiverging(interp).domain([min, center, max])` | The center must mean something |

Utilities: `.nice(count)` rounds the domain, `.clamp(true)` stops out-of-range values from leaving the plot (and hides that they are out of range: mark them), `.ticks(n)` and `.tickFormat(n, ".2f")` for axes, `.copy()` before a zoom rescale, `.invert(px)` for brushing and pointer lookups. Time ticks: `x.ticks(d3.utcMonth.every(3))`, format with `d3.utcFormat("%Y-%m")`.

Choosing between linear and log is a decision about the claim (differences vs ratios), not an automatic switch on data range; if you switch automatically, label the axis as log.

## Number display

Round every number shown on screen: `new Intl.NumberFormat("en", { maximumFractionDigits: 1 })` or `d3.format(",.1f")`. JavaScript float math leaks artifacts (`0.1 + 0.2`). Show units next to values in tooltips and axis titles.

## Categorical color

Colorblind-safe values (the cvd8 set): the first five reach 3:1 against white and suit thin lines and small marks; orange, sky blue and yellow need outlines or larger marks on white.

```javascript
const CVD5_ON_WHITE = ["#0072B2", "#D55E00", "#009E73", "#CC79A7", "#000000"];
const CVD8 = ["#E69F00", "#56B4E9", "#009E73", "#F0E442", "#0072B2", "#D55E00", "#CC79A7", "#000000"];
const color = d3.scaleOrdinal().domain(categories).range(CVD5_ON_WHITE).unknown("#9e9e9e");
```

On dark backgrounds use the lighter members (`#56B4E9`, `#E69F00`, `#009E73`, `#CC79A7`, `#F0E442`) and re-check contrast. Built-in schemes such as `d3.schemeTableau10` or `d3.schemeCategory10` are not designed for color-vision deficiency; if you use them, add shapes, dashes or direct labels and check with a simulator. More than about 7 categories: group, facet, or label directly; past 12, color stops being an encoding.

## Sequential and diverging color

| Need | Interpolator | Avoid |
|---|---|---|
| Ordered magnitude | `d3.interpolateViridis`, `d3.interpolateCividis`, `d3.interpolateBlues` | Rainbow (`interpolateRainbow`, `interpolateSinebow`) and `interpolateTurbo` for ordered data: bright bands invent edges |
| Signed values around zero | `d3.interpolateRdBu`, `d3.interpolateBrBG`, `d3.interpolatePuOr` with `scaleDiverging([min, 0, max])` | `interpolateRdYlGn` (red-green), autoscaled midpoints |
| Few ordered classes | `d3.schemeBlues[k]`, `d3.quantize(d3.interpolateViridis, k)` | More classes than the reader can tell apart (keep k at 7 or fewer) |
| Custom two-color ramp | `d3.scaleLinear().range(["#e8f4f8", "#006d9c"]).interpolate(d3.interpolateLab)` | RGB interpolation between distant hues (muddy midpoints) |

Missing data gets its own neutral color and a legend entry; it never falls at the low end of the ramp. Canvas cannot read CSS variables: resolve colors with `getComputedStyle(root).getPropertyValue("--viz-series-1")` and redraw when the color scheme changes (`matchMedia("(prefers-color-scheme: dark)").addEventListener("change", redraw)`).

## Semantic color

Status colors (good/warning/bad) are a convention, not a universal language, and red/green pairs fail for the most common color-vision deficiency. Always pair status color with a text label or icon shape. Keep temperature ramps intuitive (warm = high). Use one accent for the single thing you want noticed; everything else stays neutral.

## Contrast targets (WCAG 2.2)

| Element | Minimum |
|---|---|
| Body text, tick labels, tooltips | 4.5:1 against the background |
| Large text (about 18 px regular or 14 px bold and up) | 3:1 |
| Marks, lines, focus indicators and controls needed to understand the chart | 3:1 against adjacent colors |

Test color-vision deficiencies with the browser's rendering emulation (for example the "Emulate vision deficiencies" panel in Chromium developer tools) or a desktop simulator. Grayscale is a useful extra check, not a substitute.
