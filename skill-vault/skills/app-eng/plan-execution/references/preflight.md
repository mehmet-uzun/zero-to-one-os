# Pre-flight scan

Run once before Task 1, after reading the plan and spec. Write the output to the ledger as a table, not a verdict. "The scan is clean" without rows is not a scan you ran.

## 1. Size tier (ceremony scales with blast radius)

Score the plan on three signals and take the highest tier any signal reaches. State the tier in one line so the user can override.

| Tier | Files touched | New dependency or contract | Design ambiguity | Ceremony |
|---|---|---|---|---|
| trivial | 1, a few lines | none | none | inline mode, one final review |
| small | 1 file or function | none | clear once the code is read | inline or batched dispatch |
| standard | 2-5 files | maybe a new internal module | one real choice | subagent mode, task reviews |
| large | many or cross-cutting | new external dependency, public API, or a spec document | several open questions | subagent mode, deep tier for the final review and a dimension review round |

Never lower the tier when the plan touches authentication or authorization, user input handling, database queries, file paths, external API calls, cryptography or secrets, or a public API or contract: that is at least standard, and a security dimension reviewer joins the final review.

## 2. Interface and consistency table

- One row for every pair of tasks that share a file or an interface: the two tasks, what one produces against what the other consumes, what you found (names, signatures, types, formats, ordering).
- One row for every task: does its own text agree with itself (the tests it specifies against the code it specifies; the files it creates against the files it later touches).
- Tasks that share nothing get no row. A plan whose tasks share nothing gets the single line `Pre-flight: no shared interfaces`.
- Also scan for tasks that contradict each other or the plan's global constraints, and for anything the plan mandates that the review rubric treats as a defect (a test that asserts nothing, a duplicated logic block).

Rule on every conflict before Task 1, against the plan text that mandates it, spec as the binding authority. Record each ruling beside its row. If the scan is clean, proceed without comment. The review loop stays the net for conflicts that only appear during implementation.

## 3. Data model and migration rule

- Data model design and migration implementation are separate tasks. A migration task is not done without a rollback step (the down migration or a documented restore) that was run once against a scratch database or fixture.
- A migration against shared or production data is an irreversible operation: it is one of the four stop conditions. Prepare it; do not run it.

## 4. Stage outputs go to files

Every stage output (design notes, interface decisions, test reports) is written to a file in the plan workspace, and the next stage reads that file. Do not carry stage results in conversation memory; it does not survive compaction.
