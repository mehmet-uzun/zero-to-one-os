# Preference optimization: DPO, ORPO, KTO, SimPO

Assumes the router chose preference optimization: preference pairs or unpaired thumbs-up and thumbs-down, not demonstrations (SFT) and not a verifiable reward (GRPO). Input: preference data, usually plus an SFT checkpoint. Output: a method choice and a config.

## Method selection

| Data shape | Method | Key parameters |
|---|---|---|
| Preference pairs, default | DPO | beta 0.1, LR 5e-7 to 1e-6, 1 to 2 epochs |
| Memory-bound, or no SFT checkpoint | ORPO | reference-free; fuses SFT and preference loss in one pass |
| Unpaired thumbs up/down | KTO | one binary label per example, no pairing |
| Length bias observed, sweep budget available | SimPO | reference-free; needs the sweep grid below |

- DPO is the safe default. Its LR is lower than the SFT LR that produced the checkpoint; porting an SFT-scale LR into DPO is the most common misconfiguration.
- ORPO when memory is the constraint or no separate SFT checkpoint exists: no reference-model memory, no separate SFT pass.
- KTO for unpaired binary signal; do not synthesize pairs to force DPO.
- SimPO fixes DPO's length bias but its published gains are a ceiling under a tuned sweep, not a baseline. Use DPO if there is no sweep budget.
- Classic reward model plus PPO is retired outside frontier labs; PPO trainers were removed from current trainer-library majors. For reward-model-driven online RL use RLOO; for verifiable rewards use GRPO ([grpo-rlvr.md](grpo-rlvr.md)).

Worked picks: SFT checkpoint plus clean pairs and no length complaints: DPO beta 0.1. Reviewers click thumbs: KTO. Not enough GPU for SFT plus DPO with a reference model: ORPO. DPO answers grow longer regardless of quality and there is time to sweep: SimPO.

## The low-leverage truth

A large controlled study (240 H100 runs) found loss-function choice worth about 1 percentage point and model scale about 50; zero of 20 DPO variants beat vanilla DPO, and variant rankings inverted with scale. Do not bake off DPO variants; validate any ranking at deployment scale, and put the effort into data quality and scale.

## Production pattern: iterative on-policy DPO

One offline pass on a static dataset is a first iteration, not the pipeline: the policy drifts from the distribution the pairs were sampled from.

1. Sample completions from the current policy checkpoint.
2. Score or rank them (reward model, judge or task grader).
3. Run a DPO pass with the current checkpoint as reference.
4. The result becomes the new policy and the new reference.

Repeat; plan at least one more round after the first checkpoint.

## Pair construction

Build pairs from same-task passing versus failing trajectories, never from unrelated best and worst examples across tasks. Choose the rejected member at mean minus 2 sigma of that task's reward distribution, not the minimum (best versus absolute worst degrades with scale):

```python
rewards = [t["reward"] for t in trajs]; mu = mean(rewards); sigma = pstdev(rewards)
chosen = max(trajs, key=lambda t: t["reward"])
rejected = min((t for t in trajs if t is not chosen), key=lambda t: abs(t["reward"] - (mu - 2 * sigma)))
```

Judge-scored delta selection reduces volume without losing signal: build all candidate pairs, score by chosen-minus-rejected judge delta, keep the top subset (a top 5k of a 16.5k pool matched the full pool). Conversion mechanics: [trace-to-training-data.md](trace-to-training-data.md).

## Configs (current trainer-library conventions: `processing_class`, not `tokenizer=`)

Placeholders `SFT_CHECKPOINT`, `BASE_MODEL`. Experimental classes may live under an experimental namespace in some versions; check the import path.

```python
# DPO
from trl import DPOConfig, DPOTrainer
args = DPOConfig(output_dir="./out-dpo", beta=0.1, learning_rate=7e-7, num_train_epochs=2,
                 per_device_train_batch_size=4, gradient_accumulation_steps=4, bf16=True, logging_steps=10, seed=3407)
trainer = DPOTrainer(model=SFT_CHECKPOINT, ref_model=None, args=args,       # None: frozen reference derived from the model
                     train_dataset=pairs, processing_class=tokenizer)       # rows: prompt, chosen, rejected
trainer.train()
```

For iterative rounds, round 1 uses `ref_model=None`; later rounds load the prior round's checkpoint as both policy and explicit reference.

```python
# ORPO: reference-free, no SFT checkpoint needed
args = ORPOConfig(output_dir="./out-orpo", beta=0.1, learning_rate=2e-5, num_train_epochs=2, ...)   # LR range 8e-6 to 5e-5
trainer = ORPOTrainer(model=BASE_MODEL, args=args, train_dataset=pairs, processing_class=tokenizer)

# KTO: unpaired
args = KTOConfig(output_dir="./out-kto", beta=0.1, learning_rate=5e-7, num_train_epochs=1, ...)
trainer = KTOTrainer(model=SFT_CHECKPOINT, ref_model=None, args=args, train_dataset=labeled, processing_class=tokenizer)  # rows: prompt, completion, label (bool)
```

KTO needs both labels represented; an all-positive or all-negative set is useless.

SimPO (implemented through the CPO trainer with a SimPO loss type in common libraries) sweep grid:

| Hyperparameter | Range |
|---|---|
| Effective batch size | 128 fixed |
| Learning rate | 3e-7 to 1e-6 |
| beta | 2.0 to 2.5 |
| gamma over beta (target margin) | 0 to 1 |

Vary beta, learning rate and gamma independently against a held-out preference-accuracy check; a SimPO config picked without sweeping is not comparable to published results.

Tuning notes: beta higher means more conservative (stays near the reference), lower means more aggressive; OOM in DPO: batch 1, shorter max length, more accumulation, gradient checkpointing (DPO keeps a reference model in memory).

## Catastrophic forgetting

A preference-tuned checkpoint that loses general capability is almost always a too-high learning rate. Remediation in order: lower LR toward the low end; reduce epochs to 1; only then mix 10 to 30 percent general instruction data back in (replay). If dropping LR removes both forgetting and the intended behavior change, epochs or data quality are the next lever, not pushing LR back up.

## RLOO for reward-model pipelines

When a reward model exists and you want online RL: SFT, then train the reward model on pairs (outcome reward, sequence classification head, LR around 1e-5), then RLOO (LR around 3e-6, a handful of generations per prompt, KL coefficient raised for stability). Evaluate with your own eval, not the reward model score alone; a reward model is a proxy and can be gamed.
