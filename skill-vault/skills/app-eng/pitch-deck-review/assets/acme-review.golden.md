# Deck review: Acme seed deck (fictional fixture)

Input: `acme-deck.md` (text only, 10 slides). Numbers check: `acme-reconcile.golden.json`. This file is the expected shape of a finished review; the figures come from the fixture, not from a real company.

## Summary

| | |
|---|---|
| Stage | seed (confidence high; deck claims seed, user confirmed) |
| Score | 65.4 / 100 (needs_work) |
| Counted | 26 of 34 scored criteria (4 AI criteria not applicable: not an AI company; 4 visual criteria not applicable: text-only input) |
| Result | pass 12, warn 10, fail 4 |
| Numbers | fail: ARR disagrees across slides 2, 7 and 9; burn disagrees with the financial model |

## Fix first

1. **Reconcile ARR.** Slide 2 says "ARR of $1.2M", slide 7 "ARR $1,238,400 at the end of September 2026", slide 9 "ARR of $1.5M today". Slides 2 and 7 agree within rounding; slide 9 is $261,600 above slide 7 (tolerance $50,000). Pick one dated figure and use it everywhere.
2. **Add a why-now slide.** No slide names the outside change that makes this possible now (fail on `why_now_has_catalyst`).
3. **Add go-to-market with proof.** No slide names the channel, sales cycle or conversion (fail on `gtm_has_proof`).

## Scores by category

| Category | Pass | Warn | Fail | N/A | Notes |
|---|---|---|---|---|---|
| Narrative | 4 | 1 | 0 | 0 | Titles are mostly topics ("Financials", "Team") |
| Slide content | 2 | 4 | 2 | 0 | Strong problem (slide 3) and market (slide 5); competition lists alternatives without differentiators |
| Stage fit | 1 | 4 | 0 | 0 | Seed outline mostly followed; no retention, no operating model |
| Design and readability | 1 | 0 | 0 | 4 | 10 core slides; visual items not checked (no rendered slides) |
| Common mistakes | 3 | 1 | 0 | 0 | Cost of doing nothing not quantified; `no_dodged_competition` shown under competition only |
| AI company | 0 | 0 | 0 | 4 | Not an AI company |
| Diligence readiness | 1 | 0 | 2 | 0 | No data room mention; numbers fail |

## Numbers

| Check | Slides | Quotes | Result |
|---|---|---|---|
| ARR, traction vs model | 2, 7 | "Traction: ARR of $1.2M..." / "ARR $1,238,400 at the end of September 2026." | rounding ($38,400 within $50,000) |
| ARR, traction vs financials | 2, 9 | "Traction: ARR of $1.2M..." / "Financials: ARR of $1.5M today." | contradiction ($300,000) |
| ARR, model vs financials | 7, 9 | "ARR $1,238,400 at the end of September 2026." / "Financials: ARR of $1.5M today." | contradiction ($261,600) |
| Seat price vs `numbers.json` `unit.gross_price` | 7 | "$49 per seat per month" | match ($49.00) |
| Monthly burn vs `numbers.json` `fixed_monthly` | 9 | "Monthly burn $60K" | mismatch (deck $60,000.00, model $72,000.00) |
| Market arithmetic (computed) | 5 | "41,000 distributors in the US" x "pay $14,400 per year" | $590,400,000 vs stated $590M: rounding |

Ledger: 15 figures, all quotes verified on their slides; second read (slides 2 and 7, from the same extracted text) confirmed every quote it covered. Unrecorded: "9" and "2" on slide 1 (the close-time claim: add it to the ledger with a source). Coverage 0.882.

## Benchmarks used

- Seed round band $2M-$6M `[as of 2025, US]`: the $3M ask is inside it.
- Seed runway 18-24 months: slide 9 says 18 months, at the low edge.

## Not checked

- Visual design, readability on a phone and chart legibility: no rendered slides were reviewed.
- Second read ran on extracted text, so it proves the quotes exist in that text, not that the extraction matched the slides.
- No claim was checked against outside sources.
