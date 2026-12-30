# Trace to training data

Convert graded evaluation traces and production logs into SFT rows and preference pairs. Assumes an eval already graded the traces: each row has a `task_id`, a `verdict` and, when scalar scoring exists, a `reward`.

```json
{"task_id": "t-042", "trace_id": "t-042-a3", "messages": [{"role": "user", "content": "..."}, {"role": "assistant", "content": "..."}],
 "verdict": "pass", "reward": 0.91, "grader": "exact_match"}
```

Output rows match the formats in [dataset-curation.md](dataset-curation.md) exactly, so no reshaping step follows. Conversion is mechanical; curation is the work: which traces clear the bar, which pairs are informative, which rows must never enter training. A conversion that requires re-judging a trace means the harness lacks a grader: route it back, do not hand-label to unblock.

## SFT from traces

- Keep the top-reward fraction of passing trajectories, not every pass: a barely passing trace is a weaker signal.
- Expert-corrected failures become gold SFT rows directly: a human validated them, so no reward threshold applies.
- For multi-step traces, mask the loss on bad steps and keep the good ones instead of discarding the whole trajectory (a modest but real gain reported over trajectory discard).

## Preference pairs from traces

- Pair passing versus failing trajectories of the same task, never best and worst across different tasks (cross-task pairs teach task preference, not response preference).
- Rejected member at mean minus 2 sigma of that task's reward distribution, not the minimum ([preference-optimization.md](preference-optimization.md)).
- Judge-scored delta selection: build the full candidate pool, then keep the highest chosen-minus-rejected delta subset; do not cap generation up front.

## Recipes

```python
# 1. graded trace -> SFT row: keep only messages (task_id and trace_id go to the dataset card provenance)
row = {"messages": trace["messages"]}

# 2. pair selection
def select_pair(trajs):
    if len(trajs) < 2:
        raise ValueError("need at least 2 trajectories")
    chosen = max(trajs, key=lambda t: t["reward"])
    rewards = [t["reward"] for t in trajs]; mu = sum(rewards) / len(rewards)
    sigma = (sum((r - mu) ** 2 for r in rewards) / len(rewards)) ** 0.5
    rejected = min((t for t in trajs if t is not chosen), key=lambda t: abs(t["reward"] - (mu - 2 * sigma)))
    return chosen, rejected

# 3. correction -> SFT row: the corrected content replaces the failing assistant turn; the failing content never enters
# 4. rejection sampling (small fixed batches only; cap n, large budgets need a dedicated rollout pipeline with cost controls)
MAX_CANDIDATES = 32
def rejection_sample(prompt, policy, grader, n=8, keep_fraction=0.25):
    if n > MAX_CANDIDATES: raise ValueError("n exceeds MAX_CANDIDATES")
    graded = sorted(((c, grader.score(prompt, c)) for c in (policy.generate(prompt) for _ in range(n))), key=lambda p: p[1], reverse=True)
    return [{"messages": [{"role": "user", "content": prompt}, {"role": "assistant", "content": c}]} for c, _ in graded[:max(1, int(len(graded) * keep_fraction))]]
```

`scripts/check_dataset.py --goldens eval/goldens.jsonl` performs the holdout check below.

## Hygiene

- **Secrets and personal data**: production logs carry credentials, tokens and customer data. Scan every SFT and DPO row, redact matches, and drop (fail closed) any row that still holds sensitive fields after redaction. Never commit secrets.
- **Goldens never leak**: hold every golden ID out of every converted set. Run the holdout filter before stripping `task_id` (afterwards there is nothing to match). Log the dropped rows; a large dropped count means collection is resampling goldens instead of production traffic.
- **Dedup against existing training data**, not only within the new batch.
- **Provenance**: every row traces to a source run ID and trace ID; a row with no traceable source does not merge.
