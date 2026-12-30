# Variant ledger and resume state

Keep both files on disk so the loop survives context compaction and can resume.

## `.perf/ledger.md`

```text
# Brief
Operation:        <exact action and completion condition>
Correctness gate: <command>
Metric:           <wall time | p95 | throughput | RSS | cost>
Baseline:         <value> (command, revision, date, samples)
Budget:           max <n> variants, <t> time, <$> spend, <data impact>
Card:             <workload, entry path, clock, memory, verdict rule, behavior owner>

# Variants
Variant      | Hypothesis             | Command                    | Samples        | Aggregate | Correct? | Decision
baseline     | current path           | npm run job                | 121,119,120    | 120 s     | yes      | reference
batch-500    | fewer round trips      | npm run job -- --batch 500 | 43,42,42       | 42 s      | yes      | winner so far
parallel-8   | more workers           | npm run job -- --workers 8 | 31,30,33       | 31 s      | no       | rejected: rate limited, data loss
```

Compare each new variant to the last accepted winner. Add a line for every rejected variant with the reason.

## `.perf/state.json`

```json
{"status": "in_progress", "step": 6, "accepted_winner": "batch-500",
 "completed_steps": [1, 2, 3, 4, 5], "variants_run": 3, "variants_budget": 12,
 "started_at": "<ISO timestamp>", "last_updated": "<ISO timestamp>"}
```

Resume rule: when a session starts and `.perf/state.json` exists with `status` `in_progress`, read it and the ledger, show the current step and the next unrun variant, and ask whether to resume or start fresh (archive the old directory before a fresh start). Each step writes its output file before the next begins; read prior step files instead of relying on memory.

## Recursive or parameter search

- Persist every run to the ledger.
- Compare against the prior accepted winner.
- Keep a holdout input or a replay check.
- Stop when the gain is inside the noise, correctness fails, cost exceeds the budget, or too many variables change at once.

## Promotion gate

A variant becomes the default only when: correctness tests pass; the delta is repeated or explained; rollback is obvious; the change is in source control or a durable runbook; the summary carries exact commands and measurements.
