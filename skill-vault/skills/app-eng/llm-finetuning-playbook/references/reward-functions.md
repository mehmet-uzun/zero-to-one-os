# GRPO reward functions

Runnable implementations: `scripts/reward_functions.py` (standard library; `jsonschema` optional for schema grading). Every function accepts `completions` plus dataset columns as keyword arguments and returns a list of floats the same length as `completions`.

Inspection rule first: run each function on 50 to 100 sampled model outputs and read the results before a training run ([grpo-rlvr.md](grpo-rlvr.md)). A reward that looks right in isolation can still disagree with human judgment on real outputs.

| Function | Use | Notes |
|---|---|---|
| `format_reward` | gate: reasoning block then answer block | not the correctness signal; a well-formed wrong answer still fails correctness |
| `incremental_format_reward` | partial credit per tag, penalty for trailing text | helps when the model never fully satisfies the strict format at first |
| `correctness_reward` | exact match of the answer block to a ground-truth column | weight highest (about 2.0) |
| `schema_reward` | JSON that validates against a schema, for structured output and tool calls | one schema for all, or a list per example |
| `test_execution_reward` | generated code passes held-out tests | requires a sandbox factory, see below |
| `with_length_penalty` | wraps any reward to discourage padding | capped so it never turns a correct reward negative |
| `make_rubric_judge_reward` | binary judge for crisp but non-code-checkable rubrics | judge must be calibrated and from a different family |

Compose 3 to 5 signals; order matters less than diversity. Test each in isolation, add one at a time, and use partial credit before strictness.

```python
from reward_functions import format_reward, incremental_format_reward, correctness_reward
reward_funcs = [incremental_format_reward, format_reward, correctness_reward]
```

Conversational datasets pass each completion as a list of role/content messages; wrap with `as_text_completions(fn)`.

## Code execution is dangerous

`test_execution_reward` executes model-generated code, and a GRPO run will push adversarial completions through it by design. It never runs anything on the host: without a `sandbox_cmd_factory` every completion scores 0.0. Supply a network-disabled, memory and CPU capped container (or gVisor, firejail or a dedicated CI sandbox) with the candidate directory mounted read-only and no secrets in its environment: no model-hub tokens, tracker keys, cloud credentials or SSH keys. The timeout only keeps the training loop alive; it is not a security boundary. Never run this on a training host that holds credentials.

## Rubric-as-reward judge

For tasks where correctness is not code-checkable but the pass line is crisp ("did the response follow the format and stay on topic"), not "is this a good essay". Binary pass or fail, never a Likert score. Calibration against human labels is a hard prerequisite (train, dev and sealed test splits, true positive and true negative rates reported, judge pinned to a fixed snapshot); the workflow is in `llm-eval-harness`. Do not skip it because the rubric looks obviously right.

## Reward design rules

- Scale by importance: correctness over format over length over style.
- Partial credit beats cliff edges; a reward that is zero for every sample gives no gradient.
- Watch for exploits: an exact-match reward with a lenient parser, a length reward that rewards padding, a format reward that is satisfiable with empty content.
- Log per-reward means during training so you can see which signal the policy is climbing.
