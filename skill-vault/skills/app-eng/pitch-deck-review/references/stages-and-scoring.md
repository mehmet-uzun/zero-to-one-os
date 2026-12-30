# Stage profile, benchmarks and score

## Stage profile

Write the profile before scoring; the stage decides what "good" means for the stage-fit criteria.

```json
{"detected_stage": "seed", "confidence": "high", "claimed_stage": "seed",
 "evidence": ["slide 2: $1.2M ARR", "slide 10: raising $3M"],
 "is_ai_company": false, "ai_evidence": [],
 "expected_framework": ["purpose_traction", "problem", "solution_product", "traction_kpis", "..."],
 "stage_benchmarks": {"round_size_range": "$2M-$6M", "expected_traction": "...", "runway": "18-24 months",
                      "as_of": "2025", "region": "US"}}
```

- `detected_stage`: one of `pre_seed`, `seed`, `series_a`, `series_b`, `growth`. Signals: pre-seed has no revenue, LOIs or a waitlist, a prototype, a small ask; seed has early revenue and paying customers; Series A has repeatable revenue, cohort data and a repeatable channel. `series_b` and `growth` are outside the calibrated scope: say so, keep the framework empty and score stage fit as `not_applicable`.
- `claimed_stage`: the stage the deck itself states, or `null`. Never invent a placeholder.
- `confidence`: `high` or `low`. Use `low` for partial decks (fewer than 5 slides or clearly a subset) and when the user is unsure.
- Confirm the stage with the user in one question before scoring. If the deck's claimed stage, the detected stage and the user's answer disagree, ask; do not pick silently.

### Rebuilding the profile

When the user corrects the stage, rebuild the profile from the stage table below; do not patch fields by hand.

1. Set `detected_stage` to the corrected stage and `confidence` to `high` (or keep the detected stage with `low` when the user is unsure).
2. Append to `evidence`: "User corrected stage from <old> to <new>" (or "User unsure; proceeding at low confidence").
3. Replace `expected_framework` and `stage_benchmarks` entirely with the table rows for the new stage.
4. Re-score every stage-fit criterion; the other criteria keep their evidence.

## Stage table

Bands are US venture data, dated. Refresh yearly; when a band is older than 18 months, say so in the report. The two published sources the original rubric drew on disagree at the edges (pre-seed low end, Series A band); this table keeps the wider, more recent reading.

| Stage | Expected outline (core) | Round size `[as of 2025, US]` | Expected traction | Runway after the round |
|---|---|---|---|---|
| `pre_seed` | purpose, problem (with evidence), solution or demo, why now, bottom-up wedge market, first-customers go-to-market, competition, business model hypothesis, traction proxies, team, plan with burn and runway, ask with milestones | $250K-$2.5M, median about $0.5M | Prototype, design partners, LOIs, waitlist conversion, discovery calls | 12-18 months |
| `seed` | purpose with traction hint, problem, solution and product, traction KPIs, market from wedge to expansion, competition, business model and pricing, go-to-market with early proof, unit economics if measurable, team, 18-24 month financials, ask with milestones | $2M-$6M, median about $3.8M | Revenue and growth with retention; B2B software heuristic of $300K-$500K ARR signals `[as of 2025]` | 18-24 months |
| `series_a` | purpose with headline metrics, product-market fit evidence (cohorts, NRR), buyer segmentation, go-to-market engine, sales capacity, unit economics and efficiency, roadmap tied to expansion, competition and moat at scale, team and hiring plan, multi-year model, ask with Series B milestones | $10M-$20M, median about $14M | Around $3M ARR or more with cohort retention `[as of Q2 2025]`; present readiness as growth plus retention plus repeatable channel plus efficiency, not one revenue line | 18-24 months |

Series A efficiency markers `[as of 2026]`, used only as context: burn multiple under 1.6x (above 3x is a red flag), NRR 110% or more, GRR 90% or more, LTV:CAC 3:1 or more, CAC payback under 18 months, gross margin 70%+ for software and 50%+ for commerce, growth plus margin of 40 or more.

### Turkey and other non-US decks

- There is no calibrated local band here. Show the US band labelled "US reference only" and ask the user for a local comparison if it matters; do not invent one.
- Amounts in TRY are compared with a USD band only through an exchange rate the user gives, with its date (`fx: {"USD_TRY": <rate>, "as_of": "YYYY-MM-DD"}`). Without one, mark `round_size_realistic` `not_applicable` and say why.
- Show money as `₺12.345,67` for TRY and `$12,345.67` for USD. When a deck price includes KDV or VAT, say so before comparing it with a net figure.

## Gates before scoring

- AI category: all four criteria `not_applicable` unless the company is AI-first or claims to be.
- Visual criteria (`one_idea_per_slide`, `minimal_text`, `consistent_design`, `mobile_readable`): `not_applicable` when the input is text only (a pasted outline, a deck that could not be rendered) or when any slide was never seen as an image. `slide_count_appropriate` is always scored.
- `verified_by` on the four visual criteria: `measured` (you looked at the rendered slide with a tool that shows it), `inferred` (reasoned from other evidence), `not_possible` (no way to observe). A `pass` or `fail` with `inferred` or `not_possible` is allowed but goes into the report as a caveat. Omitting the field means unstated, not measured.
- `numbers_consistent`: copy the verdict of the numeric ledger check.
- Zero weight: `no_dodged_competition` is scored but not counted.

## Score formula

```
scored      = 35 - 1                       # no_dodged_competition has zero weight
applicable  = scored - count(not_applicable among scored)
score_pct   = round((pass + 0.5 * warn) / applicable * 100, 1)    # 0 when applicable is 0
```

`warn` earns half credit. `not_applicable` leaves the denominator, so a non-AI text-only deck is scored out of 26.

| Band | Score |
|---|---|
| strong | 85 or more |
| solid | 70 to under 85 |
| needs_work | 50 to under 70 |
| major_revision | under 50 |

Two properties to keep when anyone proposes moving the bands:

- A deck with more than 10 fails cannot reach 70 (with 11 fails out of 34 applicable the best possible score is 23 / 34, about 67.6; fewer applicable items only lower it), so "solid" never sits next to a long fail list.
- Re-runs of an unchanged deck can move a few points because the judgement is a model's. Do not place a band edge inside that noise, and do not re-run until the band you want appears.

The grid step is 100 / (2 x applicable): 1.47 points at 34 applicable, so a score of exactly 85.0 may not be reachable; report the computed value.
