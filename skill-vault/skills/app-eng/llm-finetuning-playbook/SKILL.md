---
name: llm-finetuning-playbook
description: "Deciding fine-tune vs RAG vs prompt, then method recipes: SFT with LoRA/QLoRA, DPO/ORPO/KTO, GRPO/RLVR reward functions, vision-language SFT, memory math, data curation. ince ayar yöntem seçimi, LoRA hiperparametre, ödül fonksiyonu, veri kürasyonu."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# LLM fine-tuning playbook

Before any training run: test the cheaper exits honestly (prompt, RAG, continued pretraining sizing), then let the data shape pick the method, size the memory, build and validate the data, and only then configure the recipe. Method choice is the low-leverage decision; data quality, model scale and a working eval are the high-leverage ones.

## When to use

- "Should we fine-tune?" or choosing between prompting, RAG and training.
- Picking a method from the data in hand: demonstrations (SFT), preference pairs (DPO family), thumbs-up/down (KTO), a verifiable pass/fail signal (GRPO with verifiable rewards), image plus text (vision-language SFT).
- Writing or reviewing a LoRA/QLoRA, DPO, KTO, GRPO or vision-SFT configuration; checking whether a run fits in memory.
- Preparing data: formats, chat template and loss masking, packing, synthetic data, converting graded traces or logs into training rows.

## When not to use

- Running the whole lifecycle with gates and a checkpoint verdict: the `/llm-finetune` command (it calls this skill for method and data steps).
- Building the eval, golden set, judge or regression gate: `llm-eval-harness`; independent promote or reject verdict: `llm-eval-gatekeeper`.
- Serving, quantizing or exporting the result: `llm-inference-serving`.
- Retrieval design: `rag-pipeline`. Prompt text: `prompt-engineering`. Classical (non-LLM) models: a general ML skill.

## Requirements

- A GPU and a training library stack: PEFT-style adapters and a trainer library covering SFT, preference and GRPO training; a fast-path wrapper library is optional (see [references/sft-lora-recipes.md](references/sft-lora-recipes.md) for the library-independent escape path).
- Model-store access (a token for gated models). An optional teacher LLM for synthetic data (paid; estimate the cost and get approval first).
- No specific hardware or single wrapper library is assumed. Library APIs move quickly: check the installed version's docs before copying a snippet; code here shows shapes.

## Steps

1. **Gate: an eval exists.** No method is chosen before there is a frozen baseline and a way to grade outputs (`llm-eval-harness`). If not, stop and build it. Write the single-sentence failure mode you want to fix and one metric that will move.
2. **Walk the off-ramps** (table below). Stop and say so plainly if prompting, RAG or a bigger or newer base model solves it.
3. **Route by data shape** with the decision tree below. The data in hand picks the method, not the other way round. If the model never succeeds at the task, do SFT first; reinforcement only sharpens what already works sometimes.
4. **Size it**: memory worksheet in [references/memory-math.md](references/memory-math.md); pick the base by size class from [references/model-catalog.md](references/model-catalog.md) (the only file that names models; check its date first).
5. **Build the data** ([references/dataset-curation.md](references/dataset-curation.md), [references/synthetic-data.md](references/synthetic-data.md), [references/trace-to-training-data.md](references/trace-to-training-data.md)): format for the method, template before packing, assistant-only loss, decoded inspection of 5 to 10 packed sequences, golden IDs excluded, group-aware split with a contamination report ([references/split-and-audit.md](references/split-and-audit.md)), dataset card complete.
6. **Configure the recipe**: SFT with adapters [references/sft-lora-recipes.md](references/sft-lora-recipes.md) and [references/hyperparameters.md](references/hyperparameters.md); preference methods [references/preference-optimization.md](references/preference-optimization.md); GRPO [references/grpo-rlvr.md](references/grpo-rlvr.md) with [references/reward-functions.md](references/reward-functions.md); vision-language [references/vision-sft.md](references/vision-sft.md); merging and adapter handling [references/adapters-and-merging.md](references/adapters-and-merging.md).
7. **Run small first**: a few hundred steps on a data slice, watch loss and the method's health metrics, read decoded samples. Then the full run with fixed seeds and a committed config.
8. **Hand the checkpoint to the eval gate** and export through `llm-inference-serving`. Never self-grade the checkpoint you trained.

## Off-ramps first

| Gap | Route |
|---|---|
| Facts change often (prices, docs, news) | RAG, not fine-tuning; a tuned model freezes a snapshot |
| Desired behavior still being figured out or varies per request | Prompt engineering; do not lock in an unstable behavior |
| A larger or newer base model already does it | Switch the base model; cheapest fix |
| Stable, dense domain knowledge | Size the text volume below |
| Format or style only, a few dozen examples | Few-shot prompting first; SFT if it does not hold |

| Domain text volume | Route |
|---|---|
| under 10 MB | RAG only |
| 10 MB to 500 MB | RAG plus fine-tune |
| 500 MB to 10 GB | continued pretraining, then SFT |
| over 10 GB | continued pretraining required |

Continued pretraining learning rate is about 10 percent of the original pretraining rate. This playbook sizes it but does not execute it.

## Method router

