# Race mode: N approaches in parallel worktrees

Use when the approaches differ structurally or you want diversity before refining one of them. The coordinator is the main session; the competitors are subagents that cannot see each other.

## Setup

1. Contract as in the main file (target, evaluator, metric, direction, caps). Run the evaluator once on the base and record the **baseline**. Without a baseline a race can only say "A beat B", not "A beat the original".
2. Branch names: `race/<session>/agent-<i>`. One worktree per agent, created by the harness (`isolation: worktree` on the Agent call) or by hand: `git worktree add ../race-<i> -b race/<session>/agent-<i> <base>`.
3. Pick N different strategies (overlapping strategies waste agents). Typical N: 3. Examples below.
4. Keep a plain, append-only coordination folder outside the worktrees (for example `.race/<session>/dispatch/`, `progress/`, `results/`, one file per post, never edited after writing). Agents write only their own result file; they do not read other agents' files.

## Dispatch (all agents in one message)

Start every competitor in a single message so they run in parallel. Each prompt contains the task, the one strategy, the evaluator command, the metric and baseline, the iteration cap, and these constraints:

```
You are agent-{i} of {N}. Strategy: {strategy}.
Target: {task}. Evaluator: {eval_cmd}. Metric: {metric} ({direction} is better). Baseline: {baseline}.
Loop (at most {iters} times): make ONE focused change; run the evaluator; if the metric improved,
commit it ("improvement: <what>"); if not, discard the change; leave the tree in a working state.
Write your final summary to {results_dir}/agent-{i}.md: best metric, approach, files changed, confidence.
Constraints: do not read or modify other agents' work or results; do not edit the evaluator or its
inputs; no new dependencies; no network access; no push; no force-reset; stay inside your worktree.
```

Templates by task type (change only the loop body):

| Template | Loop body | Use for |
|---|---|---|
| optimizer | edit, evaluate, keep or discard | latency, size, memory, quality scores |
| refactorer | restructure, run tests, keep only green changes; public API unchanged | code quality, debt |
| test-writer | find an uncovered path, write a meaningful test, measure coverage, keep if it rose; no trivially passing assertions | coverage gaps |
| bug-fixer | reproduce, diagnose, minimal fix with a test that would have caught it, verify; up to 5 hypotheses | bugs with several plausible causes |

Example strategies (latency): caching and memoization; algorithm and data structure; I/O batching and concurrency. Copy example (judge mode): benefit-led; social proof first; urgency framing.

## Coordinator tool limits

Give the coordinator an allow list of the commands it needs (`git worktree`, `git branch`, `git log`, `git diff`, `git status`, `git merge`, `git tag`, the ranking script) and deny: force-push, `reset --hard`, bulk deletion (`rm -rf`), network fetchers (`curl`, `wget`). The coordinator observes and evaluates; it never edits a competitor's worktree.

## Evaluate

Wait until every agent has returned. No partial evaluation.

| Mode | When | How |
|---|---|---|
| Metric | evaluator exists | `python3 scripts/rank_race.py --base <base> --branch race/<session>/agent-1 --branch ... --eval "<cmd>" --metric <m> --direction <d> --epsilon <e>` |
| Judge | no computable metric | read `git diff base...branch` per agent; rank by correctness, then simplicity (fewer lines), then quality; for blind judging use an independent-verifier subagent that never sees agent names |
| Hybrid | both | metric first; judge only the results within 10% of the leader |

Output a ranked table: rank, agent, metric, delta versus baseline, one-line summary. Ties within `epsilon` go to the smaller diff.

## Merge and archive

1. Show the table and the winner to the user and ask for confirmation. Never auto-merge.
2. On a yes: `git merge --no-ff <winner-branch>`.
3. Archive each loser: `git tag race/archive/<session>/agent-<i> <loser-branch>`, then delete the branch ref (commits stay reachable through the tag).
4. Remove worktrees (`git worktree remove`), write a merge summary to the coordination folder.
5. If every agent failed or none beat the baseline: record a failure summary, archive the session, and suggest different constraints or strategies. Do not restart on your own; ask first.

## Frontier analysis (optional)

For a session with several rounds, list branch tips with no children (`git branch --contains`, or `git log --graph --oneline --all`). Tips are the candidate approaches still alive; continue from the best tip rather than from the base.

## Pitfalls

- Letting agents read each other's results: diversity collapses.
- Racing without a baseline or without a locked evaluator: a winner may only be the one that edited the evaluator.
- More agents than strategies.
- Leaving worktrees behind: run `git worktree list` at the end.
