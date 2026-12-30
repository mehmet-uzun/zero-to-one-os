# Deck rubric: 35 criteria in 7 categories

Each criterion gets one status: `pass`, `warn`, `fail` or `not_applicable`, plus evidence that cites a slide number (or says that no slide covers it). Search the whole deck before failing an item: a point made late or in an odd place is a `warn`, not a `fail`. The score formula and the gates that force `not_applicable` are in [stages-and-scoring.md](stages-and-scoring.md).

Dated figures in the "basis" notes carry a tag `[as of YYYY]`. Treat them as context for the founder, not as hard thresholds, and refresh them yearly.

## 1. Narrative (5)

| id | Pass | Warn | Fail |
|---|---|---|---|
| `purpose_clear` | One early sentence says what the company is, for whom, and the measurable result ("category for buyer that delivers outcome") | The purpose exists but arrives late, is split across slides, lacks the outcome, or is only a category label | No slide says what the company does or for whom, or two slides contradict each other |
| `headlines_carry_story` | Slide titles state conclusions ("6-month retention is 92%") | Some titles are conclusions, some are topic labels | Most titles are one-word topics ("Market", "Team") |
| `narrative_arc_present` | Problem, solution, why now, proof, ask follow in an order that feels inevitable | The arc is there with gaps or awkward jumps | No arc; the deck reads as a data dump |
| `strongest_proof_early` | The best proof point is on slide 4 or earlier | Some proof early, the strongest in the middle | The strongest proof sits after slide 6 |
| `story_stands_alone` | A reader with no presenter understands every slide | One or two slides need narration | Many slides are cryptic without the founder talking |

Basis: readers skim titles first and drop off fast; share decks must work without a voice. `[as of 2024]` share-deck reading time averaged about two and a half minutes, most readers who reached slide 4 finished the deck.

## 2. Slide content (8)

| id | Pass | Warn | Fail |
|---|---|---|---|
| `problem_quantified` | Names the buyer, the moment of pain, and a number (hours, money, risk, lost revenue), ideally with a customer quote | Specific buyer and pain, weak or no number | Abstract, industry-level pain with no buyer |
| `solution_shows_workflow` | Shows before and after of the buyer's workflow, screenshot or three-step flow | Some workflow, leaning toward features | Feature list or architecture diagram only |
| `why_now_has_catalyst` | Names an external change (regulation, new platform, cost drop, behavior shift) that explains why this was not built earlier | A why-now argument without an outside catalyst, or a weak one | No why-now, or only "AI is hot" |
| `market_bottom_up` | Size built from buyer count x price x adoption, expansion as a second layer | Top-down figure with some bottom-up pieces | No sizing, or one inflated top-down number |
| `competition_honest` | Direct rivals, incumbents, in-house build and doing nothing, with 2 or 3 concrete differentiators | Competition shown but differentiators generic, or an unexplained 2x2 | "No competition" or no competition slide |
| `business_model_clear` | Pricing unit (seat, usage, outcome, take rate), payer vs user, gross margin structure | Pricing named, margin or payer vs user missing | No model, or just "SaaS" |
| `gtm_has_proof` | Target buyer, channel, sales cycle and deal size, early channel proof (pipeline, conversion, CAC, payback) | Buyer and channel named, no conversion data | No go-to-market, or "we will do marketing" |
| `team_has_depth` | Bios with founder-market fit and complementary skills; advisors only if they add credibility | Bios present, founder-market fit not argued | Names and titles only |

## 3. Stage fit (5)

| id | Pass | Warn | Fail |
|---|---|---|---|
| `stage_appropriate_structure` | Slide order follows the outline for the confirmed stage | One or two slides out of the expected order | Built for a different stage |
| `stage_appropriate_traction` | Metrics match the stage (pre-seed: LOIs, waitlist, pilots; seed: revenue, growth, retention; Series A: cohorts, NRR, unit economics, burn multiple) | Some right metrics, key ones missing | Wrong metrics or no traction evidence |
| `stage_appropriate_financials` | Depth matches the stage (pre-seed: 12-18 month budget, burn, runway, hiring; seed: operating model, margin, runway; Series A: multi-year plan by segment, headcount, path to profit) | Present but missing stage items | None, or wildly off for the stage |
| `ask_ties_to_milestones` | One explicit amount, use of funds tied to milestones, readiness for the next round or a default-alive path, and a plan if the next round is late | Milestones not tied to money or to the next round; or several raise scenarios without one explicit ask | No ask, or "money to grow" |
| `round_size_realistic` | Amount inside the dated band for the stage | At the edge of the band | Far outside the band |

