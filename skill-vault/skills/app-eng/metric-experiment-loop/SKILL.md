---
name: metric-experiment-loop
description: "Use to improve a target against a measurable metric (runtime, size, memory, pass rate, rubric score) through experiments that are kept or reverted, or to race several approaches in worktrees and rank them. TR: metrikle optimize et, deney döngüsü, yaklaşımları yarıştır, rubrik puanı."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Metric experiment loop

Improve one artifact by running many small, measured experiments against a fixed evaluator: keep what improves the metric, revert what does not, and stop at a hard cap. The same discipline covers racing N approaches in separate worktrees and scoring text or prompts with a rubric judge.

## When to use

- A target (code path, config, build, prompt, document, skill text) has a number you can compute by command: milliseconds, bytes, peak memory, test pass rate, coverage, rubric score.
- You can afford many evaluations (each cheap enough, within the budget you set) and the change space is open: several plausible ideas, no known single fix.
- You want N different approaches tried in isolation and ranked, with the winner merged only after the user agrees.

## When not to use

- One known fix, or no metric: do the work directly. Loops on unmeasurable goals produce noise.
- You do not yet know what is slow or why: diagnose first (the perf-investigator recipe), then loop on the proven bottleneck.
- Deciding whether a loop is worth building, what it may touch and when it stops: agent-loop-design. Writing the Workflow script that runs a long loop: workflow-script-authoring.
- The evaluator itself is untrusted or can be gamed by the agent editing it and cannot be locked: fix that first.

## Pick a mode

| Mode | Use when | Cost shape | Details |
|---|---|---|---|
| A. Sequential greedy | one target file, cheap evaluator, ideas come one at a time | N evaluations | this file |
| B. Race | approaches differ structurally, or you want diversity before refining | N agents x iterations | `references/race-mode.md` |
| C. Rubric judge | quality is judged by a rubric, not computed (copy, prompts, designs) | generator + judge calls per round | `references/rubric-judge-mode.md` |
| D. Hypothesis tree | dozens of experiments, lessons must accumulate, overfitting to the dev signal is a risk | A plus a tree and a held-out gate | `references/hypothesis-tree.md` |
| E. Instruction tuning | the target is a skill, prompt or instruction file | D with a frozen frontmatter, a benchmark and a held-out no-regression gate; run end to end with the `z2o-os:skill-optimize` workflow | `references/instruction-tuning.md` |

Default to A. Move to B when the first five runs show no improvement and the ideas need a different starting point; to D when you expect more than about 30 runs.

## Setup (all modes)

1. **Fix the contract** in one block before editing anything: target file(s), evaluator command, metric name, direction (lower or higher is better), time budget per evaluation, noise margin (`min_delta`), iteration cap, spending cap if the evaluator calls a paid API. If direction or metric is unclear, ask. Verify: you can state the contract in five lines.
2. **Isolate**: a dedicated branch or a worktree (`git worktree add ../exp-<name> -b exp/<name>`), clean tree, target under version control. Verify: `git status --porcelain` is empty.
3. **Lock the evaluator**: the evaluator script, its data, tests and constants are read-only for the agent; only the target list is editable; no new dependencies. Verify: `experiment.py init --lock <evaluator files>` records their hashes and every run re-checks them.
4. **Dry-run the evaluator** on the untouched tree and read its output. Verify: it prints `<metric>: <number>` and finishes inside the time budget; run it twice and compare to learn the noise (set `min_delta` above it).
5. **Record the baseline** as run 0. Verify: `results.tsv` has a `baseline` row. Never compare to a number from memory.
6. **Write `program.md`** in the experiment directory: goal, what may not change, current strategy. Keep results and logs out of git (`.experiments/` is excluded by `init`).

## Requirements

`git` and `python3` (standard library only). Optional: a local agent CLI for LLM-judge evaluators, which can spend money (state the cap in the contract). No external service is required.

## Mode A: sequential greedy loop

State and rules are enforced by `scripts/experiment.py`; you supply the ideas.

```bash
S=<path to this skill>/scripts
python3 $S/experiment.py init --name api-speed --target src/search.py \
  --eval "python3 $S/eval_speed.py --cmd 'python3 bench.py'" --metric p50_ms --direction lower \
  --timeout 120 --max-iterations 30 --min-delta 0.5 --lock $S/eval_speed.py --lock bench.py
python3 $S/experiment.py baseline --name api-speed
# per iteration: ONE edit to a target file, then
python3 $S/experiment.py run --name api-speed --description "memoize tokenizer"
python3 $S/experiment.py status --name api-speed
```

Per iteration:

