# Evidence ledger and decision memo

Use before synthesis. The ledger keeps weak evidence from looking strong.

## Source types

`interview`, `usability` (observed task behavior), `support` (ticket, chat, forum), `survey`, `analytics`, `sales` (call, objection, lost-deal note), `review` (store or marketplace reviews), `field note` (success or onboarding team observation), `stakeholder` (internal opinion: context, never user evidence).

## Ledger row

| Field | Rule |
|---|---|
| id | Short stable id: I-03 (interview), T-14 (ticket), M-02 (metric) |
| source_type | One of the types above |
| segment | User type or `unknown` |
| signal | One-sentence observation |
| quote_or_metric | Verbatim quote or number as supplied, otherwise `not provided` |
| strength | strong, medium, weak (below) |
| limitations | Why this may be biased or incomplete |
| date | Source date; weight the last 12 months more |

Never invent quotes, speaker names, participant counts, dates or metrics. Missing numbers are written `not provided` plus what evidence would raise confidence.

## Strength

- strong: repeated evidence from several independent sources; or behavior directly observed (not only self-reported); or a metric and a qualitative signal agree; or the pain appears across more than one segment.
- medium: specific and plausible, one source type, or a concrete quote or ticket without a broader count.
- weak: anecdotal, secondhand, mostly stakeholder opinion, missing date, segment or sample size, or only indirectly related to the question.

## Theme confidence

Not the average of source strength. Ask: does the theme explain observed behavior; does it repeat across source types or segments; is there a plausible alternative explanation; could a small test falsify it quickly?

| Label | Criteria |
|---|---|
| High | 3+ independent sources, mentioned unprompted, consistent across segments, behavior-backed |
| Medium | 2 sources, or only prompted, or one segment |
| Low | Single source or possible outlier; shapes discovery, not roadmap commitment |

Every theme cites at least two evidence ids or is labeled low confidence. Name themes with verbs ("Teams abandon setup when the first blank state asks for too much"), not nouns ("onboarding problem"). Surface contradictions and segment differences instead of averaging them away.

## Source bias cheat sheet

| Source | Bias |
|---|---|
| Interviews | Small n, skew to engaged customers |
| Win/loss | Rationalization, recent memory only |
| Reviews | Skew to strong opinions |
| Community posts | Skew technical, skeptical, vocal minority |
| Support tickets | Skew to problems; the silent majority is absent |
| Open survey text | Primed by question framing |
| Multiple-choice survey | An artifact of the options offered |
| Job postings | Aspirational, not current pain |

## Opportunity score

Score 3-5 options 1-5 on each dimension: evidence strength (1 anecdotal, 3 repeated in one source type, 5 repeated across sources or behavior plus metric); user pain (1 mild friction, 3 slows the task, 5 blocks activation, trust or retention); business leverage (1 unclear, 3 helps a known funnel, 5 maps to critical activation, conversion or expansion); implementation risk (5 = small, reversible, easy to test; 1 = large, unknown, hard to reverse). Show all four dimensions and the total. The total starts the conversation; it does not replace judgment. If the recommendation rests on weak evidence, the first step is a discovery or prototype test, not a build.

## Decision memo (readable in under a minute)

1. Recommended move (label: recommended, tentative or needs more evidence)
2. Why now
3. Supporting evidence ids
4. What could be wrong
5. What to measure next
6. Reversible next step

## Checklist before delivering

P0: decision question stated; recommendation labeled; every ledger row has all fields; quotes only as supplied; stakeholder opinion marked separately; missing numbers `not provided`; experiments have metric, success threshold and expected learning; assumptions and limitations visible; no invented participants. P1: contradictions shown; scoring consistent with the ledger. P2: at least one experiment reversible within one sprint.

## Optional single-file decision room

On request, deliver one self-contained HTML file (no framework, vanilla JS only) with: header (decision question, confidence, last-updated), executive readout, filterable evidence ledger, theme map with evidence ids, opportunity matrix, decision memo, experiment queue (owner, metric, threshold), assumptions and limitations. Use the project's own design tokens if one exists, otherwise a neutral palette; keyboard reachable controls, visible focus, no horizontal scroll at 375px width, confidence encoded by text label as well as color.