```
New FACTS?     volatile -> RAG | stable and dense -> continued pretraining -> SFT
New BEHAVIOR?  shifting -> prompt engineering | stable:
  demonstrations          -> SFT (LoRA or QLoRA, all-linear targets, alpha = 2 x rank)
  preference pairs        -> DPO (SimPO if length bias and sweep budget; ORPO if memory-bound or no SFT checkpoint)
  unpaired thumbs up/down -> KTO
  verifiable pass/fail    -> GRPO with verifiable rewards (variants per failure mode)
  image plus text         -> vision-language SFT (frozen tower and projector)
Deploy: see llm-inference-serving (format by hardware)
BEFORE ANY OF THIS: the eval must exist.
```

Worked routing:

- "Follow our support macros exactly": stable, demonstrable from transcripts, so SFT.
- "Thumbs up or down per response, nothing paired": KTO, do not fabricate pairs for DPO.
- "Model sometimes solves these math problems and we can grade automatically": GRPO with verifiable rewards, after confirming it succeeds at least sometimes.
- "Know this week's pricing page": RAG; no training.

## Key facts that save runs

- Loss-function choice is worth about 1 percentage point; model scale about 50 (a large controlled study found none of 20 DPO variants beating plain DPO, and rankings flipped with scale). Spend effort on data and scale, validate any ranking at deployment size.
- Preference methods are for taste (tone, style, which of two acceptable answers is better); reinforcement with verifiable rewards is for reasoning and checkable tasks.
- RL does not teach a capability from zero. Success rate zero means SFT first.
- Classic reward-model plus PPO pipelines are retired in common trainer libraries; for reward-model-driven online RL use RLOO, for verifiable rewards use GRPO.
- A clean loss curve proves nothing about alignment of data and template. Most silent failures (template mismatch, packing bugs, image-placeholder mismatch, wrong collator) show a normal loss curve; check data before hyperparameters.
- Fine-tuning changes outputs globally. Always run a general-capability drift check next to the target-task eval.

## Verification

Done means:

- The frozen baseline and the final checkpoint scored on the same eval (same decoding settings), with the target-task delta, a drift suite delta, and the decision rule applied.
- Data evidence: dataset card with all six fields (provenance, counts, synthetic-to-real ratio, dedup method, template, packing config), decoded sample inspection logged, golden IDs proven absent from the training set.
- Config evidence: committed config file with seeds; hyperparameters traceable to the tables here; memory estimate versus observed peak.
- Run evidence: loss curve plus the method-specific health metrics (reward standard deviation, KL for GRPO; preference accuracy and margins for DPO), and the log line showing the checkpoint path.

## Pitfalls

- Porting a full fine-tune learning rate to LoRA (adapters need about 10x higher) or an SFT learning rate to DPO (needs far lower).
- Training in fp16 on hardware without solid bf16 support; divergence looks like a bug elsewhere.
- Removing MLP target modules to save memory: negligible savings, measurable quality loss.
- Rank 256 on a small dataset: memorizes instead of generalizing.
- Flat pre-rendered text for conversational SFT: loss over the whole sequence including user turns.
- Starting reinforcement on a model that fails every rollout; or an uninspected reward function (the model optimizes the wrong target cleanly).
- Fine-tuning for volatile facts, then wondering why answers are stale.
- Tuning against the eval you will judge with: golden items leaking into training inflate every later score.
- Judging a checkpoint with a judge that was never calibrated against human labels.
- Random row-level train/eval split when rows share a trace, conversation, group or synthetic seed: related rows land on both sides.

## References

- [references/model-catalog.md](references/model-catalog.md): dated size-class catalog and refresh checklist. Model names live only here.
- [references/memory-math.md](references/memory-math.md): weights, optimizer, gradient, activation worksheets.
- [references/sft-lora-recipes.md](references/sft-lora-recipes.md): LoRA, QLoRA, full fine-tune choice; target modules; fast-path library escape path; failure modes.
- [references/hyperparameters.md](references/hyperparameters.md): rank, alpha, learning-rate tables, batch and packing, worked config.
- [references/preference-optimization.md](references/preference-optimization.md): DPO, ORPO, KTO, SimPO configs, iterative on-policy DPO, pair construction, RLOO note.
- [references/grpo-rlvr.md](references/grpo-rlvr.md), [references/reward-functions.md](references/reward-functions.md): GRPO recipe, variants, health metrics, memory, reward code (sandbox required for code execution).
- [references/vision-sft.md](references/vision-sft.md): vision-language SFT.
- [references/dataset-curation.md](references/dataset-curation.md), [references/synthetic-data.md](references/synthetic-data.md), [references/trace-to-training-data.md](references/trace-to-training-data.md): data.
- [references/split-and-audit.md](references/split-and-audit.md): group-aware train/eval split, contamination report, mechanical vs semantic preparation, audit rules.
- [references/adapters-and-merging.md](references/adapters-and-merging.md): adapter methods, multi-adapter serving, merging without retraining, pruning note.
- `scripts/check_dataset.py` (format, duplicates, secret-like strings, golden overlap, train/eval contamination counts via `--eval`, dataset card fields), `scripts/estimate_memory.py`, `scripts/reward_functions.py`; tests in `tests/` (`python3 -m unittest discover -s tests`). Standard library only.
