# Instruction tuning: optimizing a skill, prompt or instruction file

Treat the body of the instruction file as the trainable parameters of a frozen agent. The routing surface (frontmatter, trigger text, name) is not trained. Use mode D (hypothesis tree, held-out gate) or mode A with the rules below.

## Rules

1. **Freeze the surface**: edits touch the body only. Frontmatter and trigger text stay byte-identical; check with a diff before accepting any candidate.
2. **Separate benchmark from held-out set.** The search uses the benchmark; acceptance also needs a held-out set of at least 5 tasks that the search never saw. A candidate that beats the benchmark and regresses on held-out is refused.
3. **Gate against noise**: score each candidate three times and take the median; accept only if it beats the current best by a margin (start with 0.05 on a 0-1 scale). Without this, noise is accepted as improvement.
4. **No memorization**: reject an edit that contains a benchmark name, a task id or a known answer. Check with a search over the candidate text for those strings before accepting. Principles over examples: "aggregate per gene, not per sample", not the number from one case.
5. **Stamp every run** with the git HEAD and a hash of the artifact so two scores are comparable. Re-baseline after the target model or the harness changes.
6. **Generated benchmarks are drafts.** A benchmark written by a model from the skill text invents success criteria that are generic and weak. Review each task, add the must-haves the skill really requires (section names, length ceilings, citations, tool-use checks), delete the pending-review marker only after that, and only then optimize against it. A thin benchmark trains toward thin quality.
7. **Separate rule accuracy from routing reliability** when a skill is selected automatically: run once with the rule forced into the context (is the rule right?) and once with natural selection (is it invoked?). The gap is the routing problem, which edits to the body cannot fix.
8. **Cost cap**: state a maximum spend or call count before starting; preview with a dry run.

## Bounded edits and staging

Per session allow a small number of add, delete or replace steps (for example 4; see the learning-rate table below). Write results to a staging area (proposed file, diff, report with held-out score before and after), not into the live file. Adopting means copying the proposal over the live file after a backup, as an explicit command the user approved. A rejected edit becomes a negative constraint recorded for the next round ("tried, regressed held-out").

## Textual learning rate (edit budget per round)

The edit budget is the step size of the optimizer: the most add, delete or replace steps one round may apply. Set it before the run and log it per round.

| Schedule | Budget at round r of R (max M, min m) | Use when |
|---|---|---|
| constant | M | short runs, 1-3 rounds |
| linear | max(m, round(M + (m - M) * r / R)) | longer runs: coarse fixes first, then small corrections |
| cosine | max(m, round(m + 0.5 * (M - m) * (1 + cos(pi * r / R)))) | same, decays slowly at first and fast at the end |

With R = 1 every schedule gives M. Start with M = 4 and m = 1. When the optimizer proposes more edits than the budget, keep its top-ranked edits (ask it to order them by expected impact) and log how many were dropped as "over budget"; truncation without ranking is the fallback. More edits per round makes each gate decision coarser: one bad edit sinks the good ones with it.

## Rejected-edit buffer

A rejected candidate is information. Keep a buffer for the whole run and give it to the optimizer every round, in this shape:

```
### Round 2 - REJECT (train 3/8 failed)
  - "summary skipped the risk owner" (x2, tasks: t03, t07)
  Rejected edits (holdout 0.71 -> 0.68, regressed: h02):
    1. [replace] anchor="Write the summary" -> "Write the summary first, in one paragraph"
    2. [add] "- Always list five risks."
```

Rules: record the round, the decision, the failure patterns on the train split with task ids, and for a rejection the exact edits with the score before and after and which held-out tasks regressed. Tell the optimizer to avoid repeating or rephrasing a rejected edit unless it states why the context changed. Keep unmatched edits (anchor not found, duplicate, protected, leak) in a separate list: they never reached the gate, so they are bookkeeping, not negative evidence. Held-out task text never enters the buffer; ids and scores only.

## Gate: strict held-out gain and no per-task regression

