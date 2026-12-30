# Positioning checklist

Run before a competitive positioning goes to a deck, a board, an investor or sales. Mark each item `pass`, `warn`, `fail` or `n/a` with one line of evidence. Definitions of moats, vanity axes, the substitution test and the claim stress test are in [moat-definitions.md](moat-definitions.md); the landscape file rules are in [landscape-csv.md](landscape-csv.md).

Score = `(pass + 0.5 x warn) / (items - n/a) x 100`. The score summarizes the review; any `fail` in Coverage, Moats or Misconceptions blocks external use until fixed or explicitly accepted by the user.

## Coverage

| id | item | pass | warn | fail |
|---|---|---|---|---|
| C1 | Enough competitors | 5 or more rows | 3 or 4 rows | fewer than 3 (thin landscape) |
| C2 | Type mix | Direct plus Indirect or Substitute present | only one type | only Direct, no alternative considered |
| C3 | Do nothing and workarounds | at least one Substitute row | mentioned in text only | absent |
| C4 | New entrants | recent launches and funded newcomers searched and dated | searched, nothing dated | not searched |
| C5 | Obvious incumbents | every name a buyer would raise is in, or out with a reason | one exclusion without reason | a well-known incumbent missing |
| C6 | Substitution test | every row has a genuine, adjacent or not-a-competitor verdict with reasoning | verdicts without reasoning | not applied |

## Positioning map

| id | item | pass | warn | fail |
|---|---|---|---|---|
| P1 | Axes matter to the buyer | both tied to a stated purchase criterion | one tied | neither |
| P2 | Axes are not vanity | both spread competitors | one flagged | both flagged |
| P3 | Coordinates are evidenced | each point has a source or a labeled estimate | most do | unsourced placements |
| P4 | Axes independent | not correlated | partly correlated | same dimension twice |
| P5 | We are differentiated on at least one axis | yes, with evidence | yes, by estimate only | mid-pack on both (report it as a finding) |

## Moats

| id | item | pass | warn | fail |
|---|---|---|---|---|
| M1 | All six types rated for us and each competitor | complete | one or two missing | most missing |
| M2 | Evidence floor | every `strong` and `moderate` has evidence and a source type | some short evidence | `strong` without evidence |
| M3 | Trajectory | given for every active moat | some missing | none |
| M4 | Custom types justified | definition present, not a restated regulatory moat | thin definition | undefined or restates patents or licenses |
| M5 | Aggregates by rule | moat_count, strongest_moat, overall_defensibility computed as defined | computed, rule not shown | blended single score |

## Evidence

| id | item | pass | warn | fail |
|---|---|---|---|---|
| E1 | Every row linked and dated | all | stale rows flagged and listed | missing links or dates |
| E2 | Researched versus estimated separated | labels on every claim | partial labels | mixed without labels |
| E3 | Prices sourced | listed or `unknown`, currency stated | some unknown | invented or symbol-mixed prices |
| E4 | Information gaps listed | each with a next step | listed without next steps | missing |

## Narrative

| id | item | pass | warn | fail |
|---|---|---|---|---|
| N1 | Claims stress-tested | every claim has a verdict, evidence and the hardest challenge; at least one `holds` | mostly `partially_holds` or `unproven` | not tested, or all `does_not_hold` |
| N2 | Gap tied to evidence | gap cites rows and complaints, or "No gap" stated plainly | gap stated without rows | gap invented to fit the pitch |
| N3 | Defensibility path | names which moat is being built, how, and by when | direction without steps | none |
| N4 | Matches existing materials | consistent with the deck or site, or differences explained | small unexplained differences | contradicts them (n/a when there is no deck) |

## Misconceptions

| id | item | pass | fail |
|---|---|---|---|
| X1 | No "we have no competitors" | the buyer's current solution is named | the claim appears anywhere |
| X2 | No feature-checkbox thinking | comparison is about buyer outcomes | a tick-box grid presented as the advantage |
| X3 | No motive guessing | changes recorded as facts | competitor intentions stated as fact |
| X4 | Simulated is labeled | panel or model output marked simulated, never shown as customer evidence | simulated output presented as demand |
