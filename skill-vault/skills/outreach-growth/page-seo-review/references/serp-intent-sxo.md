# SERP-first intent and page-type match (SXO)

A page can be technically perfect and still not rank because it is the wrong kind of page for the query. If the results show product pages and comparison pages, a blog post will not break through however well it is optimized. Decide this from the live results before scoring anything else.

## Procedure

1. Get the target query: given, or the overlap of title and H1. Stop and ask if it is empty.
2. Search it. Take the top 10 organic results and for each record: URL, domain tier (brand, niche authority, unknown), page type (taxonomy below), format (long form, list, how-to, comparison, tool, video), rough depth from the actual page when you can open it, schema or rich result hints, media signals.
3. Record SERP features: featured snippet type (paragraph, list, table, video), related questions (copy every visible one), ads (count and recurring themes), related searches, knowledge panel, local pack, shopping, AI answer and its source types.
4. Consensus: dominant page type share over 60 percent is strong, 40 to 60 mixed, under 40 fragmented (fragmented means room to differentiate).
5. Compare the target's type to the consensus. Severity table below. A strong-consensus mismatch is the primary finding.

## Page-type taxonomy (classify each page into exactly one)

Priority when signals overlap: tool, local, comparison, product, landing, service, hybrid, then blog post as the default.

| Type | Primary signals | Required elements |
|---|---|---|
| Landing | Single value proposition hero, prominent action, minimal navigation, pricing link, testimonials | Action above the fold, trust evidence, a testimonial |
| Blog post | Byline, date, body over about 800 words, related posts | Article markup, author, published and modified dates, descriptive image alt |
| Product | Price, buy button, several product images, specs, reviews | Product markup with offer, clear price, purchase action |
| Hybrid (service plus content) | Educational sections alongside actions, common in software | Both educational and commercial actions, clear value statement |
| Service | Process or method, case studies, credentials, consultation form | Process description, a case study or testimonial, a contact path |
| Comparison | "vs" or "best X for Y", matrix, pros and cons, several options reviewed | Comparison table with criteria, a recommendation or best-for split |
| Local | Address, map, name-address-phone, service area, hours | Local business markup with the right subtype, full contact details |
| Tool | Input fields, calculator or generator, results area, little marketing copy | Working tool above the fold, no login for basic use |

## Mismatch severity

| Target is | Results expect | Severity | Direction |
|---|---|---|---|
| Blog post | Product pages | Critical | Create a real product page |
| Blog post | Landing pages for how-to or buy terms | Critical | Wrong format for the intent |
| Blog post | Comparison | High | Restructure as a comparison with a matrix |
| Product | Informational | High | Add an educational layer |
| Landing page | Tool or calculator | High | Build the interactive tool |
| Service page | Local results | Medium | Add location signals and local markup |
| Same type | Same type | Aligned | Work on depth and UX |

## User stories (optional, deep mode)

Derive 3 to 5 stories from observable signals only; each must cite its signal.

```
As a <persona from signal>, I want to <goal from the query intent>,
because <emotional driver from tone of related questions or ads>,
but I am blocked by <barrier from related questions or related searches>.
```

Signal sources: related questions reveal knowledge gaps (definitional, procedural, evaluative, comparative, risk); ad copy reveals commercial triggers and objections (free trial, trust, price, speed); related searches reveal journey stage ("alternatives" is dissatisfaction, "vs" is active comparison, "reviews" is trust seeking); snippet format reveals the expected answer shape; the AI answer reveals what is treated as the definitive synthesis and which sources it trusts.

Barrier to page fix: information gap needs a complete answer in the first screen; trust gap needs proof and credentials; comparison fatigue needs a clear recommendation; price sensitivity needs transparent pricing; technical confusion needs steps or a demo; time pressure needs a quick win.

## Persona scoring (optional)

Use 4 to 7 personas, each traceable to a signal cluster (no invented personas). Score the page per persona on four dimensions, 25 points each: relevance (does it address this need), clarity (can they find the answer in about 10 seconds), trust (evidence matched to their concerns), action (a next step suited to their stage). Ratings: 80 to 100 serves well, 60 to 79 gaps, 40 to 59 needs work, under 40 critical mismatch. Weight personas by the share of intent in the results (mostly informational results weight informational personas). Fix the weakest heavily weighted persona first, then the lowest dimension across all personas.

## Wireframe (optional, only on request)

Produce the current state (what the page has above the fold, main sections, what is missing against the results) and a target state outline for the consensus page type, in semantic section form, mobile first (about 375 px, first screen about 600 px). Placeholders must be concrete: "pricing action with the annual saving badge under the hero, linking to the enterprise plan section", not "add a button".

## Post-click checks

- First screen confirms in a glance that the visitor is in the right place; a mismatch is an instant back-button.
- Answer near the top, not under 800 words of preamble.
- Speed and layout stability as experience (largest content element, interaction delay, layout shift).
- Mobile: tap targets, font size, no intrusive interstitials.
- One clear primary action, visible without hunting; friction and trust evidence near the decision point.

Report each fix with the signal it moves: click-through, dwell, or conversion.

## Limits

Name what could not be assessed: a results page with fewer than 5 organic results, a client-rendered target, ads-only results, personalization and location effects. Keep the SXO view separate from technical SEO health: a page can be technically perfect and strategically misaligned.
