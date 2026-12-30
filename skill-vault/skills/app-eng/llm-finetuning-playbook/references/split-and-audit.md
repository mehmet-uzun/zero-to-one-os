# Train/eval split, contamination report and data-preparation protocol

Applies after raw rows are collected and before the dataset card is written. Method only; no tool or product is assumed.

## Group-aware split

A row-level random split leaks when rows are related. Treat related rows as one indivisible component and split components, not rows.

1. Remove exact duplicates (normalized text hash) before splitting. If every reviewed row must survive, skip this and say so in the card.
2. Union rows into components when they share any of: identical normalized input, trace or conversation ID, a configured group column (customer, document, session, repository), or synthetic-seed lineage (a generated row stays with the seed it came from and with its siblings).
3. Optionally stratify on one categorical column (task label, language, difficulty) so each side covers every category.
4. Assign whole components to train or eval (seeded random, or head/tail when time order matters: use tail for held-out when the model will see future data).
5. Grouping shifts the requested percentage. Record the actual counts, not the intended ones.

## Contamination report (real numbers, honest scope)

Write these counts into the dataset card or a sidecar file:

| Field | Meaning |
|---|---|
| rows per side | train, validation, eval after the split |
| exact duplicates removed | count, or "not removed" |
| input matches | eval rows whose normalized input also appears in train |
| group-key matches | per column (trace, conversation, group, seed) |
| strata coverage | categories present on each side |
| not checked | state plainly: near-duplicate similarity was not measured, unless you ran an embedding check (then give its threshold and hit count) |

`python3 scripts/check_dataset.py --data train.jsonl --eval heldout.jsonl` produces the input and group-key counts. Re-run it at training launch, not only at split time: the files may have changed since.

Rule on matches: report them as warnings and re-split by group. Do not silently delete the matching rows from either side (the percentages and coverage change without anyone noticing). Golden-set IDs are different: they are removed from training and the removal is logged (see [trace-to-training-data.md](trace-to-training-data.md)).

## Preparation protocol

1. **Fix the target first.** Write the task, the output shape and who consumes the rows (SFT, preference, eval). Map every target field to one of: supplied evidence, deterministic derivation from supplied facts under a declared rule, representation change, missing evidence, or a user decision.
2. **Mechanical vs semantic changes.** Mechanical: evidence-preserving restructuring, parsing nested JSON, deterministic derivation by a stated rule; apply with before/after counts. Semantic: rewriting or replacing instructions or system prompts, dropping rows by judgement, relabeling, collapsing rich context into identifiers; each needs a reviewed proposal with real row examples, counts and category coverage effects, and an explicit yes before it applies.
3. **Never invent evidence.** Missing evidence stays missing. Do not insert the expected answer into the input, fabricate tool results or policies, or relabel a sub-task's outputs as end-to-end outputs. Approval does not make an unsupported fact true.
4. **An audit request is not edit authority.** "Check the dataset" yields findings; changes need a separate request.
5. **Audit checks** (each a per-row boolean or null; unknown is never a pass): task alignment (the row fits the stated task), input evidence (the input holds what the answer needs), answer support (the answer follows from evidence held in a column separate from the answer itself), output schema. Compute counts and failing examples in a harness from the per-row results; do not trust counts an agent reports.
6. **Format-valid is not quality-reviewed.** Record both separately. Failed, unknown or stale reviews are warnings the owner may accept; unreadable or technically incompatible data blocks.
7. **No row inflation.** Reach a row target only with newly generated, validated rows with lineage. Never duplicate rows or remap their IDs to hit a number.
8. **Eval rows keep their evidence.** Keep the full prefix (system, prior turns, tool transcripts, schemas) in the input and the final target separate, so the reference can be derived from what the model sees.
