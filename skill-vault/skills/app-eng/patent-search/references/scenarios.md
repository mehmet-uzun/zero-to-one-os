# Scenarios, intake and dates

## Why the scenario must be fixed first

The five scenarios use different strategies; running one and calling it another gives dangerous answers.

| Scenario | What goes wrong with a generic search |
|---|---|
| Novelty | Misses claim-level proximity: "looks novel, is not" |
| Freedom to operate (FTO) | Includes expired or abandoned patents, or misses pending ones: "looks blocked, is not" or the reverse |
| Landscape | Misses classification trends: incomplete competitor picture |
| Diligence | Misses the assignment chain: ownership not verified |
| Invalidity | Includes art after the priority date: useless against the target |

If the user wants several, pick the primary one now and run the others as follow-up searches.

## Intake (one question at a time, stop after the last applicable one)

1. **Invention or target.** "Describe the invention in 2-3 sentences: what it does and what is new compared with existing approaches." Reject generic answers ("AI for healthcare"); ask once more "what does it do that existing systems do not?", then proceed with a caveat in the report. For invalidity, ask for the target publication number instead; for diligence, the target entity, its subsidiaries and predecessor names.
2. **Scenario.** Novelty, FTO, landscape, diligence or invalidity. Refuse to start without one.
3. **Jurisdictions** (FTO, landscape, diligence only). Where the product is made, used, sold or imported; where the target operates. Novelty and invalidity art is worldwide.
4. **Known art.** A publication number or paper the user already knows. Accept "none", but ask whether they have seen any related work informally.
5. **Risk tolerance** (novelty and FTO). Strict (one close hit stops the path) or signal (lay of the land).
6. **Attorney status** (novelty and FTO). Confirm the user understands this is a technical search signal, not a legal opinion, and whether a patent attorney is involved. Record the answer in the log.

Never reopen intake once searching starts; new information becomes a note and, if material, a follow-up search.

Out of scope, flag at intake: trademarks (different registers and tests), copyright (no registration search needed for rights to exist), trade secrets (not public by definition).

## Scenario summaries

`scripts/scenario_router.py` prints the exact plan; this is the reasoning behind it.

### Novelty
- Narrow queries on invention-specific terms (3), broad concept queries with synonyms (2), one classification-restricted query after the first round, one non-patent-literature query. Optional citation chasing from the closest art.
- Rank by how many elements of the invention's core claim each reference discloses; claim 1 wording overlap is a screening signal only.
- Verdict: NOT NOVEL if one reference discloses every element; POTENTIALLY NOVEL if all elements appear only across a combination or one element is unclear; NOVEL (signal) if at least one essential element is absent from every reference found.
- Report: expanded closest art (8-10 hits with claim 1 text), claim-differentiation suggestions.

### Freedom to operate
- Per jurisdiction: 3 keyword queries with jurisdiction filter; one classification query; pending applications in the same classes; legal status and term for every candidate.
- In-force patents only for the risk table; pending applications with published claims listed separately (they may still grant, often with changed claims).
- Rank claim by claim: does the product as designed practise every element of an independent claim?
- Verdict per jurisdiction: CLEAR, FLAGGED (1-2 claims or unclear, design-around plausible), HIGH RISK (3 or more, or one with no workable design-around).
- Report: FTO flags as main section, geography expanded, design-around options and jurisdiction plan.

### Landscape
- Broad technology queries, classification extraction, one query per top-5 filer, optional citation graph for foundational families. 10-year publication window.
- Rank filers by family count, then recency; mark entrants whose first family is under 2 years old.
- Verdict: CONCENTRATED (top 3 hold over 60% of families), COMPETITIVE (top 10 hold 60-90%), EMERGING (long tail).
- Report: filer table, 10-year trend, class distribution, who to watch.

### Diligence
- Assignee queries with name variants, subsidiaries and predecessors, key inventors, assignment records per asset, family resolution and legal status for every hit, classification profile against the core business.
- Group by family; rank by claim breadth, remaining term, forward citations, fit to core business.
- Verdict: PORTFOLIO VERIFIED, PARTIAL VERIFICATION, OWNERSHIP RISK.
- Report: portfolio table (family, members, status, expiry, recorded owner, chain gaps), red flags.

### Invalidity
- Fetch the target: claims as granted, effective priority date, classes, cited art, prosecution history. Then class-restricted and claim-language queries dated strictly before the priority date, plus non-patent literature and products.
- Rank by knock-out potential: one reference covering every element of the broadest independent claim first, then combinations with a reason to combine.
- Verdict: KNOCK-OUT FOUND, STRONG OBVIOUSNESS COMBINATION, WEAK OBVIOUSNESS, NO MATERIAL ART FOUND (in this search set).
- Report: knock-out candidates with element mapping, per-claim invalidity map.

## Date discipline

Record all four dates per hit and never mix them up:

| Date | Meaning |
|---|---|
| Priority date | Earliest filing whose priority is validly claimed; sets what counts as prior art against it |
| Filing date | When this application was filed |
| Publication date | When the application became public (often about 18 months after priority) |
| Grant date | When the patent was granted |

Legally relevant date by scenario: novelty, priority date of each reference against the planned filing date; FTO, grant date, expiry and current status; landscape, publication date; diligence, grant, assignment execution and recordation dates; invalidity, the target's effective priority date as the cutoff (account for provisional and earlier priority claims).

## Error handling

| Situation | Response |
|---|---|
| No scenario chosen | Do not search; ask again with examples |
| Generic description | Ask the differentiator question once, then proceed with a caveat |
| Rate limit or error | Wait 3 s, retry once, log it; try the next source for that query |
| 3 consecutive failures | Stop, tell the user which sources failed and what is missing |
| Claims not retrievable | Fall back to the abstract and mark the hit "abstract only" |
| Family data incomplete | Note it; possible duplicates may remain |
| Fewer than 3 relevant hits | Say "niche art or a genuine gap"; never pad |
| Invalid target number | Check the format and ask the user to confirm before searching |
