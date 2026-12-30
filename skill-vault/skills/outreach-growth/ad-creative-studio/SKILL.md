---
name: ad-creative-studio
description: "Evidence-grounded ad creative: ad copy, RSA headlines, social ad text, creative briefs, concept slates, fatigue, competitor ad library notes. Türkçe: reklam metni, kreatif brif, reklam başlığı. Page copy: conversion-copywriting."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Ad Creative Studio

Produce and audit ad creative that traces to evidence: a concept slate built from winning ads, customer language and ad comments, every claim logged in a claim ledger, copy checked against platform limits, and every iteration tied to one test variable.

Brief, copy and assets are never "published" by this method. Their status stops at `ready_for_review` until a human approves and a platform write is done through the account-write process (see `paid-media-ops`, and the `ad-mutation-guard` hook where installed).

## When to use
- Write ad copy, RSA headlines and descriptions, social primary text, headlines for display, video hooks, static ad concepts.
- Build a creative brief or a concept slate (several concepts to test), or a roadmap and monthly creative retro.
- Iterate ads from performance data (what won, what to retire, what to test next).
- Audit a creative inventory: concept diversity, fatigue, format fit, message match.
- Record competitor ads observed in public ad libraries and cluster their themes.
- Package concepts for stakeholder approval as one HTML review page.

## When not to use
- Landing, pricing or home page copy: use `conversion-copywriting`. Page tests: `conversion-optimization`.
- Test design, sample size, readout: `experiment-program`.
- Account structure, bids, budgets, keywords, negatives, any platform write: `paid-media-ops` (plan) and the account-write gate.
- Image or video production itself: the image/video generation methods; this method writes the brief for them.
- Organic social posts and email: their own methods.

## Requirements
None required. Optional: read access or an export from the ad platform (for iteration and fatigue work), a folder of customer reviews, winning ad screenshots and ad comments (the evidence corpus), a brand voice note. No paid service is needed; image or video tools named in a brief are the user's choice. Python is not needed except for the optional panel scoring in [references/panel-scoring.md](references/panel-scoring.md), which uses subagents, not an external API.

## Evidence corpus (the stop rule)

```
inputs/
  winning-ads/   10-20 top ads of the last 90 days (screenshots or exported rows with metrics)
  reviews/       50-100 customer reviews or support/sales-call quotes, as text
  comments/      comments under the brand's own ads: objections, unprompted praise, customer-raised angles
brand/           voice note, colors, logo, product assets
outputs/         dated batch folders
```

- Customer language beats marketing language: lift phrases verbatim, cite which source.
- Ad comments are the most skipped and most useful input: objections become FAQ concepts, unprompted praise exposes angles nobody wrote.
- If the corpus is empty for scaled or slate work, stop and ask for it. Do not generate ungrounded concepts as a fallback. For a single quick headline set, state the thin evidence and mark it a hypothesis.
- Refresh winning ads as new ads scale; refresh reviews and comments monthly.

## Choose a mode

| Request | Mode | Starting point |
|---|---|---|
| New ads, little data | 1 Slate from scratch | Concept cards, then copy |
| Performance data given | 2 Iterate from performance | Winners and losers analysis |
| 20+ static concepts | 3 Scaled static batch | [references/static-ad-templates.md](references/static-ad-templates.md) |
| "What should we make next" | 4 Strategy loop | [references/creative-roadmap.md](references/creative-roadmap.md) |
| "Review our ads", fatigue | 5 Audit | Inventory below |
| Competitor ads | 6 Observation log | [references/competitor-ad-observation.md](references/competitor-ad-observation.md) |
| Client or stakeholder must pick | Review page | [references/creative-review-page.md](references/creative-review-page.md) |

## Steps

1. **Intake.** Platform and placement, objective, offer, audience and awareness stage, existing ads and metrics (with window and attribution basis), brand voice and forbidden words, regulated category or policy limits, mandatory elements (disclaimers, trademark). Read an existing marketing context file first and ask only for what is missing. For a cold or new account, say so in the brief and do not use mature-account benchmarks or call existing creative bad because the account is new.
2. **Load the corpus** (above). Extract motivations in the customers' own words, objections, proven hooks and structures.
3. **Separate claim types.** Every statement in a concept is one of: `fact` (source named), `operator_approved` (the account owner approved it, name and date), `hypothesis` (creative idea, not a statement of fact). Start the claim ledger (next section).
4. **Write the concept slate.** At least three concepts that are really different, not cosmetic rewrites. Each concept is one hypothesis: `persona x motivation x angle x format x one variable to test`. Use [references/hook-system.md](references/hook-system.md) for hooks and the angle table below.
5. **Write copy for each concept.** Platform limits from [references/platform-limits.md](references/platform-limits.md); count every asset and flag overruns with a trimmed alternative. For RSAs, each headline must stand alone and combine in any order.
6. **Check claims and policy.** Every claim ledger row resolved or rewritten claim-free. Regulated claims, before/after, comparative claims, rights and releases per [references/claims-and-policy.md](references/claims-and-policy.md).
7. **Deliver** in the output formats below, with status `ready_for_review`, a read plan per concept, and the list of missing inputs.
8. **Iterate** with the log below once data exists.

