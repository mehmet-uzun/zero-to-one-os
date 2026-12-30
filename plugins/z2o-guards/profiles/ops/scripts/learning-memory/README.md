# learning-memory: tiered memory store for learning-signal-hooks

Stdlib-only, no LLM, no network. Promotion is earned by recurrence across sessions and days; nothing reaches an instruction file without `/promote` (G3).

| Tier | Holds | Injected | Source |
|---|---|---|---|
| L0 | raw transcripts | never | already on disk |
| L1 | candidate atoms | on relevance at prompt time (opt-in) | `session_end.py` extraction |
| L2 | one project's context | every session start | L1 after the gate |
| L3 | cross-project rules | every session start | L2 held in 2+ projects, 30+ days, uncontested |

Gates: L1 to L2 needs 3 distinct sessions over 2+ calendar days (a user-stated claim needs 2 sessions, still 2 days; a verified claim needs 1). Atoms altered by redaction and atoms with an open contradiction never promote on evidence alone.

Store: one per user, `${LEARNING_MEMORY_DIR}` else `${CLAUDE_PLUGIN_DATA}/learning-memory` else `~/.local/state/learning-memory`. Files: `atoms.jsonl`, `staged/promotions.json`, `errors.log`, `adopted.log`. Extraction reads only text the user typed; tool results, injected turns and assistant prose are skipped.

## Switches

`LEARNING_MEMORY_SESSIONSTART=0` and `LEARNING_MEMORY_SESSIONEND=0` turn the hooks off. The prompt-time recall hook is off by default; enable it with `LEARNING_MEMORY_RECALL=1` after measuring it. Every hook fails open and never blocks.

## Commands (run from this directory)

```bash
python3 memory_inspect.py --tier L1        # what is stored and what blocks the next hop
python3 memory_inspect.py --why "<claim>"  # sessions, days, back-pointer, quoted source line
python3 memory_inspect.py --contested      # open contradictions, both directions
python3 memory_promote.py --stage          # dry run; --stage writes proposals to staged/
python3 memory_extract.py --sample         # extraction demo
```

## Procedures (performed by the model with the user, one item at a time)

- **status**: run `--tier L3`, `--tier L2`, `--tier L1`, read `staged/promotions.json` and the last 7 days of `errors.log` (dropped writes are logged there; surface any entry). Read-only.
- **why**: run `--why`. If resolution is `ambiguous`, say so and print no source line; a wrong citation is worse than none.
- **contested**: show both claims with dates and sources side by side and ask which governs. Do not pick or merge.
- **adopt**: refresh with `--stage`; walk staged atoms one at a time with claim, evidence and target file; refuse any atom with `redacted: true` or an unresolved citation; hand each accepted atom to the lesson queue with `/lesson` (Pending Review) and log it in `adopted.log`. Never batch-accept and never write an instruction file here: promotion is `/promote` (G3). The `learning-review` command may reuse this list as promotion candidates.
- **forget**: show what will be removed and whether it was adopted; on confirmation remove it from `atoms.jsonl` (a lesson candidate it produced stays in the queue for `/promote` to decide). Forgetting is not a permanent veto: the marker can fire again; correct the underlying fact to stop it.
- Do not lower a gate to make one claim pass.

Self-test: `python3 ../learning-signal-hooks.py --self-test` (signals and ledger), `python3 memory_extract.py --sample`, `python3 memory_promote.py --sample`.
