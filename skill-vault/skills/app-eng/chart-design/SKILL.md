---
name: chart-design
description: "Decide how to chart data before writing code, library-agnostic: takeaway title, chart form choice, direct labels, highlight, honest axes, caveats; critique an existing chart. TR: hangi grafik, grafik seçimi, grafiği netleştir, veri hikayesi, dürüst eksen."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Chart design

Decide what shape the data takes and how it is encoded, before any chart code exists, so a reader gets the finding in a few seconds and no encoding choice misleads them.

This is the decision layer above any library or visual style. It picks the form, the emphasis, the labels and the caveats; the destination's existing palette or design system supplies colors and type. The output is a chart brief that whichever tool draws the chart can follow.

## When to use

- Charting survey results, benchmarks, usage metrics, experiment results or research findings for a post, brief, deck, report or chat answer.
- "Which chart should I use?", or the default bar chart buries the point.
- Critiquing or fixing an existing chart (critique mode, below).
- Before `editorial-diagrams`, `publication-figures`, `interactive-web-viz` or `live-kpi-dashboard` draw a chart: they take form and encoding decisions from here.
- An argument with no numbers that still deserves a figure (claim to geometry, below).

## When not to use

- Rendering the file itself: build in the destination tool after the brief is settled (see step 9).
- Diagrams of systems, processes or code: `editorial-diagrams`, `docs-text-diagrams`, `codebase-diagrammer`.
- Choosing the statistical test or model: this skill starts from numbers that are already computed.
- Building a palette or design tokens: use the destination's design system.

## Steps

1. **Decide whether to visualize at all.** Skip the chart when the answer is one fact or number, the topic is purely textual, a code snippet is the answer, the person is venting, or they asked for brevity. Test: would the reader screenshot or save this visual to refer back to? If not, write text.
2. **Write the takeaway.** Finish the sentence "The point of this chart is ___." If you cannot, you have a table, not a chart, and no form will save it. That sentence becomes the headline in one of two legal modes:
   - *Claim*, for comparisons and analysis: "Burnout is rising while optimism falls."
   - *Question verbatim*, when the chart is an answer distribution: "How worried are you about layoffs?"
   Never a field name. "Burnout by company size" is a spreadsheet tab, not a headline.
3. **Classify what the data does:** distribution, ranking, comparison, trend, correlation, composition, qualitative, or a non-numeric argument.
4. **Pick the form** from the picker below. Read that form's entry in [references/forms.md](references/forms.md), especially its failure mode. If your data triggers the failure mode, take the alternative listed there. For a non-numeric argument use the claim-to-geometry table instead.
5. **Assign encoding channels by perceptual accuracy:** position on a common scale, then length, then angle or area, then color. Put the comparison the headline makes on the most accurate channel.
6. **Apply the six decisions** (below). They matter more than the form.
7. **Run the honest-encoding guardrails** in [references/honest-encoding.md](references/honest-encoding.md): baselines, uncertainty, missing data, transformations, color redundancy, number formatting.
8. **Write the caption or subtitle.** Lead with the finding, then what the reader needs to trust it: n, what an interval or band means (or "single run", "single sample"), transformations, as-of date, source. If there is no real data and coordinates are estimated, label the chart "schematic".
9. **Hand off a chart brief** (template below) to the tool that draws it: `editorial-diagrams` for a polished standalone HTML/SVG figure, `publication-figures` for papers and reports in Python, `interactive-web-viz` for an explorable browser chart, `live-kpi-dashboard` for a self-refreshing dashboard, or the project's own chart code.
10. **Render it and look at the pixels**, not the DOM or the spec. Run the pre-ship checklist under Verification, fix what you see and re-render.

## The picker

| What the data does | Reach for | Form # |
|---|---|---|
| One question, 3-6 ordered answers | Ordered column, waffle, nested bands | 1, 6, 7 |
| One question, many multi-select answers | Ranked bar, valence bar | 3, 4 |
| Same metric, two points in time | Paired columns, slope | 2, 9 |
| Same metric, 3+ points in time | Time-series area, bump | 13, 18 |
| One metric across 7-10 ordered buckets | Staircase column | 14 |
| One metric across many unordered segments | Small multiples, dot plot | 8, 17 |
| Signed score (-100 to +100, net, delta) | Diverging bar | 5 |
| Two groups compared across many rows | Dumbbell | 16 |
| Agreement (Likert) across several statements | Centered stacked row | 19 |
| Segments by several metrics | Pill matrix | 10 |
| Open-text answers | Word cloud, coded theme bar | 11, 3 |
| A relationship the numbers cannot carry | Metaphor diagram, two-column flow | 12, 20 |
| A named segmentation from clustering | Persona cards | 15 |
| Two dimensions, few labeled points | Named-quadrant scatter | 21 |
| Many observations of one continuous variable | Histogram or strip plot | A1 |
| Two continuous variables, many points | Scatter with fit | A2 |
| A trend whose uncertainty matters | Line with interval band | A3 |
| A 2D grid, sweep or confusion matrix | Heatmap | A4 |

