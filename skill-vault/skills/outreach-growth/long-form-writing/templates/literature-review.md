# Format: literature review (narrative)

For a written synthesis of what existing sources say on a question. Finding and screening papers belongs to `literature-review` (search and screening); this template writes up the synthesis from the sources already collected.

## Gate

```bash
python3 scripts/content_gates.py review.md --format literature-review
```

Defaults: at least 2000 words, paragraphs up to 250 words. No title, image or freshness gate.

## Skeleton

```markdown
# [Topic]: what the evidence says about [question]

## Scope and question
The question, inclusion and exclusion criteria, period covered.

## How sources were found
Databases, search terms, screening, number of sources kept.

## Themes
One section per theme: what the sources agree on, with citations.

## Disagreements
Where sources conflict, why (method, sample, period), which side has stronger evidence.

## Gaps
What no source answers yet.

## Conclusion
The current best answer and its confidence.

## References
```

## Rules

- Organize by theme, not source by source.
- Disagreements are the most valuable part; do not smooth them over.
- Mark single-source claims and self-reported figures.
- Cite only sources actually read.

## Citation style

Author-year in text with a full reference list; include DOI or link where available.