## Angles

| Category | Shape |
|---|---|
| Pain | "Stop losing hours to X" |
| Outcome | "Get Y without Z" |
| Proof | A real number, review or result with its source |
| Curiosity | Withhold the noun, pay it off in the ad |
| Comparison | "Unlike the usual way, we do Y" (no competitor named, see policy) |
| Urgency | Only when the deadline is real |
| Identity | "Built for [specific role]" |
| Contrarian | "Why [common practice] fails" with an earned reframe |
| Objection | The customer's own objection as the hook |

Vary angle, segment and format across the slate. Ten rewordings of one angle teach nothing new.

## Concept card (required fields)

| Field | Content |
|---|---|
| Concept ID and hypothesis | Persona x motivation x angle x format; the one variable under test |
| Evidence | Named source: which review, ad (with metric and window), comment, or approved context field |
| Hook and copy | First line or first frame; platform-adapted text with character counts |
| Visual brief | Subject, setting, action, proof shown on screen, safe-crop notes |
| CTA and destination | CTA, final URL, message-match note (the page must continue the ad's promise) |
| Claim ledger | One row per proof, offer, price, rating, guarantee, quote or superlative |
| Read plan | Primary metric, guardrail metric, minimum exposure, what would falsify it |

### Claim ledger

| Claim | Type | Source | Approval | Status |
|---|---|---|---|---|
| "4.8 average rating" | fact | review export, named date | owner | approved |
| "Cuts reporting time by 75%" | fact | none given | none | needs_substantiation |

Rules:
- A claim without a source is `needs_substantiation`; write a claim-free alternative next to it.
- A competitor citation, an unverified review site or general industry knowledge is not approval.
- Never fabricate testimonials, review counts, certifications, scarcity, prices, outcomes, user comments or visual proof.
- Comparative ranking words ("best", "number one") need verifiable substantiation, else drop them.
- Do not name a competitor in ad copy.

## Asset manifest

For a batch that will be loaded into a platform:

| Field | Content |
|---|---|
| Asset family | Headline, description, primary text, sitelink, callout, snippet, image, video brief, PMax asset group |
| Scope | Account, campaign, ad group or asset group |
| Concept ID | From the slate |
| Exact text or production brief | With counts |
| Claim status | From the ledger |
| Destination | Final URL and match note |
| Status | `ready_for_review`, `blocked` (name the missing input), `approved_to_publish` (a human said so, name and date) |

Never call a brief an uploaded asset. Separate `ready_for_review` from `published`. A generated image is a production input, not proof that the claim in it is allowed; verify ownership and rights before upload. For a Performance Max brief give three to five concept cards with visual hook, on-screen message, proof source, CTA and placement-safe crop notes, and list missing inputs (logo, source files, feed readiness, rights).

## Iterate from performance data (Mode 2)

```
Pull data -> winners -> losers -> new variations -> validate limits -> deliver -> log
```

1. Ask which metric decides (conversion rate, CTR, CPA, value per impression). Hierarchy for search copy: conversion rate over CTR over CPA over platform "ad strength".
2. Winners: themes, structures (question, statement, command, number), recurring words, length use. Losers: angles that fall flat, patterns.
3. New creative: double down on winning themes with fresh wording, extend winning angles, test one or two unexplored angles, avoid loser patterns.
4. Log:

```
Iteration log: round, date, top performers (metric, window), winning patterns,
new variations (counts), angles tested, angles retired, next challenger
```

Do not retire creative before it had enough exposure (1,000+ impressions as a floor for judging an asset, far more clicks for a verdict on conversions). Early gaps are leads, not winners.

## Fatigue and creative audit (Mode 5)

1. Inventory by concept, hook, offer, format, placement, audience, launch date and performance window. A resized copy is not a separate concept.
2. Evaluate separately: creative quality (attention, clarity, evidence), format compliance (limits, safe zones, disclosure), measured performance. Do not blend them into one score.
3. **Fatigue needs time-series evidence.** Compare delivery and response week over week (frequency, link CTR, CPM, conversion rate) with the same attribution window. Rising frequency with a material fall in link CTR is a refresh hypothesis, not a universal rule. Age alone is not fatigue. There is no universal refresh cadence or creative count.
4. Return prioritized refresh or experiment briefs: hypothesis, audience, format, owner, success measure, evidence.

Preserve human review for emotional and cultural judgment.

## No AI tells
Copy that reads as generated looks like every other ad in the feed, and bulk generation multiplies whatever tic the first draft has. Check the whole batch before delivery.
- Contrast reveals ("It's not X, it's Y", "Not because X. Because Y."): state Y directly with its reason.
- Negation lists ("No X, no Y, no Z"): say what does happen. One plain absence ("No card required") is fine. Do not stack negations only to fill a character limit; keep the one that matters and use the space for a fact.
- Trailing pile-ons: a full claim followed by restating clauses. End the sentence at the claim.
- Self-answered questions and colon reveals ("The result? 3x faster." "The best part: it learns."). FAQ questions and a question in the reader's own voice are fine.
- Stock phrases ("Say goodbye to", "X, reimagined", "Unlock the power of", "Here's the thing") and em dashes in headlines, descriptions and primary text.
- Hook filler: a generic "POV:", "Stop scrolling", "Here's what nobody tells you". Earn the next second with something specific to the viewer; a POV hook is fine when the situation is hyper-specific.
- CTA filler ("Get started today", "Join thousands of happy customers"): name the action and what the person gets.
- Across a batch vary sentence shapes; ten variations that open the same way read as generated even when each is fine alone.

## Testing rules

- One strategic variable per test: angle, hook, proof, format, audience or destination.
- Set metric, guardrail, minimum exposure and decision rule before launch. Under about 100 clicks per variant is usually too early; a large gap on few conversions is still noise.
- Two ads running side by side without a controlled split is observational evidence, not a randomized experiment. Say so; use the platform's experiment feature where available (`experiment-program`).
- Real angles, not word swaps: "trust and expertise" vs "speed and convenience" is a test; "Call today" vs "Call now" is noise.
- After a winner, iterate against it and keep a small exploration share alive.
- Optional pre-screen: [references/panel-scoring.md](references/panel-scoring.md). A panel score is only a filter before launch, never performance evidence.

## Output formats

Standard, by angle, with counts:

```
## Angle: Pain, manual reporting
### Headlines (30 max)
1. "Stop Building Reports by Hand" (29)
2. "Reports in 5 Min, Not 5 Hrs" (27)
### Descriptions (90 max)
1. "Connect your data once. Reports send themselves. Start free." (60)
```

Bulk CSV for 10 or more variations, one row per ad: `concept_id,platform,headline_1..n,description_1..n,final_url,claim_status`. Static batch: `outputs/<date>/INDEX.md` (every concept with template, tier, grounding), `concepts/<id>.md`, `images/`. Iteration report: performance summary, new creative, what to pause, scale and test next.

## Verification
- Every asset count is within the platform limit (re-count programmatically for long lists).
- Every concept cites a named source; no concept without evidence.
- Every ledger row is `approved` or has a claim-free alternative; none is left silently unresolved.
- At least three distinct concepts per slate; each has one test variable and a read plan.
- Destination matches the ad's promise; competitor names absent; no invented proof.
- Status is `ready_for_review` or `blocked`, never `published`.

## Pitfalls
- RSA headlines that only work together; ignoring limits (platforms truncate or reject silently).
- All variations sound alike; no CTA headline in an RSA.
- Generating without the corpus; skipping the comments input.
- Judging a hook by thumbstop alone: read the whole funnel ([references/hook-system.md](references/hook-system.md)).
- Chasing platform ad strength over business outcomes.
- Cloning protected competitor creative; presenting estimated competitor spend as fact.
- Evolutionary or panel scoring treated as proof.
- Shipping a batch where every variation shares one sentence shape or a stock reveal (see No AI tells).

## References
- [references/hook-system.md](references/hook-system.md): hook components, generation pipeline, diagnostic funnel, on-ramp rule.
- [references/spoken-ad-scripts.md](references/spoken-ad-scripts.md): copy by audience temperature, angle matrix, pre-roll, founder and customer scripts, objection, comparison and testimonial ads, chain audit.
- [references/creative-roadmap.md](references/creative-roadmap.md): signals, evidence ranking, exploration vs scaling, roadmap, monthly retro.
- [references/static-ad-templates.md](references/static-ad-templates.md): 22 static layouts with slots and compliance notes.
- [references/platform-limits.md](references/platform-limits.md): dated limits table (verify before upload).
- [references/claims-and-policy.md](references/claims-and-policy.md): claim types, restricted claims, cold start.
- [references/competitor-ad-observation.md](references/competitor-ad-observation.md): observation record and theme report.
- [references/creative-review-page.md](references/creative-review-page.md) and [assets/creative-review-template.html](assets/creative-review-template.html): single-file approval page.
- [references/panel-scoring.md](references/panel-scoring.md): optional subagent panel pre-screen.
