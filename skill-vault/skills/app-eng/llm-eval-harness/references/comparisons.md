# Comparing models, agents and benchmarks

## Search before building

An established benchmark buys ground truth nobody in the room cooked. Build a custom eval the moment the public one rewards a proxy your system does not target, reusing its plumbing. Score each candidate benchmark before adopting it:

| Question | Red flag |
|---|---|
| What does it reward? | A proxy unrelated to the promise in the preregistration |
| Contamination? | Items likely present in training data of the models compared |
| Label-error ceiling? | Known label noise larger than the deltas you care about |
| Does it exercise this mechanism? | Tests a capability your change does not touch |
| Maintained? | Frozen with known bugs, or replaced by a successor |

## Model selection

1. Requirements first: success criteria as numbers, budget per request or per month, latency targets (P50, P95), throughput, compliance constraints (data residency, personal data), the shortlist and the exclusions.
2. Think of models as tiers (budget, balanced, flagship, open-weight) and confirm current IDs, prices and limits from each provider's live documentation before testing; lineups change every few months.
3. Show access status with a dry run before spending: which providers are authenticated and which would be skipped. Stop if none is.
4. A paid judge is opt-in, never added automatically; show its cost per run.
5. Run the same harness on every candidate, with repeats for variance, and build a cost versus quality Pareto view; include an open-weight option when privacy or on-premise needs exist.
6. Save each result as a dated JSON baseline so provider-side model updates show up as drift later.
7. Report with intervals and effect sizes, the selected model, a confidence level, and the limits of the test.

Re-evaluate when quality drops 5 points or more, when a provider announces or ships a model version change, or when the input distribution shifts.

## Agent head-to-head

- Tasks: 3-5 that represent the real workload, each defined declaratively (prompt, files, judge).
- Pin the commit in each task so results are reproducible across days.
- Isolate every run in its own git worktree (or container) from the pinned commit.
- At least one deterministic judge per task (tests, build, grep); model judges add noise.
- At least 3 runs per agent per task; report pass rate, cost, wall-clock time and consistency (passes across repeats).

```
Task: add-retry-logic (3 runs each)
| Agent   | Pass rate | Cost  | Time | Consistency |
|---------|-----------|-------|------|-------------|
| agent-a | 3/3       | $0.12 | 45s  | 100%        |
| agent-b | 2/3       | $0.08 | 38s  | 67%         |
```

- Version the task definitions as test fixtures. Track cost next to pass rate: a slightly better agent at ten times the cost may be the wrong choice.

## Standard academic benchmarks with a public harness

When your numbers differ from published ones, check in this order:

1. Few-shot count (many papers use 5-shot).
2. Exact task name and version in the harness.
3. Model and tokenizer match; chat template or instruction format for instruction-tuned models.
4. For code: samples per problem and temperature (pass@k estimates need many samples).
5. Generation length limits that truncate answers.

During training, evaluate checkpoints on fast subsets (minutes, zero-shot) and keep full suites for release candidates; plot the curve per checkpoint rather than trusting single points.

## Cross-model behaviour of agents and skills

Before trusting "model A beats model B" on an agent task, confirm both arms ran the same tools, prompt and fixture; read a sample of transcripts from each arm; and check that the panel or provider calls were real (non-empty, distinct endpoints, non-identical outputs).

## Rule ablation: does this guardrail do anything?

To test whether one rule in a system prompt matters, run the same frozen conversation contexts with two prompt variants: the current template and the same template with that rule removed (the baseline "before the rule"). Hold everything else constant, including any helper that formats context.

1. Build both variants from the one source template by removing the rule programmatically. If the expected rule line is not found after a template rewrite, fail loudly so the eval is revisited instead of silently testing nothing.
2. Use scenarios that reproduce the original failure (a real transcript where the bad behavior occurred), plus control scenarios where the rule must not fire.
3. Compute the verdict deterministically when the decision is binary (did the director end the session, did the agent call the tool). No judge for a yes/no.
4. Sample each scenario several times per variant (non-zero temperature) and report the rate per variant over non-errored samples only; count errored samples separately ([run-integrity.md](run-integrity.md)).
5. Read it as a paired comparison: the rule is earning its place only if the rate moves in the intended direction against the control scenarios without moving the controls the wrong way.

Cost: this makes paid model calls; estimate samples x scenarios x variants x tokens first and get approval.

## Replaying recorded production calls against candidate models

Model comparison without rerunning the application: take stored model-call records (prompt, tools, recorded completion), replay only the model call with each candidate model, and compare against the recorded completion as the baseline. The application code and tools do not run, so tool results come from the record.

- Limit the candidate list (five is a workable ceiling); pull the dataset once and reuse it for every model, never re-fetch per model.
- Exit non-zero when any candidate regresses against the recorded outputs, and a different code on timeout, so CI can tell them apart.
- Recorded outputs are the baseline, not ground truth: pair them with the buckets and graders from the main harness, and keep the same judge for every candidate.
- Move the provider and model out of code: a model id and base URL come from configuration or environment, never as a literal in application code, so a candidate swap is a config change. If application code still hardcodes a provider, change the call sites by a reviewed, deterministic code transformation (a codemod that reports every call site it could not translate) or by hand, not by asking a model to rewrite them.
- Safety: do not adopt a tool that rewrites source files and `.env` files in place and reroutes all prompt traffic to a third-party gateway. The prompts and tool results are your data; sending them to a new host is a data-egress decision for the owner. Safe alternative: copy the repository, apply the change on a branch, review the diff, point only a sandbox environment at the gateway with a test key, and replay only records that are cleared to leave the machine (redacted or synthetic).

