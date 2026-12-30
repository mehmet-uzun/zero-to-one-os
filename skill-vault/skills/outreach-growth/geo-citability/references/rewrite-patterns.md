# Rewrite patterns and the Evidence Hunt

Rewrite only after the Evidence Hunt. The order below is by expected value; stop when the page meets the bar, not every page needs every pattern.

## What the research says (and how far to trust it)

The original generative-engine optimization study (2023 to 2024, controlled setup on earlier engines) ranked methods roughly: adding quotations, adding statistics and citing sources at the top, fluency and readability next, authoritative tone and technical terms lower, keyword stuffing negative. A later automated-rewriting line of work points the same way: substantiate claims with concrete detail. Reported percentage lifts differ between summaries and between engines, and a competitive benchmark found gains shrink when everyone applies the same tactics. Use the ranking as a prior, never quote a percentage as a promise.

## Evidence Hunt (mandatory before any rewrite)

Build a source list in this order:

1. Web search for named studies and recent figures.
2. Open the primary page and verify the figure is really there (no relying on a snippet).
3. Government and statistics portals, standards bodies, regulators.
4. Academic indexes for peer-reviewed work.
5. Named research publications and trade press relevant to the topic (report name, publisher, date).
6. First-party data from the user: ask "which internal numbers support this claim?" Original data is the strongest signal because nobody else can be cited for it.

Rules:

- Every statistic traces to a page you opened. Every quote comes from a publication you can name. Every expert is a real person at a real organization.
- If you cannot verify, reframe or remove the claim.
- No web access: ask the user for sources or internal data, or pause. Do not fill gaps from memory.

If a stat does not exist, in order of preference:

1. Anchor to a related verifiable figure and state the relationship honestly ("the broader category grew X percent in YEAR, SOURCE").
2. Run an analysis on the user's own data.
3. Drop the claim.

Never keep it as a vague directional statement.

## Patterns (priority order)

### 1. Front-load the answer

Move the direct answer into the first sentence under the H1; the first 150 words must work alone.

Before: "In today's fast-moving landscape, businesses seek ways to improve onboarding."
After (template, every bracket must be replaced with a verified value before publishing): "[Topic] [verified number with unit] ([source], [year]) when [specific condition]. Three steps drive it: [step 1], [step 2], [step 3]. The sections below show each."

### 2. Real evidence at density

Targets: 5 or more dated figures with units, 1 external citation per 500 words from 3 or more source types, 2 verbatim expert quotes, 3 named entities. Add method and sample size when you cite surveys.

### 3. Structure for extraction

- Key-takeaways or summary block near the top.
- Comparison data in tables, steps in numbered lists, definitions stated on first use ("X is ...").
- Question-shaped H2 and H3 only where the question is real.
- One idea per paragraph; short, specific sentences.

### 4. Authorship and dates

Byline with a real bio, true updated date, methodology note, limitations. Entity links only to profiles that exist. Route markup to `schema-markup`.

### 5. Fluency pass last

Active voice, sentence variety, cut every word that does not earn its place. No new facts in this pass.

### 6. Strip anti-patterns

Remove keyword stuffing, filler intros, unsupported superlatives ("the best", "leading"), vague entities ("a company", "experts say"), redundant H2s that cover the same subtopic.

## Query fan-out coverage

AI features issue several related sub-queries behind one question. Before writing, list 5 to 10 related sub-questions a system would likely ask and check the page or the site answers them. Gaps go to `keyword-content-plan` as briefs.

## Change budgets

| Mode | Touch | Use when |
|---|---|---|
| Conservative | under 10 percent of words | Page ranks well, YMYL, or a strong brand voice must survive |
| Balanced | under 30 percent | Default |
| Aggressive | rewrite | Content is thin and not YMYL, or below the YMYL threshold is not an issue |

## Do not do

- Write separate AI-only versions of a page.
- Split text into artificial chunks to look extractable.
- Mass-produce thin pages around variants of the same question.
- Add credentials, reviews, mentions or schema signals that are not real.
- Use `llms.txt` as a citation lever (Google says it neither helps nor hurts; other systems are unconfirmed).

## Output metadata to suggest

Title under about 60 characters, meta description 120 to 160 characters, slug, target question, target engines. Final polish of title and description is the `page-seo-review` job.
