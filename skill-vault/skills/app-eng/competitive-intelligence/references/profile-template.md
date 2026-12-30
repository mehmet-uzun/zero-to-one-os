# Profile and summary templates

Every competitor uses the same template so profiles compare side by side. Consistency matters more than completeness of any single profile. Every row carries a source and a date; unknown stays `unknown`, estimated values carry `[E]`. Write each finding in three layers: Observed (source, date), Inferred (labeled, with confidence when it would change a decision), Implication (a question or option for us). A missing feature is written "not observed on <pages checked>, <date>", never "does not have"; state what changed, never the competitor's motive.

## Raw data layout (never overwrite a prior date)

```
competitor-profiles/
  raw/<competitor-slug>/<YYYY-MM-DD>/
    pages/     one markdown file per captured page (homepage.md, pricing.md, ...)
    seo/       one JSON file per data pull (optional)
    reviews/   one file per review source
  <competitor-slug>.md     synthesized profile
  _summary.md              cross-competitor summary
```

Create the date folder fresh on each run. The profile's last section lists the raw folder it was built from.

## Quick scan profile

```markdown
# <Competitor> - quick profile
URL: ...   Assessed: YYYY-MM-DD   Depth: quick

| Field | Value | Source / date | Evidence (TESTED/PARTIAL/INFERRED) |
|---|---|---|---|
| Tagline / headline | | | |
| Target audience (from copy) | | | |
| Pricing starts at | | | |
| Free tier or trial | | | |
| Scale signals (customers, traffic, team) | | | |

Positioning angle (1-2 sentences):
Key takeaway (2-3 sentences: notable, strong, weak):
```

## Full profile

```markdown
# <Competitor> - competitor profile
URL / Assessed / Depth / Tier (Direct | Adjacent | Aspirational | Future)

## At a glance
Tagline, founded, HQ, team size [E], funding (if public), scale signals.

## Positioning and messaging
Primary value proposition (headline + subheadline), target audience, positioning angle,
3 messaging themes each with the source page.

## Product and features
Core capabilities (their wording), emphasized differentiators, integrations (count, top ones),
product direction signals (changelog, releases), deployment model, API and extensibility.

## Pricing
| Tier | Price | Key inclusions | Limits |
Billing, trial, quirks (per seat, usage, overage). Prices inferred from partial data are tagged [E].

## Customers and social proof
Named customers (asserted vs proven), industries, case-study outcomes, review ratings with counts.

## Go-to-market
Sales motion (self-serve or sales-led), channels, partnerships, content strategy signals.

## Strengths and weaknesses
Each bullet: claim, evidence, source, claimed vs proven. Mark each strength as
durable moat (hard to copy) or surface advantage (matchable in under 2 years).

## Implications for us
Where they are stronger, where we are stronger (cite customer, win/loss or review evidence; without it label as hypothesis), opportunities, threats, recommended response.

## Information gaps
Metrics and facts that could not be verified (not public, unreachable, too few reviews), each with the next step that would fill it.

## Raw data sources
Pages captured (date), data pulls (date), review sources (date), folder path.

## Change log
Date, what changed since the previous profile.
```

## Cross-competitor summary (_summary.md)

1. Landscape overview, one paragraph.
2. Comparison table, same fields for every competitor, same period and metric definitions.
3. Positioning map (axes chosen from buyer decision criteria, validated, not invented).
4. 3-5 strategic takeaways.
5. Gaps and opportunities, each with evidence ("no gap" is a valid finding).
6. Information gaps across the set, with next steps.
7. Decision-forcing questions (see SKILL.md step 9).

## Battlecard (one page, for pre-call prep)

Competitor and tier; their pitch in one line; where we win (with proof); where we lose (honest); landmines to set; objection and response pairs; proof points; questions to ask the buyer; last updated date. Rebuild monthly for tier-1 competitors and after any triggering event.
