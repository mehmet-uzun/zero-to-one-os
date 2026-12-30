# Number refresh: update values across a deck

Use when a figure changes (quarterly update, rebased data, "change all the $485M to $512M"). The deck is the source of truth for formatting; you only change values. Four phases, and the third is an approval gate: do not edit before the user has seen the plan.

## 1. Get the mapping

- Pasted mapping ("revenue 485 to 512"), an old/new column in a workbook, or just new values.
- Confirm every mapping before touching anything; a value mapped to the wrong metric is a quiet disaster.
- Ask whether derived numbers (growth rates, shares, margins) should be recalculated or left alone. That is the user's call.

## 2. Find every variant

Read every slide. For each old value find all instances, including ones that look different:

| Variant | Example |
|---|---|
| Scale | `$485M`, `$0.485B`, `$485,000,000` |
| Precision | `$485M`, `$485.0M`, `~$485M` |
| Unit spelling | `$485M`, `$485MM`, `$485 million`, `485M` |
| Embedded | "grew to $485M", "a $485M business", axis labels |

Places numbers hide: text boxes, table cells, chart data labels and axis labels, the chart's source data (the numbers driving the bars), footnotes and source lines, speaker notes.

## 3. Present the plan and wait

List old to new per value with slide and exact text, then a FLAGGED group for derived numbers not in the mapping:

```
$485M -> $512M (Revenue)
  Slide 3  title: "Revenue grew to $485M"
  Slide 8  chart axis label: "485"
  Slide 15 footnote: "$485.0 million in FY24 revenue"
FLAGGED, possibly derived, not in mapping:
  Slide 3  "+15% YoY" (stale if the base changed?)
```

Do not silently fix or silently leave flagged items. Get approval (proceed, proceed without flagged, or revise).

## 4. Execute the smallest edit and report

- Back up the file first when editing XML.
- Text in a shape: change only the value; font, size, colour, bold stay as they were.
- Table cell: change the cell only.
- Chart: update the underlying series values, not just the label, or the chart lies (`pptx_edit.py --chart-data`).
- Match the deck's unit style (`$MM`) over the mapping's (`$M`).
- Do not rebuild slides. If the narrative no longer fits the new numbers ("margins compressed" but they rose), flag it.
- Re-render edited slides: a longer number can overflow its box or widen a table column.
- Report what changed (past tense) and what stayed flagged and unchanged.
