# Model catalog (the only file that names base models)

Snapshot taken from the source material at 2026-07; not re-verified when this file was built. Model rankings turn over quarterly: before trusting a row, check the "last verified" date and work the refresh checklist. If you have not verified within the last quarter, say so in your report.

Last verified: 2026-07 (source snapshot; refresh pending)

Refresh checklist:
1. Check the training library's supported-models page for each size class.
2. Check current open-weights leaderboards per size class and license terms.
3. Check the base model's chat template and tokenizer revision you will actually use.
4. Update the rows and the date; refresh at least quarterly.

## How to read it

Pick the row for the target parameter count; read across to the text and vision recommendations and the single-GPU feasibility note. Feasibility is a hardware and size-class note, not a method recommendation: the LoRA vs QLoRA vs full fine-tune table in [sft-lora-recipes.md](sft-lora-recipes.md) governs method choice whenever they seem to disagree. Every other file in this skill describes models by size class only.

| Size class | Text candidates | Vision candidates | Single-GPU feasibility (80 GB class, planning only) | Notes |
|---|---|---|---|---|
| up to 4B | 4B-class instruct models | small VLMs around 3-4B | full fine-tune feasible | Smallest class where full fine-tuning is feasible by default; still choose by task shape (behavior adaptation prefers LoRA; dense knowledge injection prefers full) |
| 7B-9B | 8B-class instruct models | 7B-class VLMs | LoRA comfortable; full fine-tune near the ceiling | Above this, full fine-tuning stops being the default on one GPU |
| 12B-32B | 14B, 27B-32B class | 32B-class VLMs | LoRA only; around 27B is the practical dense LoRA ceiling at short packing | QLoRA buys context and batch headroom |
| 70B and up | 70B-class | use the 12B-32B vision class | QLoRA only (about 40 GB anchor), multi-day for a few epochs | bf16 weights alone exceed one GPU |
| 100B+ mixture-of-experts | 100B+ MoE class | use the 12B-32B vision class | experimental recipes only; verify per model | Not a default assumption for other MoE models |

Concrete names seen in the source snapshot (verify before use): Qwen3 4B, 8B, 14B, 32B; Gemma 3 4B and 27B; Llama-class 8B and 70B; gpt-oss 120B class; vision: SmolVLM, Gemma 3 4B, Qwen2.5-VL 7B and 32B, InternVL3.5 (dense and MoE variants).

## Adding a model to your own training pipeline

When one pipeline trains many models, keep model knowledge out of the shared code.

- No branching on model ID or family in the shared trainer or runner. Put per-family differences in a hook module that overrides only the methods it needs (load arguments, environment, post-load fix, device map, trainer config, adapter dropout); the shared code calls hooks uniformly and never knows the family.
- Family registry is an ordered list: specific patterns before general ones (a coder or multimodal variant before the plain family), or the wrong hook wins.
- Per-model data (context lengths, batch sizes, enabled training types, architecture fields used for memory and cost) lives in one data file, not in code constants.
- Record context length two ways: the real maximum (position embeddings without scaling tricks) and the largest length that actually trained without out-of-memory per training type, flagged `validated` only when it came from a real run. Unmeasured values are defaults, not facts. Try the smaller GPU first; move up only if the real maximum is not reachable.
- Probe the chat template of the exact checkpoint you train: assistant-only loss needs assistant-span markers or an auto-patchable template. Run a 2-step LoRA probe on a short context and read the log for which masking path was used; onboarding is not done on a weaker fallback path. Different sizes in one family can ship different templates, so check each.
- Training cost estimates derive from parameter count and tokens; do not hand-add per-model rates.

## Vision notes

- LLaVA-style models are legacy; do not recommend for new work.
- InternVL3.5 ships dense and MoE checkpoints; pick the MoE variant explicitly when a mixture-of-experts VLM is required.
- Check the processor and collator contract of the chosen family ([vision-sft.md](vision-sft.md)); collators are not interchangeable.

## Licensing and access

Check the license for your use (commercial, redistribution of adapters or merged weights). Gated models need a token; keep it in the environment, never in a config file or a dataset.
