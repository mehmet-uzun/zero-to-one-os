# Orchestration patterns

Copy-paste shapes. Pick with `decision-and-intake.md`, adapt, then lint with `scripts/validate_workflow.py`.

## 1. Fan-out then synthesize
```js
const findings = await parallel(
  questions.map((q, i) => () =>
    agent(`Research and report verified facts:\n\n${q}`, { label: `q${i + 1}`, schema: RESEARCH_SCHEMA }))
)
const report = await agent(`Synthesize:\n${JSON.stringify(findings.filter(Boolean))}`, { model: 'opus' })
```
Wide research is this shape with one item per sub-agent; template `assets/templates/wide-research.js`.

## 2. Pipeline (no barrier)
```js
const results = await pipeline(
  DIMENSIONS,
  d => agent(d.prompt, { label: `review:${d.key}`, schema: FINDINGS_SCHEMA }),
  review => parallel((review?.findings ?? []).map(f => () =>
    agent(`Adversarially verify: ${f.title}`, { schema: VERDICT_SCHEMA })))
)
```

## 3. Barrier for dedup or merge
```js
const all = await parallel(DIMENSIONS.map(d => () => agent(d.prompt, { schema: FINDINGS_SCHEMA })))
const deduped = dedupeByFileAndLine(all.filter(Boolean).flatMap(r => r.findings))
```

## 4. Loop until target count
```js
const bugs = []
while (bugs.length < 10 && bugs.length < 100) {      // hard cap always present
  const r = await agent(`Find bugs NOT already listed:\n${JSON.stringify(bugs)}`, { schema: BUGS_SCHEMA })
  if (!r?.bugs?.length) break
  bugs.push(...r.bugs)
}
```

## 5. Loop until budget runs low
```js
while (budget.total && budget.remaining() > 50_000) { /* one agent per round, break when nothing new */ }
```

## 6. Loop until dry
Stop after K consecutive rounds with no new findings; keep a `seen` set and a hard cap. See `assets/templates/loop-until-budget.js`.

## 7. Skeptic vote
```js
const votes = await parallel(Array.from({ length: 3 }, (_, i) => () =>
  agent(`Try hard to REFUTE this claim, return { refuted: boolean }:\n${claim}`, { label: `skeptic:${i + 1}`, schema: VERDICT_SCHEMA })))
const survives = votes.filter(v => v && !v.refuted).length >= 2
```
A verifier that could not run (rate limit, API error) counts as unverified, not as refuted.

## 8. Judge panel
Diverse drafts in parallel, parallel scoring by a cheap model against a rubric, refine the winner on a strong model. Compute the winner in code from the scores.

## 9. Moderated rounds
Parallel researchers append to a shared notes file. A moderator in a separate context writes a short summary and a steering note. Only that last note is injected into the next round. Limit to 2-3 rounds, then a report step. Scaffold: `scaffold_workflow.py --topology moderated-rounds`.
For long unattended runs add the guards of pattern 14 (end marker, partial path, degenerate sweep, floor stop).

## 10. Planned tasks with a model tier table
A planner step returns a task list (id, kind, goal, allowed tools). A constant table in the script maps kind to model tier (scan cheap, analyze mid, synthesize strong). Each task runs in its own agent; one synthesis. Template `assets/templates/planned-tasks.js`.

## 11. One goal-driven agent step between fixed nodes
Keep most nodes fixed. For the one step whose route is unclear, give one agent a goal and an explicit allowed-tool list. Branch afterwards on the agent's schema, for example `if (r.needs_fix) { ... }`, never on prose.

## 12. Nested workflow
`await workflow('research-fanout', args)`: one level deep, verify availability in the host.

## 13. Shared findings shape
Parallel auditors return the same schema (`findings-schema.json`: prefixed check id, severity, evidence, data source). The script validates each result, skips invalid ones with a `log()` warning, and computes score and letter grade in code. Template `assets/templates/audit-with-findings-schema.js`.

## 14. Ledgered rounds (long, unattended, many workers)
For runs where each round plans questions, workers answer, and a judge reads the answers. The orchestrator does none of the thinking and never reads worker prose; it acts only on mechanical verdicts (schema fields, a script's one-line output).

1. **Append-only ledger.** A judge in its own context writes claims as numbered lines in a ledger file, status `OPEN`, `PROVED`, `REFUTED`, `SKETCHED`. Lines are never deleted; a wrong one is withdrawn by a later `RETRACT <n>: reason` line. Tag the target `[GOAL]` and independent checks `[AUDIT]`.
2. **No early finish on one voice.** Conclude only when the newest in-force `[GOAL]` line is settled and at least two separate `[AUDIT]` lines (different workers, each citing the goal line by number) back it. Same idea as the skeptic vote, enforced by a checker script, not by prose.
3. **End marker.** Each worker's last line is `=== END OF ANSWER <Q> ===`. `scripts/answer_status.py DIR Q1 Q2 ...` separates finished from cut-off files, moves cut-off ones to `<Q>.partial.md` and treats them as a hint, not as evidence. One retry per cut-off query.
4. **Degenerate sweep.** Before the next round's judge uses the previous answers, it marks each `OK` or `DEGENERATE: reason` (refusal, empty, off-topic) and ignores the degenerate ones. Nothing is re-run for a degenerate verdict.
5. **Floor stop.** If fewer than 30 percent of a round's queries come back answered or partial, stop: quota or an outage, not a hard question. `answer_status.py` exits 3 and prints `FLOOR STOP`.
6. **State file.** After every step write `state.md` (settings in force, phase, attempt counters). A relaunch reads it and continues at the recorded phase; settings recorded there win over new ones.
7. **Cheap early, strong late.** Early rounds: wide and cheap workers. After an escalation round (for example round 4): fewer, more focused strong-tier workers. Cap rounds (`MAX_ROUNDS`) and extra queries per step.
8. **Self-contained deliverable.** The final document must not cite run files; check with one `grep` for the file-name patterns and send it back once if any remain.
9. **Verbatim quotes by shell.** When a judge must carry earlier text into a query, it splices it with the shell (`sed -n`, `cat`) instead of retyping.

The round's own prompts follow [stage-prompt-contract.md](stage-prompt-contract.md).

## Merge strategy by output type

| Output type | Merge |
|---|---|
| Documents or reports | append in a fixed order, then one editing agent |
| Code changes | union, then run the whole test suite |
| Test results | intersection of passes; any failure stays a failure |
| Conflicting recommendations | a judge agent with the evidence, never averaging |
| Partial results | proceed when a quorum (for example 80 percent) returned; list the missing ones |

## Error handling

Classify a failed agent before reacting.

| Class | Examples | Action |
|---|---|---|
| Transient | rate limit, timeout | the runtime retries stalled agents; for logic retries use a counter (max 2-3) |
| Permanent | bad input, missing permission | no retry; record and skip |
| Degraded | partial or low-quality output | accept if it meets the minimum, flag it as incomplete |
| Unknown | anything else | stop and report |

- Every retry loop has a counter. Never retry the same prompt more than twice.
- A poison input (the same item failing repeatedly) is quarantined: log it, continue with the rest, list it in the final result.
- Before any retry, undo or tolerate side effects of the first attempt; make agent tasks idempotent.
- Deliver partial results: 8 of 10 succeeded means return 8 and name the 2.
- Checkpoint by stage: write stage output to a file inside the agent that produced it so a rerun can read it instead of recomputing.

## Schemas

Plain JSON Schema constants passed through `{ schema }`. The schema shapes only what comes back from one `agent()` call; between stages, `JSON.stringify` the data into the next prompt.
