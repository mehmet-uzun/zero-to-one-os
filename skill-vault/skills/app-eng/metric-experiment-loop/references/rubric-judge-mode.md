# Rubric-judge mode: generator and judge in separate roles

Use when quality cannot be computed by a command: landing copy, system prompts, designs, documents, implementations judged by behaviour. Core insight: agents grade their own output too generously, and making a separate judge strict is easier than teaching the generator to self-critique.

## Roles

| Role | Does | Must not |
|---|---|---|
| Planner | turns the brief into a spec and a rubric | write the deliverable |
| Generator | builds or revises from spec plus the last judge feedback | score its own work |
| Judge | scores against the rubric using evidence from the real artifact; writes feedback | suggest fixes and then grade those fixes; edit anything |

The judge is a separate subagent in a fresh context (the independent-verifier recipe fits; launch it with the read-only worker type when it only reads files). For running software, the judge exercises the live artifact (click, call, run), not only reads code.

## Rubric template

Weights sum to 1; scores 1-10 per criterion with anchored descriptions so the judge cannot hand out 7s.

```
Criterion (weight)      1-3                    4-6                         7-8                       9-10
Correctness (0.4)       core cases fail        happy path only             all cases, errors handled  edge cases too
Craft (0.3)             broken or generic      works but rough             polished, consistent       exemplary
Fit to brief (0.2)      misses the point       partly                      matches                    sharpens the brief
Originality (0.1)       template default       some custom choices         clear point of view        surprising and apt
```

Add explicit penalties for known weak patterns of your domain (generic phrasing, stock layouts, placeholder content). If the judge passes everything in round 1, the rubric is too lenient: tighten it.

## Loop

1. Planner writes `spec.md` and `rubric.md`.
2. Generator builds round 1 and commits; writes `generator-state.md` (what was built, known issues).
3. Judge scores, writes `feedback-<round>.md` with per-criterion scores, the weighted total and a list of specific issues ordered by score impact.
4. Generator reads the feedback file (not an inline summary), fixes every listed issue in order: functionality first, craft second, design third, originality last; commits; updates its state file.
5. Repeat.

Stop when the weighted score reaches the threshold (default 7.0 of 10), when the round cap is reached (default 8, never unbounded), or when 2-3 rounds in a row bring no improvement (plateau): then stop and ask the user. Report the score progression per round.

## Keep a ledger

Append one row per round to a decision ledger (round, scores, accepted or not, why). Mark each new result as better, equal or worse than the previous winner. A high judge score is never approval to publish, deploy or spend: those steps stay behind their own gates, and the default for anything with side effects is a dry run or preview.

## Cost and simplification

This mode costs many times a single-agent attempt. State the expected number of model calls before starting and stay under the spending cap. Each harness part (planner, sprint split, per-round judge) exists because the model could not do that step alone; when a stronger model can, remove the part (single planning pass, one final judging pass) and re-measure.

## Pitfalls

- The judge praising its own suggestions, or the generator seeing the rubric weights only after the fact.
- Feedback passed inline and truncated: pass files.
- Scores that rise while the artifact does not (reward hacking): spot-check the real artifact each round.
