# Format: whitepaper

For an argued position on a problem and an approach, aimed at decision makers and evaluators. Evidence-heavy, vendor-neutral in tone even when a vendor publishes it.

## Gate

```bash
python3 scripts/content_gates.py paper.md --format whitepaper
```

Defaults: at least 2500 words, paragraphs up to 200 words, at least 1 figure, freshness marker, table of contents. No title-length gate.

## Skeleton

```markdown
# [Title: the problem and the claimed answer]

Published: YYYY-MM-DD | Version: 1.0

## Executive summary
Problem, why now, the approach, key evidence, recommendation. One page.

## Contents

## The problem
Scope, who is affected, cost of the status quo, with sources.

## Why existing approaches fall short
Fair description of alternatives and their limits.

## The approach
Principles, architecture or method; diagrams.

## Evidence
Data, pilots, benchmarks, case results; methodology for each.

## Implementation considerations
Prerequisites, risks, costs, timeline, what to measure.

## Conclusion and recommendations

## About this paper
Authors' roles, methodology note, conflicts of interest.

## References
[1] Organization or author, title, year, link.
```

## Rules

- Lead every section with its conclusion; executives may read only the first sentences.
- Separate evidence from claims; label estimates and forward-looking statements.
- Treat competitors and alternatives fairly; a strawman costs credibility with evaluators.
- Figures: numbered, captioned, sourced.

## Citation style

Numbered references `[n]` with a References list; every figure and table has a source line.
