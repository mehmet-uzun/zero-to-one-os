# Hypothesis tree (many experiments, accumulating lessons)

Use when you expect more than about 30 experiments, ideas compete, and the lessons of one experiment must shape the next. The tree, not the conversation, is the memory; a held-out evaluator decides what enters the final artifact.

## Task tuple

Confirm all four before starting:

- **M0**: the artifact (repo, script, config, prompt), under git, currently running.
- **O**: objective and metric direction.
- **E_dev**: evaluator you may run freely while searching; fast and repeatable.
- **E_test**: a separate held-out evaluator (held-out examples or predeclared independent seeds) used only at the merge gate and never as a search signal. If none exists, build one and tell the user. A larger run on the same examples is not an independent holdout; with no defensible holdout, label every result development-only.

Freeze the evaluator, dataset split and metric before the search, and write the evaluator, split and metric version next to every score. Measure the baseline M0 once, on the fixed gate protocol and before any search, and record its commit and score; the merge gate has nothing to compare against without it. Record the resolved setup from the user's own instructions and ask only about what is missing.

## State file

Keep `.experiments/<name>/tree.md` (or JSONL) with: objective, global insights, one record per node:

```
id | parent | hypothesis (falsifiable claim) | status: pending|running|done|pruned |
dev_score | result (facts) | insight (why it supports, weakens or bounds the claim) | branch_ref
```

Plus a "best artifact" line (branch and E_test score) and a pruned list with reasons (negative constraints).

## Coordinator cycle

1. **Observe**: re-read the state file: insights, frontier, evidence, pruned reasons, best.
2. **Ideate**: pick a parent, propose 2-3 child hypotheses conditioned on the evidence. Depth 1 is a broad direction ("the harness loses answers it already found"), depth 2 a concrete intervention. A half-right result sharpens the hypothesis; it does not end the direction.
3. **Select**: run a leaf because evidence favours it, or because its outcome resolves an ambiguity between siblings; not only because its prior score is high.
4. **Dispatch**: one executor subagent per hypothesis, each in its own worktree from the current best; independent siblings in one message.
5. **Backpropagate**: write the executor's four fields into the node, then abstract the lesson upward (leaf lesson to direction constraint to global insight). Do not copy the leaf text upward verbatim.
6. **Decide**: expand, prune with a reason, or try the merge gate.

Merge gate: run E_test in a fresh worktree on the candidate. Promote it to best only if it beats the current best on E_test. A candidate that wins on dev and loses on test is evidence of exploiting the dev signal: record that as an insight, do not promote it.

A fresh worktree prevents file contamination, not statistical leakage: repeated merge decisions on the same held-out set gradually adapt the search to that set. For the final claim, keep a separate untouched evaluation set that no gate decision has seen, or state plainly that the reported result was selected with repeated gate feedback.

Budget: start with 10-20 cycles; branching 3 per parent; depth 2.

## Executor brief

```
You test ONE hypothesis in an isolated worktree and return structured evidence. Do not change the
hypothesis: if the metric stalls, repair your own code and rerun.
HYPOTHESIS: <claim>
START FROM: <best branch>
INSIGHTS TO ASSUME: <ancestor and sibling insights>
OBJECTIVE AND METRIC: <O, direction>
E_DEV: <command>
Steps: make the minimal change realizing the hypothesis; run E_dev (repeat if noisy); commit on a named branch.
Do not run the held-out evaluator.
Return exactly: dev_score; result (1-3 factual sentences); insight (the reusable lesson: why this supports,
weakens or bounds the hypothesis); branch_ref.
```

## Final report

Best artifact and its E_test score (and the untouched final-set score, or the disclosure that none exists) and delta over M0; the tree as audit trail; how the understanding of the task shifted; and the honest gap between nodes that improved dev and nodes that passed the gate. Leave the best artifact runnable on a named branch and say how to check it out.

## Pitfalls

- Using E_test during search.
- Reporting a gate score as the final result after many gate decisions on the same set, with no untouched final set and no disclosure.
- A baseline taken after the search started, or scores with no evaluator and split version attached.
- Executors that silently change the hypothesis to chase a better number.
- A tree that is only a log: if insights are not propagated, a flat queue does as well.