Forms 1-21 serve editorial deliverables; A1-A4 are analytical forms usually drawn by `publication-figures` or `interactive-web-viz`. Full catalog with mockups and failure modes: [references/forms.md](references/forms.md).

## Six decisions that matter more than the form

1. **Takeaway headline first** (step 2). The chart argues the headline, it does not present the table.
2. **Print every value.** The reader never estimates against an axis; the number sits next to its mark. This is what earns decision 3.
3. **Delete the axis.** Baseline only: no y-axis, no gridlines, no ticks. Exceptions: time series and slope charts, where the shape is the message and needs a reference grid, and analytical or scientific figures, which keep labeled axes with units.
4. **No legend when a direct label fits.** The category name sits on or beside its mark. A legend is justified only when one key serves several panels (small multiples) or encodes a dimension orthogonal to position (valence, group membership). Name series at their line end instead of in a legend.
5. **Highlight at most two, mute the rest.** Only the subjects named in the headline get emphasis; everything else recedes into one muted treatment. If the highlighted subject is not actually the outlier, the chart has disproved your headline: change the headline, not the data.
6. **Show the caveat in-frame.** Small n, margin of error, non-response, "multi-select, so percentages sum past 100": put it in the chart, not a footnote. A dashed outline on a non-significant bar with a bracket reading "difference within margin of error" is more credible than a clean chart plus a disclaimer nobody reads.

One restraint on top: **at most one annotation.** Point at the thing a reader would otherwise miss. Zero is fine; two is clutter.

## Encoding rules of thumb

- **Color means something or it is not there.** Do not color bars that a label already distinguishes. Reserve saturation for the subject of the headline: one accent, on the element that proves the claim.
- **Sequential ramp for magnitude or rank, diverging ramp for signed values, categorical hues for identity.** Mixing these up is the most common way a chart lies.
- **Per-column scales in a matrix.** In a pill matrix each metric gets its own ramp and direction, otherwise "dark means high" fights "dark means bad".
- **Neutral is an unfilled outline, not grey.** Grey reads as missing data.
- **Redundant encoding is fine where there is no axis.** A word cloud can size and color by frequency.
- **Order carries meaning.** Sort by value unless categories are inherently ordered (time, buckets, Likert). Keep one order across every panel of a small multiple.
- **Bars start at zero, always.** If zero is not meaningful for the metric, you wanted a dot plot (form 17), not a bar.
- **Color is never the only cue.** Pair it with a label, marker, line style, hatching or position; never rely on red against green alone.
- **Anthropomorphize only human subjects.** People grids and persona illustrations earn their keep for sentiment and headcount, and read as cheap for latency and revenue.
- **Aspect ratio is part of the encoding.** A time series near 2:1 shows rates of change fairly; a tall narrow frame exaggerates every move.

## Claim to geometry (arguments without numbers)

Write the one sentence the figure must prove, name its structure, and render that structure so the reader believes the sentence before reading it. The sentence becomes the caption verbatim.

| If the claim is about | Render it as |
|---|---|
| A spectrum, more versus less, a gradient | Ordered cells along one axis with a rising fill |
| Ranked magnitudes or shares | Horizontal bars on a real axis (form 3) |
| A sequence with a tipping point | A stage row with a marker that pauses at the stage where state flips |
| Mutual causation, a feedback relationship | Two coupled loops joined by a bridge |
| A branch or decision under uncertainty | A node-and-branch tree |
| Dispatch: one known rule sends each item to exactly one lane | Keyed rows sharing one spine (rows read faster than a fanned tree when lanes carry text) |
| One thing changing form, a pipeline | A stage rail with a distinct glyph per stage |
| Accumulation toward a target | A filling bar with a threshold tick |
| A boundary, inside versus outside | A framed region and one crossing |
| A distribution, where mass sits | A dot strip or small multiples |

