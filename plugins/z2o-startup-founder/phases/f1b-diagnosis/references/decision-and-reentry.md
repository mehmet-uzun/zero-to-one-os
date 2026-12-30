# F1-B decision matrix and re-entry rule

Reference for `f1b-diagnosis` (also the `reentry_planning` slot). Source: playbook `07-f1b-teshis.md` 7.4 to 7.9 and `ek-h-kapi-bagimliliklari.md`. Thresholds marked heuristic need the human's confirmation and are calibrated with the first real run.

## Review taxonomy (fixed)

bug or crash, performance, price or paywall, onboarding, missing feature, content quality, support, privacy or trust, brand or sentiment. B adds integration and permission or role (review sites, support tickets); T adds install or OAuth and tool description (issues, directory reviews, error logs).

## Funnel order by branch

| Branch | Steps (fixed order) | Peer reference |
|---|---|---|
| C | impressions -> reach -> clicks or brand search -> installs -> registrations -> first meaningful action -> trials -> purchases -> revenue; plus D1, D7, D30 and revenue per download | first-party store peers, then subscription platform medians by region; cross-category retention compilations are context only |
| B | visitor -> signup -> activation -> PQL -> paid -> expansion; NRR and GRR | activation medians, time to first value, NRR and GRR medians; CAC payback is written, never a threshold |
| T | install or connection -> first successful tool call -> weekly active connections -> calls per user -> error rate -> external checkout | own three-cohort trend; no published benchmark |

## PMF signal (key of the matrix, heuristic)

- C: dimension 1 at least 2, or the retention curve flattens.
- B: GRR at least 80 percent and expansion (NRR at least 100 percent) in at least one segment.
- T: weekly active connections flatten and calls per user grow.

## Decision matrix

Evaluate top to bottom; the first matching row is the decision. The criteria are written before the diagnosis and never changed after it.

| Order | Situation (score card terms) | Decision | Next |
|---|---|---|---|
| 1 | No PMF signal; best segment still under 25 percent "very disappointed"; after two full loops (16 weeks) the retention curve did not flatten; C: revenue per download at day 60 below cost per install and no organic growth | `oldur_pivot` | two options in the K1B package: kill (the draft `sunset` method in F9) or pivot (new hypothesis through Mode A; the old app goes to sunset or maintenance). History shorter than 16 weeks: write `kurtar` instead and carry these criteria to the monthly review as pre-written kill criteria |
| 2 | PMF signal; the code base cannot meet platform requirements (blockers) or nobody knows the code | `yeniden_kur` | small (2-8 weeks to rewrite): rewrite; large: strangler pattern; the old app stays live, new navigation as opt-in beta. Re-entry phase F5 |
| 3 | PMF signal; at least one of technical, store, onboarding, monetization or data dimensions scores 1 or less | `kurtar` | 8-week stability and store loop with a feature freeze; re-entry phase by the rule below |
| 4 | No dimension at 1 or less; revenue near the median and a flat trend | `bakim` | no new investment; F9 in maintenance mode, monthly review |
| 5 | No dimension at 1 or less and an upward trend | `bakim` (scale label) | F9 in scale mode; growth work opens from the experiment backlog |

Notes: row 2 and the blocker exception look at the same signal; when both apply the decision is `yeniden_kur` and the phase is F5. Rating reset, relaunch and rebrand are not matrix decisions; they are execution options inside the re-entry phase (below). The matrix runs again monthly in F9 with the same table.

## Map: dimension -> re-entry phase

| # | Dimension | Re-entry phase | Backbone order (ties) |
|---|---|---|---|
| 1 | Product value (PMF) | F1-A, then F2 | 1 |
| 5 | Monetization | F2 (hypothesis), build in F5, price test in F9 | 2 |
| 8 | Brand and communication | F3 | 3 |
| 2 | UX and accessibility | F4 | 4 |
| 3 | Onboarding and activation | F4 | 4 |
| 4 | Retention | F4 (mechanics), lifecycle work continues in F8 | 4 |
| 9 | Technical health | F5 | 5 |
| 10 | Security and regulation | F5 | 5 |
| 11 | Data infrastructure | F5 (event schema), connection layer | 5 |
| 6 | Store or listing | F6 | 6 |
| 7 | Acquisition | F7 (organic and listing) or F8 (paid and lifecycle) | 7 |

## Rule

1. Candidates: dimensions scoring 1 or less (`NOT_ASSESSED` is never a candidate).
2. Selection: the candidate with the highest weight in the branch weight set (see `audit-360`).
3. Tie: the earliest phase in backbone order; same phase: both go into that phase's scope.
4. No candidate: Mode B enters F9 in maintenance or scale mode (matrix rows 4 and 5).
5. Blocker exception: a platform requirement that stops shipping an update (SDK deadline, expired target API, page-size rule after its date) or a store-rejection finding (no in-app account deletion) makes the re-entry phase F5 regardless of weights; the phase chosen by rule 2 waits as the first queue entry.
6. F2 quick check: when the chosen phase is not F2, a 30-minute check runs first: (a) is the value proposition still consistent with the review themes, (b) is the persona or ICP the paying cohort, (c) does a brand or store problem come from positioning, (d) does the monetization hypothesis contradict the diagnosis. A yes on (c) or (d) makes F2 the re-entry phase and queues the chosen one.
7. Skipped phases pass with "current state documented"; their gate criteria stay `NOT_ASSESSED` and are completed in the F9 loop.
8. Ek H prerequisites: the re-entry phase's gate is not assessed until the criteria it depends on pass (K7 and K8 depend on K5.event; K9 on K6.ortak.olcum). This never changes the selected phase; the prerequisite work is added to its preparation.

Example (numbers invented): a C product scores retention 1, store 1, data 0, technical 2, the rest 2 or more. Candidates: retention (weight 20), store (15), data (6). Selected: retention -> F4. Quick check clean. Ek H: the F4 gate relies on visible activation and retention events, and data scored 0, so K5.event becomes pre-work of the F4 preparation. Skipped F2 and F3 stay `NOT_ASSESSED`.

## Execution options inside the re-entry phase

| Option | Candidate when | Not a candidate when |
|---|---|---|
| Relaunch | decision `kurtar` or `yeniden_kur`, a release that fixes the root cause is ready, store dimension 1 or less | the root cause is not fixed |
| Rebrand | brand dimension 1 or less and the cause is the name or positioning (quick check c = yes), or the name check is red | brand search is most installs; keyword share of the name not measured |
| Redesign | UX or onboarding 1 or less and the problem is navigation or information architecture | no feature parity: never force a migration; opt-in beta and staged rollout |
| Store rating reset | old rating under 4.0 and the new release surely fixes the complaint; a prompt flow is ready | rebrand alone; the reset is global and irreversible: G1 package with the irreversible notice, the human performs it |

Bundle and package identifiers never change in a rebrand.
