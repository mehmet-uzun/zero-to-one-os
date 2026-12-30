# Format: research article (non-peer-reviewed)

For a research-style write-up of original work or analysis published on a blog, a report series or an internal wiki: a question, a method, findings. For peer-reviewed manuscripts, grant text or theses use `scientific-writing` instead; its reporting and citation rules are stricter.

## Gate

```bash
python3 scripts/content_gates.py article.md --format research-article
```

Defaults: at least 2000 words, paragraphs up to 250 words. No title, image or freshness gate.

## Skeleton

```markdown
# [Finding-led title]

## Summary
Question, method in one sentence, main findings, why they matter.

## Introduction
Context, the gap, the research question.

## Method
Data sources, sample, period, tools, analysis steps; enough to reproduce.

## Findings
One subsection per finding, each with its evidence (tables, figures).

## Discussion
Interpretation, comparison with prior work, alternative explanations.

## Limitations

## Conclusion

## References
Author, A. (Year). Title. Publisher. Link.
```

## Rules

- Separate observation from interpretation.
- Report negative or null results honestly.
- Every reference must exist and say what it is cited for; never cite a source you have not read.

## Citation style

Author-year in text, for example (Acme Research, 2025), with a full reference list.
