# LoRA and QLoRA hyperparameter tables

Starting points to sweep around, not constants. Size classes only; see [model-catalog.md](model-catalog.md) for models.

## Rank and alpha by task

alpha = 2 x rank in every row.

| Task | rank r | lora_alpha | Notes |
|---|---|---|---|
| RL adapters (GRPO, verifiable rewards) | 1-32 | 2-64 | 1-8 common on an already capable base |
| General SFT default | 16-32 | 32-64 | start here unless there is a reason |
| SFT at scale (large, diverse set) | up to about 256 | up to about 512 | only if data are large and diverse; use rank-stabilized scaling |
| Vision-language SFT (LLM-side adapter) | 8-16 | 16-32 | see [vision-sft.md](vision-sft.md) |
| Quick prototypes, simple tasks | 4-8 | 8-16 | lower capacity, cheapest |

Higher rank is not automatically better: it raises capacity to memorize as much as to generalize. Move up a row only if the lower rank measurably underfits on held-out eval.

Capacity by rank for a typical 7B-class model (adapter size scales with rank): rank 8 is about 7M trainable parameters, 16 about 14M, 32 about 27M, 64 about 54M (roughly 0.1 to 1 percent of the base).

## Learning rate by method

LoRA and QLoRA rates run about 10x the equivalent full fine-tune rate. Porting a full fine-tune rate unchanged under-trains the adapter.

| Method | LR | When |
|---|---|---|
| QLoRA standard | 2e-4 | default start |
| LoRA conservative | 1e-4 | larger base, higher rank, instability at 2e-4 |
| LoRA very conservative | 5e-5 | continuing a run, fine behavior adjustment, base already close |
| Full fine-tune | 1e-5 to 5e-5 | reference only |
| DPO, KTO | 5e-7 to 1e-6 | far lower than the SFT rate |

## Rank-stabilized scaling

Rescales the adapter update by alpha / sqrt(r) instead of alpha / r. Optional; worth it only at r of 32 or more. Leave off at general-default or RL ranks unless instability appears.

## Batch and packing

- Effective batch = per-device batch x gradient accumulation x devices; compute the product. Keep it under 32.
- Packing changes batch composition (tokens, not examples) and the number of steps per epoch; recompute schedule milestones. Apply the chat template before packing and decode 5 to 10 packed sequences before a full run.
- Gradient checkpointing and packing are independent memory and compute trades; using both is normal for tight runs.
- Hold out at least 10 percent for validation; evaluate every 200 to 500 steps; stop early if validation loss does not improve for 3 consecutive evaluations. Validation loss alone is not the decision: the task eval is.

## Worked config

```python
# r=32 -> alpha=64 (2x rule); QLoRA -> lr 2e-4; bf16 only; effective batch 4 x 4 = 16 (< 32)
lora = dict(r=32, lora_alpha=64, lora_dropout=0.0, bias="none", use_rslora=False,
            target_modules=["q_proj","k_proj","v_proj","o_proj","gate_proj","up_proj","down_proj"])
train = dict(max_length=2048, per_device_train_batch_size=4, gradient_accumulation_steps=4,
             learning_rate=2e-4, bf16=True, optim="adamw_8bit", num_train_epochs=3, logging_steps=10, seed=3407)
```

Changing rank, quantization or batch shape should trigger rechecking the other values against these tables rather than editing one in isolation. Check hardware bf16 support before forcing bf16; if absent, change hardware rather than falling back to fp16 as if equivalent.
