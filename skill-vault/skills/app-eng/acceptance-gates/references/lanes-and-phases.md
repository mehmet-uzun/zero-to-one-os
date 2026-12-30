# Lanes, evidence lines and multi-session goals

## Lanes

Ceremony scales with blast radius. Score the request on three signals and take the highest tier any signal reaches; state the result in one line.

| Tier | Files touched | New dependency or contract | Design ambiguity |
|---|---|---|---|
| tiny | 1, a few lines | none | none |
| normal | 1 to 5 | maybe a new internal module | one real choice |
| full | many or cross-cutting | new external dependency, public API, or a spec | several open questions |
| bug | any | any | root cause unknown: reproduce first |

| Lane | What runs |
|---|---|
| tiny | Gates inline or in a one-gate `GATES.md`; self-check |
| normal | Ledger, lint, self-check, independent verification of consequential gates |
| full | Per-phase or per-leaf ledgers, parent `--reverify`, branch integration, independent verifier, final audit |
| bug | Reproduction gate that fails first, root cause recorded, fix, regression gate |

Rules:

- Anything touching a security trigger or a public API is at least `normal`, whatever the file count.
- A multi-session goal never downgrades a phase: every phase runs the full lane.
- Do not run any of this on a request that did not need it. Notes, drafts and ordinary edits get no ledger.

## Acceptance criteria and evidence lines

Give each criterion an id (`AC-1`, `AC-2`) and a verification method. A criterion must be falsifiable. Every verification step emits evidence lines tied to those ids:

```text
EVIDENCE AC-3 | PASS | <what was observed> | <artifact path or URL>
```

Traceability closure: every `AC-n` has at least one PASS line. An `AC-n` without one is a gap, not a ship.

For every mutation, observe the result in the artifact itself (re-fetch the URL, read the file, view the screenshot), not in the tool's return value. Post-condition observation is part of the gate.

## Verify and fix loop

```text
retry = 0
loop:
  independent-verifier (fresh context, read only)   -> evidence lines
  PASS            -> stop
  FAIL:escalate   -> stop and escalate
  FAIL:fixable and retry < 2 -> fix in a worker, retry += 1
  otherwise       -> escalate
```

The worker never grades its own work. Pass the verifier paths and criteria, never the worker's summary.

## Escalation template

```text
ESCALATED: <task>
Lane: <lane> | Last gate: <qualified id>
Evidence: <paths>
Open criteria: <ids without a PASS line>
Decision needed: <one question>
```

## Handoff block at close

Tasks, statuses, evidence lines, abandonments and waivers (with who granted each). An exhausted budget is reported as exhausted. The close step refuses while any gate is unmet or any criterion has no PASS line.

## Goals that span sessions

A multi-session goal is a chain of phases, each its own full run, tracked so a cold session can resume.

| File | Role |
|---|---|
| `spec.md` | North-star in one sentence, falsifiable `AC-n`, phases `P0..Pn` each mapped to a subset of criteria, traceability matrix |
| `STATUS.md` | Phase table, current phase, open `AC-n`, **next action** (see `templates/STATUS.md`) |
| `evidence/P<n>/` | Per-phase ledger and evidence lines |
| one gate ledger per phase | Same format as any ledger |

Phase loop: plan the phase against its `AC-n`, build, verify independently (fresh context), integrate with earlier phases (cross-phase regression is the main risk), observe the artifact, update `STATUS.md`.

Resuming cold: read `STATUS.md` ("next action", "open AC-n"), read only the current phase of the spec, run that phase's loop, and never redo a phase marked done unless integration verification caught a regression. Update `STATUS.md` at the end of every phase or it drifts.

North-star check before declaring the goal complete: a fresh-context verifier reads the whole matrix and every phase's evidence, asserts at least one PASS line per `AC-n` with the artifact re-observed, and lists every miss. Any miss keeps the status at "in progress".

Gate every external effect (publish, deploy, push) at a human approval step.
