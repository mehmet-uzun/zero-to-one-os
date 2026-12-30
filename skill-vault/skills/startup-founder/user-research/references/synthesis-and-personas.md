# Synthesis, JTBD and personas

## Thematic analysis (qualitative core)

1. Familiarize: read everything before coding.
2. Code: tag each observation generously (easier to merge than split).
3. Develop candidate themes by grouping codes.
4. Review themes against the data: enough evidence, distinct, coherent story?
5. Define and name each theme in 1-2 sentences.
6. Report findings with evidence.

Affinity mapping: one observation per note; let categories emerge; move notes freely; split oversized clusters; outliers are interesting, do not force them in. Triangulate: different methods (interviews + survey + analytics), different participants or segments, different points in time. When sources disagree, that often reveals segments.

## Per-interview extraction

Observations (behavior vs attitude, with context: when, where, with whom, how often); direct quotes (specific, vivid, attributed to participant type not name; a quote is evidence, the finding is your interpretation); behaviors vs stated preferences (behavior is stronger; note contradictions; workarounds are unmet needs in disguise); intensity (emotional language, frequency, effort spent on workarounds, impact when it goes wrong).

Cross-interview: which observations recur, how many participants per theme (X of Y), segment differences, contradictions, surprises.

## JTBD extraction frame

For each asset extract: jobs (functional, emotional, social), pains (prioritize unprompted and emotional ones), trigger events (what changed that made them look: team growth, missed target, embarrassing incident, competitor move), desired outcomes (exact words), vocabulary (exact phrases, "drowning in spreadsheets" beats "manual process inefficiency"), alternatives considered (including do nothing, hire someone, build internally). Job statement: "When <situation>, I want to <motivation>, so I can <outcome>."

Win/loss and churn: segment by reason (price, features, fit, timing); never average across churn causes. NPS: passives and detractors carry more improvement signal than promoters; pair scores with verbatims. Support tickets: categorize first (bug, confusion, missing feature, expectation mismatch).

Score each theme by frequency x intensity; keep 5-10 money quotes per theme; flag where customers say one thing and do another. Insight rule: a finding is an insight only with recurrence across independent participants (default 3, raise for high stakes); below that it is an ANECDOTE and becomes a probe for the next round.

## Personas

Build only from data: at least 5-10 data points from a consistent segment (more is better; 20+ with two source types for production use). Define by behavior (usage frequency, workflow, goals, context), not demographics; 3-5 personas is the useful range.

```
<Persona label> | <role>
Profile: title range, company size, industry (only if narrow)
Primary job to be done (one sentence)
Trigger events
Top pains (their words, with counts)
Desired outcomes and how they measure them
Objections and fears
Alternatives considered
Key vocabulary (sourced phrases)
Where to reach them
Confidence: sample size, sources, what is provisional
```

Anti-patterns: cute names, averaging across segments, invented details (leave blank if no data), fictional archetypes, static personas (revisit quarterly), personas that change no decision. Validate by showing to 3-5 real users ("does this sound like you?") and cross-checking support tickets and analytics.

## Opportunity sizing

Per finding estimate addressable users, frequency (daily to one-time), severity (blocker, friction, annoyance), and willingness to pay or retain. Show the math and use ranges, not false precision ("1,500-2,500 users a month"). Compare opportunities against each other for a relative ranking.

## Deliverable menu (ask which)

Synthesis report; quote bank by theme; persona document (1-3); JTBD map by segment; competitive summary (what customers say about alternatives); research gap analysis; optional single-file decision room (see `evidence-ledger.md`). Final report always includes a Confidence and Gaps section.
