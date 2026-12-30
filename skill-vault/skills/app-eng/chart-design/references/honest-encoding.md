# Honest encoding guardrails

Run these after the form is chosen and before the brief is handed off. A chart that looks impressive but misrepresents the data is worse than no chart.

## Non-negotiable

- Never alter, hide, invent or selectively enhance data to improve a figure. Do not drop an inconvenient point, smooth away a dip, or upsample an image as if detail increased.
- Keep the source: raw table or file path, exclusions, missing-value codes, normalization, binning, smoothing and random seeds. A figure whose data or script is gone cannot be corrected.
- Every plotted number comes from the data or a run. Never plot a remembered, rounded or plausible number, and never leave synthetic demo data in something that ships.
- If there is no real data (an illustrative chart built from a sentence), estimated coordinates are allowed only when the chart is labeled "schematic".
- Quoted statistics are preserved exactly. Display formatting may round, but must not change the claim: "73% increase" stays "73% increase", not "a significant increase", and a source's "41.2%" is not rewritten as "about 40%".

## Baselines and scales

| Mark | Rule |
|---|---|
| Bars, filled areas, stacked shapes | Start at zero. Length and area are measured from the baseline. |
| Dots, lines | A non-zero range is valid; show the context and disclose the start value or any axis break. |
| Diverging bars | Symmetric scale around a meaningful zero, even when all values sit on one side. |
| Areas and bubbles | Scale area, not radius or diameter. No decorative 3D. |
| Log axes | Label the base and say how zero and negative values were handled. |
| Small multiples and compared panels | One shared scale, or a loud statement that scales differ. Same category order in every panel. |
| Two quantities on one chart | Prefer aligned panels sharing the x-axis over dual y-axes; dual axes manufacture correlation through scaling. |
| Time series | Aspect ratio near 2:1 so slopes read fairly; never truncate a filled area. |

## Uncertainty and sample

- Name the interval: SD, SE, confidence interval (with level), percentile range or posterior interval. A bar or band without a stated meaning is decoration.
- State n and the unit of replication (respondents, seeds, devices, days). One run or one sample is stated as such ("single run") instead of implying more.
- Show raw observations when feasible.
- A difference within the margin of error is shown, not hidden: a dashed or hatched mark plus a short bracket ("difference within margin of error").
- Use language that matches the design: "associated with" for observational data; causal wording only when the design supports it.

## Missing, zero, censored, excluded

- Keep them distinct. Missing is a gap or an explicit "no data" mark, zero is a value, censored values are marked as bounds, excluded points are counted in the caption.
- Do not silently connect a line across missing observations; break the line or draw the interpolated segment in a different style and say so.
- Multi-select questions: say that percentages sum past 100.

## Transformations

- Normalization: state the formula or reference ("indexed to January = 100", "per 1,000 users") and keep limits consistent across compared panels.
- Binning and smoothing: state bin edges or width, window or bandwidth and method; check the story survives a reasonable alternative.
- Aggregation: say what was averaged and over what (mean of daily values is not the daily mean of events).
- Images: preserve originals, disclose whole-image adjustments, show a scale bar.

## Color and accessibility

- Choose the ramp by data meaning: categorical for identity, sequential for magnitude or rank, diverging for signed values around a meaningful midpoint, cyclic for angles or time of day.
- Never use a rainbow ramp (jet, hsv) for magnitude; it invents boundaries that are not in the data.
- Color is never the only cue. Pair it with direct labels, markers, line styles, hatching or panel separation. Never rely on red against green alone.
- Contrast at the rendered size: 4.5:1 for normal text, 3:1 for large text and for graphical objects needed to understand the chart. A grayscale preview is a useful screen, not a complete color-vision test.
- Check the chart in both light and dark rendering when the destination supports both.
- Provide alt text that states the finding and the key numbers, and for web delivery the underlying data table. Interactive hover is not a substitute for labels, alt text, keyboard access or a static fallback.

## Numbers on screen

- Every displayed number goes through a formatter (`Math.round`, `toFixed(n)`, `Intl.NumberFormat`, a format string). Floating-point artifacts such as 0.30000000000000004 must never reach the reader.
- Use one precision per series and units on every value or once in the header. Thousands separators for large numbers.
- Tooltips show the exact value with units and appropriate precision, not just the visual position.
- Labels or values that come from external data are escaped before they are inserted into HTML or SVG.

## Valence and judgment

- Encode valence (positive, neutral, negative) only when the assignment is indisputable. If reasonable people would sort categories differently, leave the channel empty.
- A highlighted subject must actually be the outlier the headline names. If the data disagrees, change the headline.
