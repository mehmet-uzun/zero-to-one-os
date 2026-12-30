# Sourced infographics

An infographic is only as good as its numbers. Collect and record the facts first, then design, then check every label against the record.

## Contents

- [Types](#types)
- [Sourced data first](#sourced-data-first)
- [Prompt rules](#prompt-rules)
- [Design rules](#design-rules)
- [Colorblind-safe palettes](#colorblind-safe-palettes)
- [Quality threshold and review](#quality-threshold-and-review)
- [Raster or vector output](#raster-or-vector-output)
- [Alt text for complex graphics](#alt-text-for-complex-graphics)
- [Checklist](#checklist)

## Types

| Type | For | Key elements | Data shape |
|---|---|---|---|
| statistical | numbers, percentages, survey results | big numeric callouts, bar, donut or line, trend markers | 3-6 values with units and a source |
| timeline | history, milestones, evolution | chronological axis, date markers, event nodes | dated events |
| process | how-to, workflows | numbered steps, arrows, action icons | 3-7 ordered steps |
| comparison | options, pros and cons, before and after | side-by-side columns, matched rows, check and cross marks | 2-3 options x matching criteria |
| list | tips, facts, key points | numbered or bulleted items with icons | 5-9 short items |
| geographic | regional data | map, color scale, legend | region-value pairs |
| hierarchical | levels, priorities, org structures | pyramid or tree, size progression | ordered levels |
| visual metaphor | a system explained through a familiar object | central image, labeled parts, leader lines | part-role pairs |
| social | one shareable message | bold headline, minimal text, one number | one fact and one takeaway |

## Sourced data first

1. List the claims the infographic will show.
2. For each, find a primary or reputable source (research capability, or user-supplied data). Prefer recent sources; note the date.
3. Write `sources.md` before writing the prompt:

   ```markdown
   # Sources for 02-infographic-adoption-rates

   | Figure shown | Exact value in source | Source | Date | Note |
   |---|---|---|---|---|
   | Share of teams using X | 42% | <title>, <URL or citation> | 2026-03 | survey, n=1,200 |
   ```

4. Keep the source's exact value and precision. Never round, convert or "simplify" a figure beyond what the source states; if two sources disagree, show the range or pick one and say which.
5. Unsourced claims do not go into the image. If the user supplies the data, record "user-supplied" as the source.

## Prompt rules

- Be specific: "5 benefits: reduces stress, improves focus, better sleep, lower blood pressure, emotional balance", not "a meditation infographic".
- Put the exact figures in LABELS: "Market grew from $10B (2020) to $45B (2025)", not "market is growing".
- Specify visual elements: "timeline with 5 milestones, one icon per event".
- Name the layout and reading direction; one dominant takeaway.
- Name the palette with hex values and add the "rendering guidance only" sentence so color names are not drawn as text.
- Ask for no figure numbers or captions inside the image ("Figure 1:" is added by the document).

## Design rules

| Rule | Value |
|---|---|
| Visual versus text area | about 60% visuals, 40% text |
| Story | hook 10-15% of the space, body 70-80%, takeaway 10-15% |
| Type sizes (print) | title 36-72 pt, section heads 24-36 pt, body 12-16 pt, labels at least 10 pt; at least 12 px on screen |
| Color distribution | 60% dominant, 30% secondary, 10% accent |
| Contrast | 4.5:1 normal text, 3:1 large text and graphics |
| White space | at least 5-10% margins; related items 8-16 px apart, unrelated 24-48 px, sections 48-72 px |
| Icons | hero 64-128 px, section 32-48 px, list 24-32 px; label any icon whose meaning is not obvious |
| Charts | bar for few comparisons, horizontal bar for many, line for trends, at most 5-7 pie slices, bar axes start at zero, no 3D |
| Numbers | consistent units and precision; give a reference point ("2x the previous year") only if the source supports it |
| Meaning | never color alone; add labels, patterns or shapes |

## Colorblind-safe palettes

Standard qualitative set (Okabe-Ito: seven chromatic colors plus black; often called the Wong palette, the most widely recommended):

| Role | Hex |
|---|---|
| Black | `#000000` |
| Orange | `#E69F00` |
| Sky blue | `#56B4E9` |
| Bluish green | `#009E73` |
| Yellow | `#F0E442` |
| Blue | `#0072B2` |
| Vermillion | `#D55E00` |
| Reddish purple | `#CC79A7` |

High-contrast 5-color set (legacy preset; not a full accessibility guarantee): ultramarine `#648FFF`, indigo `#785EF0`, magenta `#DC267F`, orange `#FE6100`, gold `#FFB000` (with black, white and gray `#808080` for text and neutrals).

Extended qualitative set for many categories (Tol-style muted palette: nine main colors; keep pale gray for missing data): `#332288`, `#88CCEE`, `#44AA99`, `#117733`, `#999933`, `#DDCC77`, `#CC6677`, `#882255`, `#AA4499`, `#DDDDDD`, `#888888`, plus black.

Check: the design still reads in grayscale and under a color-vision-deficiency simulator.

## Quality threshold and review

Score with `generated-image-judge` (single-asset mode); stop as soon as the score meets the threshold, at most three generations in total:

| Document type | Threshold |
|---|---|
| marketing, publication | 8.5 |
| report | 8.0 |
| general (default) | 7.5 |
| presentation | 6.5-7.5 |
| social, internal | 7.0 |
| draft | 6.5 |

Criteria, 0-2 points each: visual hierarchy and layout; typography and readability; data visualization (prominent numbers, clear labels); color and accessibility; overall impact (no visual bugs, achieves the goal). If the review cannot run, record `score: null, reviewed: false` and the reason; never invent a score. A passing score does not replace reading every label against `sources.md`: image models misspell and invent text, the AI quality score is not a factual check, and the review is advisory only.

## Raster or vector output

- Generated infographics are raster at the backend's resolution. For print, compute DPI = pixels / inches at final size; aim for 300 DPI (600+ for line art), and check the image at its final printed size.
- When exact numbers, labels or a vector file (PDF, SVG) are required, build the graphic in code instead (`editorial-diagrams` for diagrams, `chart-design` or `publication-figures` for charts) and use generation only for decorative elements.
- Wrapping a PNG in a PDF or EPS container does not make it vector; the effective resolution stays the pixel width divided by the printed inches.
- PNG for screen and slides; avoid JPEG for text-heavy graphics (artifacts).

## Alt text for complex graphics

A complex infographic needs more than a short alt attribute: give a one-sentence alt text that names the graphic and its main point, plus a readable data table or a long description (in the article body or a linked section) that carries every key value and relationship (W3C guidance for complex images).

## Checklist

- [ ] `sources.md` lists every figure with its exact value, source and date.
- [ ] Every label in the image matches `sources.md` character for character; no figure numbers inside the image.
- [ ] Every number, unit, label and source in the image compared one by one with the verified input (a quality score does not replace this).
- [ ] Short alt text plus a data table or long description for the complex graphic.
- [ ] Raster output: effective resolution checked as pixel width / printed inches; not treated as vector.
- [ ] Colorblind-safe palette; meaning not carried by color alone; readable in grayscale.
- [ ] Score recorded with threshold and critique, or `reviewed: false` with a reason.
- [ ] Captioned as an illustration of the cited data, with the sources listed in or under the article.
