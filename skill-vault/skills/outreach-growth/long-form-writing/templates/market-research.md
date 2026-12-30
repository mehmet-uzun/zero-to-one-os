# Format: market research write-up

For a written market picture: definition, size, segments, competitors, customer insight, trends. The numbers come from sizing work (`market-opportunity-research`) or from the sources provided; this template turns them into a readable piece.

## Gate

```bash
python3 scripts/content_gates.py market.md --format market-research
```

Defaults: at least 1500 words, paragraphs up to 200 words, at least 1 chart or table image, freshness marker, table of contents.

## Skeleton

```markdown
# [Market] in [region]: [main finding]

Date: YYYY-MM-DD | Data as of: YYYY-MM

## Executive summary

## Contents

## Market definition
What is in and out of scope; category boundaries.

## Size and growth
TAM, SAM, SOM or the available equivalent; method (top-down, bottom-up); every number with source and year.

## Segments
| Segment | Size | Growth | Needs | Notes |

## Competitive landscape
Main players by segment, positioning, gaps (no unverifiable revenue figures).

## Customer insight
Jobs, pains, buying triggers, objections; quotes with source.

## Trends and drivers
Technology, regulation, behavior; evidence for each.

## Implications
What this means for the reader's decision.

## Methodology and limitations

## Sources
```

## Rules

- Never present an estimate as a measured figure; label `[estimate]` and show the calculation.
- Cite year and publisher for every market number; flag figures older than 24 months.
- Where sources disagree on size, show the range and explain the difference.

## Citation style

Numbered references `[n]`; every table and chart has a source line.
