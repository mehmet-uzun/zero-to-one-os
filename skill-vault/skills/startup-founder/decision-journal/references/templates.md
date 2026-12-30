# Templates

## Record: `records/YYYY-MM-DD-<slug>.md`

```markdown
---
id: YYYY-MM-DD-<slug>
date: YYYY-MM-DD
status: ACTIVE          # ACTIVE | FROZEN | REVIEWED | SUPERSEDED | WAITING
reversibility: two-way  # two-way | one-way | partial
stakes: medium          # low | medium | high
decide_by: YYYY-MM-DD   # or "open"
revisit: YYYY-MM-DD
frozen_until:           # optional
kill_triggered: false
supersedes:             # optional record id
superseded_by:          # optional record id
---
# Decision: <one line>

## Frame
Decision, owner, options (at least two plus do nothing), constraints (time, money, people), assumptions.

## First instinct
<verbatim, recorded before analysis>

## Questions
### <question text>
<answer verbatim>
(only the questions actually asked)

## Call
**<the call, stated plainly>**   (decide now | decide smaller | wait for X by DATE | no decision | wrong decider)

## Rationale
2 to 3 sentences. If different from the first instinct, say why.

## Success criteria (written before the call)
- <metric, threshold, date>

## Kill criteria (90 days)
- <metric, threshold, action if it fires>

## Dissent (verbatim)
- <who>: "<exact words>"

## Rejected options
- <option>: <reason> DO_NOT_RESURFACE

## Revisit
**YYYY-MM-DD**: what to look at and which numbers to pull.
```

## Index line: `INDEX.md`

```markdown
- 2026-01-15 | [<decision>](records/2026-01-15-<slug>.md) | **<call>** | <one-line rationale> | revisit 2026-04-15
```

## Review: `reviews/YYYY-MM-DD-<slug>.md`

```markdown
# Review: <decision title>
Decision date / review date / Result: WIN | PARTIAL | LOSS | MIXED

| Success criterion | Threshold | Actual | Met |
|---|---|---|---|

| Kill criterion | Threshold | Actual | Triggered |
|---|---|---|---|

## Dissent re-scored
- <who>: <concern> | materialized: yes/no/partly | cost: <value> | lesson: <sentence>

## Assumption audit
- <assumption>: held yes/no/partly, because ...

## First instinct vs final call
...

## Root cause (blameless; only if not a WIN)
Why chain, root cause, contributing factors, warning signs missed, in-control vs out-of-control.

## Change register
| Change | Owner | Due | Verified by |
|---|---|---|---|

Verification date: YYYY-MM-DD
```

## Matrix input: `matrix.json` (for `scripts/decision_matrix.py`)

```json
{
  "decision": "How to extend runway",
  "criteria": [
    {"name": "Speed to impact", "weight": 0.4},
    {"name": "Execution risk (10 = low risk)", "weight": 0.4},
    {"name": "Strategic fit", "weight": 0.2}
  ],
  "options": [
    {"name": "Cut costs", "scores": {"Speed to impact": 9, "Execution risk (10 = low risk)": 8, "Strategic fit": 5}},
    {"name": "Bridge funding", "scores": {"Speed to impact": 6, "Execution risk (10 = low risk)": 5, "Strategic fit": 7}}
  ]
}
```
