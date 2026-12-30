# Creative strategy loop

Generation answers "make ads". This answers which ads are worth making, in what order, at what production cost, and how each month's results feed the next plan.

```
Signals -> Concepts (evidence-ranked) -> Roadmap (tiered, capacity-checked) -> Briefs -> produce -> Monthly retro -> back to the icebox
```

## Step 1: read three signals

One source alone misleads: the account shows what worked among things tried, customers show why they buy in their words, organic content shows what the audience chooses to watch unpaid.

| Signal | Pull | Source |
|---|---|---|
| Account performance | Winners and losers by angle, hook, format; funnel metrics per concept; fatigue state | Platform export or read access |
| Customer and brand | Verbatim pain, desire, objection language; unexpected use cases; who actually buys | Corpus: reviews, comments, call notes, support themes |
| External organic | What the niche watches unpaid: hooks, formats, vocabulary; competitor ads that have run long | Public ad libraries, the user's observations (`competitor-ad-observation.md`) |

Cadence: monthly deep dive (all three, feeds the monthly slate) plus a short weekly refresh (new winners and losers, new review themes). Research beyond what the next decision needs is busywork; every session ends in concepts. Every insight carries its receipt (which review, which ad's metrics, which post); an insight without a source does not enter the icebox.

## Step 2: evidence-ranked concepts

A concept is one testable hypothesis: segment x motivation x angle x format, with evidence attached. "Video for parents" is not a concept; "new parents with night feeds (40+ reviews mention 3am) x 'quiet enough not to wake the baby' x before/after demo x night-shot video" is.

| Tier | Evidence | Weight |
|---|---|---|
| 1 | Own account: a converting ad with the same angle or segment | Strongest, iterate and extend |
| 2 | Customers verbatim: recurring review or call language | Strong |
| 3 | Competitor creative running 60+ days (presumed working) | Good, adapt the angle, never the ad |
| 4 | Organic engagement on the theme | Moderate, validate cheaply |
| 5 | Cross-niche pattern | Weak, icebox until corroborated |
| 6 | Team hunch, no external signal | Weakest, low-fidelity test or drop |

Evidence earns roadmap priority (earlier slot). Production tier is a separate call (validation strength, assets, capacity, risk): even a tier-2 concept starts low fidelity until it shows a funnel signal.

## Step 3: branch on account state

**Exploration** (nothing, or nothing new, works): go wide, mostly net-new concepts across segments and angles, iterations a small minority (iterating losers multiplies losers). Define "win" per metric: a hold-rate lift, a CPC drop or a conversion-rate bump on any test is a lead worth pulling. Iterate only on hits. Check root causes while testing: boring creative, overcomplicated message, unclear offer, narrow audience driving CPM.

**Scaling** (some concept converts profitably): go deep on the winner while it is open. A slate of visually distinct variations of the winning concept (same message, new execution; near-duplicates cannibalize reach and teach nothing), a remix lane (tonal or emotional re-executions), sub-angle probes inside the winning segment. Keep a small exploration share alive: winners fatigue and the next winner is rarely an iteration of the current one. Speed matters; the window is finite.

## Step 4: roadmap artifact

One living document (`roadmap.md` beside the corpus):

```
## Icebox        every concept, evidence tier and source attached, nothing scheduled
## This quarter  2-4 themes chosen from the icebox, with why-now
## This month    slate: concept | evidence tier | production tier | owner | status
```

| Production tier | Cost | What | Use for |
|---|---|---|---|
| T1 Iteration | Hours | New hook, caption or crop on an existing asset | Extending winners |
| T2 Remix | Days | New creative from existing footage, assets or generated material | Decent evidence or a first low-fidelity signal |
| T3 Production | Weeks | Net-new shoot, creators, full build | Only own-account proof or a prior low-fidelity funnel signal |

**Capacity check**: count what the team or pipeline can produce at quality this month and roadmap to that number. Cut by evidence rank until the slate fits. From the slate write one brief per concept (segment, motivation and verbatim source, angle, format, hook matrix rows, production tier, success metric).

## Step 5: monthly retro (`retros/<period>.md`)

```
## Winners      concept, funnel numbers, WHY (which element earned it)
## Losers       concept, where in the funnel it died, hypothesis
## Metric wins  full-funnel losers with one strong metric (leads, not losses)
## Learnings    pattern-level notes written back into the icebox
## Kills        concepts retired, with reason
## Next slate   first draft of next month, updated evidence ranks
```

- Judge concepts, not ads: three executions failing says the concept is wrong; one failing says the execution was.
- Read the funnel, not the ROAS column.
- Enough data before verdicts; a two-day read is a coin flip.
- Every learning lands somewhere (icebox update, re-rank or kill). A retro that changes nothing was a meeting.

## Failure modes
- Roadmapping without a diagnosis.
- Iteration-heavy slates in exploration state.
- Ignoring capacity.
- Evidence-free concepts jumping the queue (the loudest hunch ships as a T3 shoot while tier-2 customer language waits).
- Retro as theater.
- Scaling-state complacency: 100% of the slate on winner variations.
