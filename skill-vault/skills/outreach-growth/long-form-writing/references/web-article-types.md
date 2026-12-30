# Web article types

Detect the intent and recommend the type before writing. All of these use the `blog` or `how-to` gate profile; adjust `--min-words` to the range below when the brief agrees.

| Intent signal | Type | Typical length | Best for |
|---|---|---|---|
| "How do I..." | How-to guide | 1,500-3,000 | Step-by-step processes |
| "Best X for Y", "Top N" | Listicle | 2,000-4,000 | Curation and comparison |
| Metrics or results provided | Case study | 1,500-2,500 | Proof, sales enablement |
| "X vs Y" | Comparison | 2,000-3,500 | Decision-stage readers |
| "Complete guide to X" | Pillar page | 3,000-5,000 | Hub for a topic cluster |
| "Is X worth it?" | Review | 1,500-2,500 | Purchase intent |
| "The future of X" | Thought leadership | 1,200-2,000 | Authority |
| "Experts on X" | Roundup | 2,000-3,500 | Authority, links |
| "Build X step by step" | Tutorial | 2,000-4,000 | Technical readers |
| Recent event | News analysis | 800-1,500 | Timeliness |
| Original data | Data research | 1,500-3,000 | Original findings, links |
| "What is X?" | FAQ or explainer | 1,000-2,000 | Definitions, snippets |

If no signal fits, ask the user and suggest two or three types.

## Structures

**How-to:** H1 "How to [action] [object]"; what you need; one H2 per step; common mistakes; FAQ. Full template: `templates/how-to.md`.

**Listicle:** H1 "[N] best [category] for [audience]"; quick comparison table; one H2 per item ("best for [use case]") with features, pricing, who it is for; how items were evaluated (criteria and method); FAQ.

**Comparison:** H1 "[X] vs [Y]: which is better for [use case]?"; quick verdict first; comparison table; strengths and weaknesses of each; when to choose X; when to choose Y; FAQ. Be fair; state the evaluation date.

**Pillar page:** H1 "The guide to [topic]"; what it is; why it matters; one H2 per subtopic linking to the detailed article; getting started; FAQ; further reading.

**Case study:** see `templates/case-study.md`.

**Thought leadership and essays:** open with tension, a contradiction or a specific observation; one argument thread per section; every opinion answers to evidence.

## Rules for all types

- Answer first at every H2: the opening sentence states the section's point.
- Statistics sourced; images with alt text; no heading skips.
- At least 3 internal and 2 external links to authoritative sources on web pieces.
- A CTA where the goal needs one, and at most one self-promotional mention.
