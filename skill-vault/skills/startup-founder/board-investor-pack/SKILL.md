---
name: board-investor-pack
description: "Board and investor materials from one source of truth: board deck, board prep, hard-question rehearsal, investor update, pitch deck, one-pager, business case. TR: kurul sunumu, yatırımcı güncellemesi, zor soru provası, şirket anlatısı."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Board and Investor Pack

Produce everything that goes to a board or to investors from one verified set of facts, then check every number against it before delivery. Covers the board deck, the rehearsal for a hostile board, investor update, pitch deck, one-pager, memo, business case, and the company narrative translated per audience. When two documents disagree on a number, stop drafting and resolve the conflict first.

Paths (`references/...`, `templates/...`) are relative to the directory containing this SKILL.md.

## When to use

- Preparing a quarterly or monthly board meeting, investor update or fundraising materials.
- Rehearsing a board meeting where every number must be known cold.
- Writing a business case, one-pager or investor memo.
- Keeping the story consistent across employees, investors, customers and candidates.

## When not to use

- Role-by-role strategic debate or a decision between options (this builds materials and rehearsals, not the decision).
- Building the underlying financial model or market sizing (use the finance and market research methods; this consumes their output).
- Producing the slide file itself: write the content here, then hand it to a presentation or document method.
- Grading an existing investor deck against a rubric and reconciling its numbers: pitch-deck-review. Simulating an investment committee's decision: investor-committee-sim.

## Steps

1. **Fix the source of truth.** List, with owner and as-of date: traction metrics (ARR, growth, NRR, margin, burn, runway, headcount), pricing and revenue assumptions, raise size and instrument, use of funds, team names and titles, milestones and dates. Read from the user's files and systems; mark anything missing as `[TBD]`. Never invent a number. Save the list as `source-of-truth.md` next to the deliverable.
2. **Choose the audience and asset.** Board (quarterly full deck, monthly condensed), investor update, pitch deck, one-pager or memo, business case, accelerator application. Ask once for cadence, stage and audience type (early investor, growth investor, strategic investor, independent director).
3. **Draft board decks section by section** with `templates/board-deck-template.md`. Every section follows headline, data, narrative, ask or next. Order: executive summary, key metrics, financial update, revenue and pipeline, product, growth, engineering, people, risk and security, strategic outlook with asks, appendix.
   - Executive summary: exactly 3 sentences (state of the business, the biggest event this period, where next quarter goes).
   - Metrics: 6 to 8 only, each with actual, target, previous period and status.
   - Each variance gets one sentence of cause. A forecast carries a confidence level and what would move it ("high confidence 2.6, upside to 2.9 if two late deals close").
   - ARR waterfall: starting, new, expansion, churn, contraction, ending; NRR = (ending ARR minus new-logo ARR) / starting ARR.
   - Asks are specific and named ("three introductions to finance heads at companies of stage X").
   - Appendix kept current and under about 20 slides; decks over about 25 slides get cut.
4. **Use the four-act spine** when reporting against plan: where we said we would be, where we are, why the gap exists (one cause per variance), what we are doing (specific, dated, owned). Put the key message by slide 3. Deliver bad news with `references/deck-frameworks.md` (state it plainly, own the cause, show the analysis, present the fix, update the forecast with its assumptions); tell the board before the deck when a quarter went badly.
5. **Draft investor assets** from the same source. Pitch deck flow: company and wedge, problem, solution, product, market, business model, traction, team, competition, ask, use of funds and milestones, appendix. One-pager and memo: one clean sentence on what the company does, why now, traction early, a precise ask, claims that are easy to verify. Financial models: explicit assumptions, base and bear (and bull where useful), layer-by-layer revenue logic, milestone-linked spending, sensitivity where the decision depends on an assumption. Business case: outline in `references/business-case-outline.md`.
6. **Show the work in every calculation**: formula, inputs, steps, units, interpretation, and a benchmark with its source. Tailor focus by stage and investor type (see `references/deck-frameworks.md`).
7. **Rehearse** with `references/board-rehearsal.md`: numbers-cold list, adversarial questions per agenda item, mock meeting, director-by-director preparation, 48-hour checklist.
8. **Align the story** across audiences with `references/company-narrative.md`: one core narrative, an audience translation matrix, contradiction check against what each audience was told last.
9. **Preparation calendar for a quarterly board**: four weeks out agenda with the chair; two weeks out materials (CEO letter of 1-2 pages, one-page dashboard, financial review, strategic updates, risk register); one week out distribute the pack (48 to 72 hours before at the latest); within 24 hours after, send action items and promised data.
10. **Run the quality gate** below, then hand over the files.

## Verification

- Every number in each document appears in `source-of-truth.md` and matches it exactly; list any number that does not and fix it before delivery.
- Totals add up: use of funds sums to the raise, ARR waterfall sums to ending ARR, revenue layers sum to the total, headcount by function sums to total headcount.
- Assumptions are visible, not buried; fragile ones carry ranges instead of false precision.
- Every metric has a target and status; every variance has a one-sentence cause; every forecast has a confidence level.
- Team names and titles are identical across deck, memo, one-pager and application.
- No unverifiable claims, no hype language; the asset could be defended line by line in a partner meeting.
- Placeholders still open are listed explicitly as `[TBD]` in the hand-over note.

## Pitfalls

- Burying bad news, leading with good news to soften it, or explaining without owning ("market conditions" is context, not a cause).
- Showing a revised forecast without its assumptions or a fix without data behind it.
- Metrics without targets; no narrative; vague asks; stale appendix; designing for the reader instead of the room (decks are spoken).
- Different numbers in the deck and the model, or an investor story that contradicts what employees hear. Board members talk to staff and candidates search the web.
- Smoothing the real number. Use the real figure and name the weakness before the board does.
- Giving the board or investors figures that have not been verified against the source systems this week.
- Legal, tax or securities-law statements in investor materials: flag them for professional review instead of asserting them.

## References

- `references/deck-frameworks.md`: SaaS metric set and waterfall, deck structures, investor-type tailoring, bad-news handling, appendix, cadence, logistics.
- `references/board-rehearsal.md`: preparation framework and adversarial question bank.
- `references/company-narrative.md`: core narrative, audience matrix, contradiction check, crisis communication order.
- `references/business-case-outline.md`: investor-ready business case outline and best practices.
- `templates/board-deck-template.md`: fill-in deck template with `[TBD]` placeholders.
