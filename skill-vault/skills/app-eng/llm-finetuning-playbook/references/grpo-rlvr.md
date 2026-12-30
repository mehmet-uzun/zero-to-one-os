# GRPO and reinforcement learning from verifiable rewards

Assumes the router chose RL with verifiable rewards: success is algorithmically checkable (a test passes, a parser accepts, a tool call matches a schema, an answer equals ground truth). Input: a verifier. Output: a config plus reward functions ([reward-functions.md](reward-functions.md)).

## When RL applies

If grading needs human judgment or a subjective rubric, that is an eval and judge-calibration problem first, not a reason to jump to RL. Before a run, confirm the model sometimes succeeds already:

- Never succeeds even with many samples at low temperature: the gap is format or task understanding. Do SFT first.
- Succeeds inconsistently: the GRPO sweet spot.

Standing rule: preference methods for taste, GRPO for reasoning.

## Recipe

```python
from trl import GRPOConfig, GRPOTrainer
args = GRPOConfig(output_dir="./out-grpo", use_vllm=True, vllm_mode="colocate",   # "server" for multi-GPU
                  num_generations=8, learning_rate=5e-7, beta=0.01,
                  per_device_train_batch_size=8, gradient_accumulation_steps=4,
                  max_prompt_length=512, max_completion_length=512, bf16=True, optim="adamw_8bit",
                  logging_steps=10, seed=3407)
trainer = GRPOTrainer(model=SFT_CHECKPOINT, args=args, reward_funcs=[format_reward, correctness_reward],
                      train_dataset=prompts, processing_class=tokenizer)           # prompt-only dataset
trainer.train()
```

- Generation: `colocate` runs generation and training on one GPU; `server` points at a separate generation server for multi-GPU.
- `num_generations` of 8 or more: the advantage is relative to the group mean; fewer samples give a noisy baseline. 16 if memory allows.
- Reward is composite: a format reward plus a correctness reward; 3 to 5 signals; partial credit for partial compliance. A well-formed wrong answer and a malformed answer must not score the same. Typical weights: correctness highest (about 2.0), format 0.5 to 1.0, length 0.1 to 0.5.
- Learning rate: 5e-7 is the settled conservative start for full-parameter policy updates; faster settings (5e-6 to 1e-5) appear in LoRA-based recipes and are riskier. Pick one, then sweep only after the base run is stable and the reward is inspected. Adapter RL ranks 1 to 32. KL coefficient beta 0.01 as a start.
- Prompts: chat format with a system prompt stating the required output structure; include ground-truth columns for verifiable tasks; keep prompts short (256 to 512 tokens).
- Multi-stage when needed: stage 1 format compliance, stage 2 correctness.
- In conversational datasets each completion arrives as a list of role/content messages; extract the content before applying string operations in reward functions. Standard format passes plain strings.

## The inspection rule (a gate)

Run the reward functions on 50 to 100 sampled outputs and read the results by hand before starting the run. If the reward's judgment disagrees with a human reading, fix the reward first. Tuning hyperparameters around a silently wrong reward is how runs reward-hack: the model optimizes cleanly toward the wrong target and nothing looks like a bug.

## Health metrics (watch reward, not loss)

- Loss starts near 0 and rises: it measures divergence from the initial policy. Expected.
- Reward mean should climb; reward standard deviation should stay above about 0.1 (near 0 means collapse to one response); KL should grow moderately and stay under about 0.5 (exploding KL means lower LR).

| Step | Reward | Reward std | KL |
|---|---|---|---|
| 100 | 0.5 | 0.3 | 0.02 |
| 300 | 1.2 | 0.2 | 0.08 |
| 400 | 1.5 | 0.15 | 0.12 |

| Problem | Symptom | Fix |
|---|---|---|
| Mode collapse | identical completions | more generations, diversity penalty, check reward std |
| No learning | flat reward | test rewards in isolation, reward too harsh, LR, model cannot succeed (go back to SFT) |
| OOM | memory exceeded | fewer generations, gradient checkpointing, shorter completion length |
| Slow | under 1 step per second | use a fast generation backend, shorter lengths |
| Format ignored | structure not followed | raise format weight, add incremental format rewards |

Sample generations every 50 to 100 steps; save checkpoints every 100 steps; validate format compliance on a holdout.

## Variant selection

Start with plain GRPO. Swap in a variant only after the specific failure shows:

| Failure | Variant | Why |
|---|---|---|
| Entropy collapse, degenerate long chain of thought | DAPO | decoupled clip bounds, relaxed KL |
| Reward or length rises regardless of quality | Dr.GRPO | removes length-normalization bias |
| Mixture-of-experts policy | GSPO | sequence-level importance ratio; per-token ratios are unstable on expert routing |

## Memory sizing (starting anchors)

GRPO is heavier than SFT or DPO: policy, reference model, and a generation engine sampling `num_generations` completions per prompt.

| Size class | Feasible with |
|---|---|
| small (up to about 3B) | 24 GB-class GPU with generation-engine sleep mode, 8-bit AdamW and gradient checkpointing all engaged together |
| about 32B-class | 141 GB-class GPU |
| about 70B-class | 192 GB-class GPU |

`server` mode changes the residency math. Chunked-loss RL paths in fast-path libraries extend usable context at the same memory (check the current release notes for the actual factor). Rollouts are decode-heavy and memory-bandwidth-bound: on shared or unified memory machines the bandwidth ceiling (well below spec sheets) bites before capacity. When rollout throughput is the binding constraint, a smaller size class beats more hyperparameter tuning.

## Vision-language RL

Reference only. Tooling is fragmented and naive text-only GRPO on a VLM tends to reward-hack by optimizing the text trace while ignoring the image. Treat as a research spike, not a recipe.

## After training

Merge adapters if used (`merge_and_unload`), test on diverse prompts and the frozen eval, compare to baseline, document reward weights and hyperparameters, save the config. Export via `llm-inference-serving`.