Round-size bands, outlines and their dates live in [stages-and-scoring.md](stages-and-scoring.md).

## 4. Design and readability (5)

`one_idea_per_slide`, `minimal_text`, `consistent_design` and `mobile_readable` are the four visual criteria: they carry `verified_by` and are gated to `not_applicable` when nobody saw rendered slides. `slide_count_appropriate` is counting, so it is scored in every format.

| id | Pass | Warn | Fail |
|---|---|---|---|
| `one_idea_per_slide` | Every slide carries one idea | One or two overloaded slides | Many slides cover two or three ideas |
| `minimal_text` | Large type, charts instead of paragraphs | Some slides too wordy | Dense paragraphs throughout |
| `slide_count_appropriate` | 10 to 12 core slides (appendix not counted) | 7-9 or 13-18 core slides | 6 or fewer, or 19 or more |
| `consistent_design` | Two or three colors, one or two fonts, generous white space | A few slides break the pattern | Mixed fonts, colors and spacing |
| `mobile_readable` | Text and charts readable on a phone without zoom | Some small elements | Needs zoom to read |

Basis `[as of 2026]`: roughly a third of decks are first opened on a phone; completion is highest near 10 slides and drops after about 18.

## 5. Common mistakes (5)

| id | Pass | Warn | Fail |
|---|---|---|---|
| `no_vague_purpose` | Purpose is specific and measurable | Concrete but full of buzzwords | Only buzzwords, no category or customer |
| `no_nice_to_have_problem` | Urgency, a budget owner, cost of doing nothing | Some urgency, cost not quantified | A nice-to-have with no owner |
| `no_hype_without_proof` | Every claim has data, a quote or a checkable source | One or two claims need support | "X for Y" positioning, inflated market, unexplained hockey stick |
| `no_features_over_outcomes` | Talks in outcomes for the buyer | A mix of features and outcomes | A feature list or spec |
| `no_dodged_competition` | Same reading as `competition_honest` | | |

`no_dodged_competition` has zero weight: score it, but show and count only `competition_honest` so one weakness is not counted twice.

## 6. AI company (4)

All four are `not_applicable` when the company is not AI-first (AI is not the core of the product). A deck that claims AI without showing it counts as AI-first for this category.

| id | Pass | Warn | Fail |
|---|---|---|---|
| `ai_retention_rebased` | Retention also measured from month 3 to remove novelty users | Retention shown, not rebased | Only month-0 retention |
| `ai_cost_to_serve_shown` | Cost of goods split (inference, data, hosting, support), margin levers, path to 60%+ gross margin | Cost awareness, no margin path | Compute cost never mentioned |
| `ai_defensibility_beyond_model` | At least one of: own data or feedback loop, workflow embedding, regulatory moat, vertical specialization, step-change ROI | Defensibility claimed, thin support | "We use a foundation model" is the moat |
| `ai_responsible_controls` | Data handling, evaluation and monitoring, guardrails, compliance roadmap, on one slide | Brief mention, key parts missing | Nothing, for an enterprise-facing AI product |

## 7. Diligence readiness (3)

| id | Pass | Warn | Fail |
|---|---|---|---|
| `numbers_consistent` | Taken from the numeric ledger check, not from reading: `pass` when comparisons ran and none disagree | Unverified quotes or a second read that disagrees | A contradiction, a scale slip, or a mismatch with the reference numbers |
| `data_room_ready` | Cap table, historical P&L and burn referenced or offered | Implied, not explicit | The deck stands alone with no supporting material |
| `contact_info_present` | Contact on the cover or closing slide | Present but hard to find | Missing |

`numbers_consistent` is `not_applicable` when nothing could be compared. Its value comes from `scripts/reconcile_numbers.py` (field `numbers_consistent`); see [number-ledger.md](number-ledger.md).