Score the candidate on the held-out split that was kept out of the optimizer prompt (an agent with file tools could still open it; keep the split outside the optimizer's working folder and tell it not to read it). Accept only when all hold:

1. the held-out mean is strictly above the current one (equal is a reject; add a margin when the judge is noisy);
2. no single held-out task scores lower than under the current version (tolerance 0 by default); a missing or failed score counts as a regression, so the gate fails closed;
3. the held-out tasks are disjoint from the tasks the edits were derived from; if they overlap, the run may stage the edits but marks them unverified and never certifies them.

Report the paired bootstrap interval on the delta and the exact McNemar test on binarized outcomes next to the decision (llm-eval-harness `check_gate.py --score-field score --require-gain --no-item-regression` and `paired_bootstrap.py --field score --pass-at 1.0`). With small held-out sets McNemar is rarely significant; say "not established" rather than claim a win. After the last round, re-score the best candidate fresh against the original version and repeat the gate: a tentative accept that does not survive the fresh replay is rolled back.

## Epoch-end slow update (consolidation)

Round-level edits are local. At the end of the run, one slow update looks across all rounds:

1. Compare the original and the current version on the same train tasks and group them: improved, regressed, persistent failure, stable success. Held-out tasks contribute counts only, never text.
2. Ask the optimizer for (a) a short guidance block (2-6 bullets, general, addressed to the agent that follows the skill) and (b) consolidation edits within the normal budget: merge accepted lines that say the same thing, delete rules that became redundant, simplify wording. Longer is not better.
3. Write the guidance only into the protected block at the end of the body: `<!-- SLOW_UPDATE_START -->` ... `<!-- SLOW_UPDATE_END -->`. Round-level edits may never touch this block; only the slow update rewrites it, and it keeps exactly one block. If guidance existed, the optimizer refines it (what helped stays, what backfired goes).
4. Gate the slow-updated candidate like any other. If it fails, keep the version from before the slow update.

`scripts/skill_opt.py` applies edits deterministically (anchors, budget, protected block, leak check against the eval set, frozen frontmatter) and writes the block with `--slow-block` (or `slow_block` in the edits JSON), leak-checked like an edit; `--edits-sha256` refuses an edits file that is not the JSON the caller sent, and files keep their BOM and CRLF endings byte for byte. `tests/test_skill_opt.py` covers it. The whole loop runs as the `z2o-os:skill-optimize` workflow.

## Handoff backend: model calls without headless CLI

When a loop needs model calls (solve, judge, reflect) but must not spawn `claude -p` or use an API key, turn every call into a prompt file answered by fresh-context subagents:

1. The deterministic driver records each needed call as a pending prompt keyed by a hash of its full text and stops: it writes `PROMPTS.md` (human-readable, each prompt between `----- BEGIN PROMPT <id> -----` and `----- END PROMPT <id> -----` lines, since prompts may contain fences) and `pending.json` (`{"format": "...handoff.v1", "pending": [{"id", "answer_file", "max_tokens", "prompt"}]}`) with secrets redacted.
2. The session answers each prompt in a FRESH context (one subagent per prompt, no conversation history, never the other prompts) and writes only the raw answer text to `answers/<id>.md`. A solver or judge that saw the optimization context would contaminate the held-out gate.
3. The driver re-runs from the start. Deterministic stages regenerate identical prompts, so `answers/` acts as a call cache; the run advances to the next model-dependent stage or finishes.
4. A prompt built from a still-unanswered result (it contains the pending placeholder) stops the run immediately, so placeholder text never reaches a score, an edit or the staging area.

A Workflow script is the same contract with the files replaced by `agent()` calls: every solver, judge and optimizer call is a fresh subagent and the script holds the state.

## Scheduling

An unattended nightly run writes a real scheduler entry. Ask the user in chat first, state what will be scheduled (project, time, backend), and only then pass the tool's explicit confirmation flag. Never edit the live instruction file directly from a scheduled run. Prefer a free, deterministic dry-run backend to check the plumbing before spending on a real model.

## Steps

1. Freeze the surface and snapshot the file (copy to a backup path).
2. Build or review the benchmark and the held-out set; lock them like an evaluator.
3. Baseline both sets, three runs each, record medians.
4. Run the loop (A or D). Every accepted candidate passes rules 1-4.
5. Stage the best candidate with report and diff; stop. Ask for adoption.

## Verification

Held-out score before and after, benchmark score before and after, the frontmatter diff (empty), the memorization check (empty), cost spent versus cap. Per round: the edit budget used, the per-task held-out deltas (no regressed task in an accepted round), the rejected-edit buffer and the unmatched-edit list.

## Pitfalls

- Optimizing against a benchmark you wrote from the same text you are editing.
- Accepting an edit that only adds more rules: longer is not better; deleting a rule with equal score is a win.
- Editing a bundled or shared skill in place: copy it to your own directory and iterate there.
