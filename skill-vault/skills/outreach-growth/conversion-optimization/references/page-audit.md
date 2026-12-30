# Marketing page audit (homepage, landing, pricing, feature, blog)

First identify: page type, primary conversion goal (sign up, demo, purchase, subscribe, download, contact), traffic context (organic, paid, email, social). Run `scripts/page_audit.py` for the mechanical signals, then judge the seven dimensions in order of impact.

| # | Dimension | Check | Common faults |
|---|---|---|---|
| 1 | Value proposition (highest impact) | Can a visitor say what this is and why it matters within 5 seconds? Primary benefit specific, differentiated, in the customer's words | Feature-led, vague or clever at the cost of clarity, tries to say everything |
| 2 | Headline | Carries the core value; specific (numbers, timeframe); matches the traffic source's promise | Generic, no outcome, ignores the ad or link that brought the visitor |
| 3 | CTA | One clear primary action, visible without scrolling, value-wording ("Get my report", "See pricing"); logical primary and secondary hierarchy; repeated at decision points | "Submit", "Learn more", several competing actions |
| 4 | Visual hierarchy | Scannable main message, important elements prominent, whitespace, images support the message | Decorative imagery, wall of text |
| 5 | Trust and proof | Logos, attributed testimonials with specifics, case-study numbers, review score and count, security or compliance marks; placed near CTAs and after claims | Anonymous quotes, stock photos, stale copyright |
| 6 | Objection handling | Price/value, "will it work for me", effort to implement, "what if it fails"; FAQ, guarantee, comparison, process transparency | Objections ignored until checkout |
| 7 | Friction | Field count, unclear next step, confusing navigation, forced registration, mobile issues, slow load | See forms-and-signup.md |

## Element checks (use inside the dimensions above)

**H1 clarity rubric.** Score 0-2 on each: says what it is; says who it is for; says why it matters; plain words, no jargon; short enough to read in one glance (about 10 words). 8-10 keep, 5-7 refine, 0-4 rewrite. The rubric is a reading aid for the reviewer, not a predictor of conversion.

**H1 faults to flag.** Jargon stack ("AI-powered synergy platform"), wordplay that costs clarity, several ideas in one line ("track, analyze, optimize and grow"), vague benefit ("work smarter"), feature or category instead of outcome.

**CTA commitment matches traffic temperature.**

| Visitor | CTA commitment | Wording shape |
|---|---|---|
| Cold, does not yet see the problem | Low | See how it works, watch the demo |
| Problem-aware | Medium | Get the guide, see pricing |
| Comparing solutions | Higher | Start the trial, book a demo |
| Knows the product | Purchase | Buy, get started for {price} |

A purchase CTA in front of cold traffic and a "learn more" in front of ready buyers are both mismatches. Check also: CTA appears after a trust signal, repeats after each new piece of value, has enough contrast and space around it.

**Eye-flow test.** Note where the eye lands first, second and third above the fold. Target order: headline, value proposition, CTA. Flag several elements with equal visual weight, a CTA weaker than decoration, key information in low contrast, no focal point, text over a busy background.

**Proof quality and placement.**
- A testimonial counts when it has a real name, role or company, a real photo (or none, never stock), a specific outcome, and answers a likely objection; 2-4 sentences, published with permission.
- Strength order: attributed testimonial with a result and case study with numbers, then third-party ratings, then logos, user counts and press mentions.
- Placement: logo bar right after the hero; testimonials beside the feature they back; numbers and guarantees next to the CTA (risk reversal); security marks next to forms and payment; compliance in an enterprise or footer block.

**Above the fold.** Must have: a headline that says what this is, a benefit subheadline, the primary CTA, one trust signal or friction reducer near it (for example "no card required", only if true). Avoid: insider language, competing headlines, long forms, stock photography, autoplay video with sound.

**Speed.** Report only measured values against the published Core Web Vitals thresholds (LCP 2.5 s or less, INP 200 ms or less, CLS 0.1 or less at the 75th percentile); see landing-ad-traffic.md for measurement. Common causes to name: uncompressed images, no lazy loading, render-blocking scripts, many font files, large script bundles.

## Pattern by situation

| Situation | Emphasis |
|---|---|
| Unknown brand | Proof early and dense: logos, attributed results, ratings near the first CTA |
| Well-known brand | Product first, little argument, minimal copy |
| Complex product | Progressive disclosure: short promise, expandable detail, calculator or tour for "is it worth switching" |
| Simple product | Straight to the action, short page |
| High-ticket B2B | Two CTA paths (self-serve and talk to sales), case studies, security and compliance block |
| Low-ticket or self-serve | Free entry, friction reducers next to the CTA |
| Developer audience | Real product screenshots, integrations, docs and API links |
| Several personas | Persona selector or separate pages instead of one averaged message |

Default section order for a long landing page: hero (outcome headline, who it is for, CTA, product visual), proof bar, problem and solution, 3-4 benefits tied to outcomes, proof section, objection handling (FAQ, guarantee, security), final CTA that restates the benefit. Copy for these sections: the conversion-copywriting skill.

## Page-type emphasis
- Homepage: positioning for cold visitors; fast path to the most common conversion; serve both "ready to buy" and "still researching".
- Landing page: message match with the source; one CTA; navigation removed if possible; complete argument on one page.
- Pricing page: clear plan comparison, recommended plan marked, answer "which plan is right for me?"; see the pricing-and-offers skill for structure.
- Feature page: feature tied to benefit, use cases, clear path to try or buy.
- Blog post: contextual CTA matched to the topic; inline CTA at natural stopping points.

## Output format
Quick wins (implement now) / High-impact changes (prioritize) / Test ideas (hypotheses, hand to the experiment-program skill) / Copy alternatives (2-3 for key headline and CTA elements, with rationale). Mark every item "fix" (clearly broken, bug, policy, accessibility) or "test" (a hypothesis whose direction you cannot know).

## Quantifying impact
Use the funnel numbers, not adjectives: lost units at the step the finding touches (`scripts/funnel_analyzer.py`). Gain estimates are capped and labelled scenarios.

## Questions to ask only if unanswered
Current conversion rate and goal; traffic sources; what follows this page; research available (heatmaps, recordings, support tickets); what has been tried.

## Experiment ideas by page type
- Hero: headline specific vs abstract, subheadline, CTA above the fold or not, visual format (screenshot, animation, illustration, video), CTA wording, interactive demo.
- Proof: logo placement, case study in the hero, badges, social proof in the headline, testimonial placement, video testimonials.
- Content: feature presentation, section order, secondary CTAs, benefit vs feature lead, comparison section.
- Navigation: sticky nav with CTA, nav order, support widget type, exit offer.
- Pricing: annual vs monthly display, number of tiers (3 vs 4 vs 2), "most popular" badge, anchoring order, enterprise tier shown vs "contact sales", calculator, comparison table vs expandable, guarantee placement, per-seat breakdown, recommendation quiz.
- Demo request: field count, multi-step vs single, phone field, enrichment of hidden fields, calendar embed vs form, routing question.
- Resource and blog: inline CTA type, end-of-post CTA, related-resource blocks.
- Landing: message-match variants, navigation removal, page length (short vs long), form placement.
- Cross-page: site-wide announcement, navigation CTA, footer conversions.
