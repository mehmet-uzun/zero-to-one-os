# Format: blog post

For informational and comparison intent: guides, explainers, opinion pieces, listicles. For the web article sub-types (how-to, listicle, comparison, pillar, review) see `references/web-article-types.md`.

## Gate

```bash
python3 scripts/content_gates.py post.md --format blog
```

Defaults: at least 1000 words, paragraphs up to 150 words, title 35-60 characters, at least 3 images, freshness marker, table of contents. Adjust per piece with `--min-words`, `--min-images`, `--title-range` when the brief says so; write to completeness, not to the floor.

## Skeleton

```markdown
---
title: "Hook-driven title, keyword early, 60 characters or fewer"
description: "120-160 characters: keyword plus the reason to click"
dateModified: YYYY-MM-DD
keyword: primary keyword
---

# Title

![Featured image: what it shows](featured.png)

Opening hook, 2-4 sentences: what most people get wrong, the counterintuitive truth, or the gap this post closes.

## Contents
- [First section](#first-section)
- ...

## First section: answers the core question first
Answer, proof, takeaway.
![Inline image 1: diagram, screenshot, comparison or chart](inline-1.png)

## Practical examples
At least one real scenario with concrete, sourced numbers.

## Common mistakes

## FAQ
3-5 questions people actually ask next.

## Next steps
One action; CTA only if the goal needs one.

## References
1. Source, title, date, link
```

## Title hook patterns

Pick one; keep the main keyword early and the title at 60 characters or fewer.

| Pattern | Example shape |
|---|---|
| Number plus specificity | "7 onboarding emails that cut first-week churn" |
| Audience-named guide | "Inventory forecasting: a guide for independent retailers" |
| Contrarian or myth-break | "Long posts don't rank because they're long. Here's what does" |
| Outcome promise plus proof | "How we halved support tickets without hiring" (only with real proof) |

Disqualifies a title: vague modifiers ("ultimate", "complete"), the keyword twice, "A comprehensive guide to...", a hook the body cannot deliver.

## Citation style

Inline links or numbered markers `[1]` with a References list. Every statistic carries one.

## Acceptance list

- [ ] Title carries a hook, not just the bare keyword
- [ ] Opening is a hook, not throat-clearing
- [ ] Table of contents mirrors the H2s
- [ ] Featured image plus at least 3 inline images that explain something (diagram, screenshot, comparison, chart; no decorative stock), each with alt text
- [ ] At least one real example with concrete numbers and a source
- [ ] FAQ with 3-5 real follow-up questions
- [ ] Passes the "last click" test
- [ ] Gate passes