If nothing fits, compose a new primitive from basic marks (cells, bars, nodes, rails, frames). Novel shapes are welcome; the restraint is what stays constant: one accent on the point, hairlines, no decoration. If you cannot name the single element that proves the claim, the figure has no thesis yet: go back to the sentence.

**Motion** only when it demonstrates the claim (a marker that pauses before a boundary, a pulse crossing between two loops), 2-6 seconds, and always disabled under `prefers-reduced-motion`. Static is often better.

## Critique mode (existing chart)

1. Write down the headline the chart currently implies and the finding the data actually supports; if they differ, that is finding one.
2. Classify what the data does and check the current form against the picker and its failure mode.
3. Run the pre-ship checklist and the honest-encoding guardrails against the rendered image.
4. Return fixes ordered by impact: misleading encoding first (baseline, scale, dual axes, color as sole cue), then the takeaway (headline, highlight), then legibility (labels, legend, annotation count). For each fix give the concrete change, not a principle.

## Chart brief template

```
Takeaway headline: <one sentence>        Mode: claim | question verbatim
Data does: <distribution | ranking | comparison | trend | correlation | composition | qualitative | argument>
Form: <#, name>; failure mode checked: <why it does not apply>
Encoding: position = <..>; length = <..>; color = <sequential | diverging | categorical>, accent on <element>
Highlight (max 2): <subjects>; everything else muted
Labels: values printed on marks: yes | no (why); axis kept: no | yes (why); legend: none | <why needed>
Annotation (max 1): <text and target>
Caveats in frame: n = <..>; uncertainty = <SD | SE | CI | percentile | single run>; <multi-select, missing data, exclusions>
Caption: <finding first, then method facts>
Alt text: <the finding and the key numbers in one or two sentences>
Destination: <editorial-diagrams | publication-figures | interactive-web-viz | live-kpi-dashboard | project chart code>; palette from <design system>
```

## Verification

Read the rendered image and answer each; a "no" is a fix, not a note.

- [ ] Headline states a finding or asks the literal question, never a field name.
- [ ] Every mark carries its value, legible at 50% zoom (or the axis is kept for a stated reason).
- [ ] No legend that direct labels could have replaced.
- [ ] Emphasis lands on the subject of the headline; everything else recedes; one accent.
- [ ] The longest label does not collide with, wrap under or overflow its mark.
- [ ] Bars and filled areas start at zero; any non-zero baseline on dots or lines is disclosed.
- [ ] At most one annotation.
- [ ] Squint test: at 25% zoom the shape of the answer still reads.
- [ ] Caveats (n, uncertainty, multi-select, missing data) are visible in-frame.
- [ ] Every displayed number is rounded and formatted; quoted statistics match the source exactly.
- [ ] Color is not the only cue; contrast holds in light and dark rendering.
- [ ] The chosen form's own failure mode from `references/forms.md` does not apply.
- [ ] Motion, if any, demonstrates the claim and stops under reduced motion.

## Pitfalls

- **Picking the form before the takeaway.** The form follows the sentence; a chart with no sentence is decoration.
- **Highlighting everything.** Color on every bar is no emphasis at all.
- **Pie and donut charts.** Nested bands (form 7) show the same composition plus cumulative totals, and ordered columns (form 1) show it with comparable lengths.
- **Dual y-axes.** The apparent correlation is manufactured by the scaling you chose; use aligned panels sharing the x-axis.
- **Radar or spider charts.** Area grows with the square of the values and the shape changes when you reorder axes; use a pill matrix (form 10).
- **Gauges and speedometers.** Enormous ink for one number; write the number.
- **3D, decorative gradients, drop shadows on data marks.**
- **Treemaps under about 15 items.** A ranked bar compares lengths, which the eye reads better than areas.
- **Truncated bar axes.** Never on bars or filled areas; a dot plot can start where the data lives.
- **Encoding an arguable judgment.** If reasonable people would sort categories differently, do not encode valence as if it were fact.
- **Rounding a quoted statistic into a new claim.** "73% increase" stays "73% increase", not "a significant increase".

## References

- [references/forms.md](references/forms.md): 21 editorial forms and 4 analytical forms, each with a mockup, when to use it and when it stops working.
- [references/honest-encoding.md](references/honest-encoding.md): integrity guardrails, uncertainty and caption rules, missing data, transformations, color and accessibility, number formatting.
- [references/narrative.md](references/narrative.md): story frames for reports and decks, progressive reveal, contrast, headline formula, uncertainty language, and the hook, visual, narration pattern for chat answers.