1. Read `results.tsv` and `program.md`: what kept, what was discarded, what crashed, whether the metric is plateauing.
2. Choose the next idea from the ladder below. One change, one variable.
3. Edit only the target files. Then `run`. The script evaluates, then either commits the change (`KEEP`) or restores the target files (`DISCARD`, `CRASH`). It refuses to run when the evaluator or a locked file changed, when files outside the target list changed, when the iteration cap is reached, or after consecutive crashes.
4. Equal metric with fewer lines is kept (simplicity criterion); a small gain bought with an ugly hack is not: discard it yourself and log why.
5. Timeout counts as crash. A trivial crash (typo, missing import) is fixed and re-run as the same experiment; a broken idea is logged and abandoned.
6. Every 10th run, rewrite the strategy notes in `program.md`: what consistently helps, what never does, new hypotheses.

### Strategy ladder

| Runs so far | Strategy | Risk |
|---|---|---|
| 1-5 | low-hanging fruit: obvious inefficiencies, redundant work, cheap flags | low |
| 6-15 | one parameter at a time, systematic sweep | medium |
| 16-30 | structural: algorithm or data-structure swap, architecture shift | high |
| 30+ | radical: a different approach altogether | very high |

No improvement in 20 runs: stop, rewrite the strategy, or switch to race mode. Search-policy variants (draft, improve, debug, analyze, crossover) are in `references/search-policies.md`.

### Hard rules

- The agent never edits the evaluator, its inputs or the contract. If it notices itself wanting to, it stops and tells the user.
- Every change is measured; no unmeasured commits.
- Nothing is pushed anywhere. All work stays on the experiment branch or worktree.
- Stop at the cap even if the metric is still improving; report and let the user extend it.
- Run the commands in a sandbox where the agent can write only the target files and the experiment directory. Do not grant blanket permissions to make the loop "run forever". Never allow force-push, `reset --hard`, bulk deletion or network access from experiment code unless the evaluator needs it and the user approved it.

## Mode B and C in short

- **Race**: write a dispatch for each of N agents with a different strategy, start them in one message in separate worktrees, forbid reading each other's results, rank with `scripts/rank_race.py` (metric, judge or hybrid; ties go to the smaller diff), merge the winner with `--no-ff` only after the user confirms, tag and archive the losers. Take a baseline before the race. Read `references/race-mode.md`.
- **Rubric judge**: planner, generator and judge are separate agents (use the independent-verifier recipe for the judge); the judge only scores and never fixes; stop at the threshold or after 2-3 rounds without improvement. Read `references/rubric-judge-mode.md`.

## Verification

The loop is finished when you can show, from files and not from memory:

- `experiment.py status` output with baseline, best, kept/discarded/crashed counts and the percentage change;
- the evaluator re-run on the final tree (`git status` clean, branch checked out) giving the reported best value;
- `git log --oneline` on the experiment branch listing the kept experiments;
- for a race: the ranked table plus the archived tags; for instruction tuning: the held-out score before and after.
- A held-out or second check (different seed, split or larger input) when the metric can be overfit; say "not verified" otherwise.

## Pitfalls

- Optimizing noise: set `min_delta` above the measured run-to-run variation, or use the median of several runs inside the evaluator.
- A metric that can be satisfied without improving the thing (deleting tests raises pass rate, caching a benchmark input): name the loophole in `program.md` and lock the tests and inputs.
- Several changes in one experiment: you cannot tell which one worked.
- Letting the generator grade its own output in rubric mode.
- Stale baseline after an unrelated merge: re-baseline.
- Unbounded loops and unbounded spend: always a cap on iterations, on time and on cost.
- Treating a kept change as proven: confirm it on the final tree and on a second input.

## References

- `references/race-mode.md`: dispatch templates by task type, board layout, ranking, merge and archive.
- `references/rubric-judge-mode.md`: planner/generator/judge loop, rubric template, stop rules, when to simplify the harness.
- `references/hypothesis-tree.md`: hypothesis tree, executor brief, held-out merge gate.
- `references/instruction-tuning.md`: optimizing skills and prompts safely, benchmark rules, staging and adoption, edit budget schedules, rejected-edit buffer, no-regression gate, slow update, handoff backend.
- `scripts/skill_opt.py`: deterministic split, edit application, diff and verify for instruction tuning (`python3 -m unittest discover -s tests`).
- `references/search-policies.md`: operator prompts, greedy policy parameters, alternatives, decision ledger.
- `references/evaluators.md`: bundled evaluators, the evaluator contract, LLM-judge evaluators.
- `tests/test_experiment.py`: end-to-end test of `scripts/experiment.py` (`python3 tests/test_experiment.py`).
