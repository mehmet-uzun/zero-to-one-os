# SFT with LoRA, QLoRA and full fine-tuning

Assumes the router chose SFT: the data are demonstrations. Dataset preparation lives in [dataset-curation.md](dataset-curation.md); numbers in [hyperparameters.md](hyperparameters.md).

Input: the routing decision, a size class, a dataset. Output: a validated adapter and trainer config that the training step consumes directly.

## Reference recipe

- Target all linear modules, not only attention:

```python
target_modules = ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]
# or target_modules="all-linear" in recent PEFT; per-architecture names differ, see below
```

The MLP projections matter most; attention-only was the older, weaker convention.
- `lora_alpha = 2 * r`. Derive alpha from rank every time; do not tune it independently.
- LoRA learning rate is about 10x the equivalent full fine-tune rate. QLoRA starting point is 2e-4.
- Rank by task: RL adapters 1-32; general SFT 16-32; SFT at scale up to about 256 (turn on rank-stabilized scaling at r of 32 or more when going high).
- Keep effective batch size under 32 (per-device x accumulation x devices). The recipe was validated at that scale; going higher is an untested extrapolation.
- Dropout 0 on fast-kernel paths; `bias="none"`; gradient checkpointing on for memory-bound runs; 8-bit AdamW for optimizer memory; fixed seeds for adapter init and for the trainer.
- bf16 only. Check support first: `python3 -c "import torch; print(torch.cuda.is_bf16_supported())"`. fp16 on hardware without solid bf16 diverges silently.

## LoRA vs QLoRA vs full fine-tune

| Situation | Default |
|---|---|
| Adapting behavior on demonstrations | LoRA |
| Base does not fit in bf16 at the target rank | QLoRA (NF4 frozen base plus bf16 adapters; the quantized base is the memory win) |
| Dense new domain knowledge injection | full fine-tune (see the volume table in SKILL.md) |
| Unsure | LoRA; move to QLoRA only if memory forces it |

Full fine-tuning is not a default; it changes what the model knows at the weight level and costs optimizer memory for every parameter. QLoRA is roughly 5 percent worse than full in some reports and slower per step than bf16 LoRA; it exists to buy memory, not quality.

## Targets by architecture (PEFT)

| Family | Target modules |
|---|---|
| Llama, Mistral, Qwen style | q_proj, k_proj, v_proj, o_proj, gate_proj, up_proj, down_proj |
| GPT-2 style | c_attn, c_proj, c_fc |
| Falcon, BLOOM style | query_key_value, dense, dense_h_to_4h, dense_4h_to_h |
| Unknown | "all-linear" (recent PEFT) and print trainable parameters to confirm |

## Plain trainer path (library-independent baseline)

A fast-path wrapper library is optional. The plain path with a trainer library and PEFT is always valid and is the escape hatch when a wrapper misbehaves:

```python
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
from peft import LoraConfig
from trl import SFTConfig, SFTTrainer

BASE_MODEL = "<from model catalog>"
tok = AutoTokenizer.from_pretrained(BASE_MODEL)
bnb = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                         bnb_4bit_compute_dtype=torch.bfloat16, bnb_4bit_use_double_quant=True)   # QLoRA; omit for bf16 LoRA
model = AutoModelForCausalLM.from_pretrained(BASE_MODEL, quantization_config=bnb, device_map="auto")
peft_cfg = LoraConfig(r=32, lora_alpha=64, lora_dropout=0.0, bias="none", task_type="CAUSAL_LM",
                      target_modules=["q_proj","k_proj","v_proj","o_proj","gate_proj","up_proj","down_proj"])
args = SFTConfig(output_dir="./outputs", max_length=2048, per_device_train_batch_size=4,
                 gradient_accumulation_steps=4, learning_rate=2e-4, bf16=True, optim="adamw_8bit",
                 num_train_epochs=3, logging_steps=10, seed=3407, assistant_only_loss=True,
                 gradient_checkpointing=True)
trainer = SFTTrainer(model=model, args=args, train_dataset=train_ds, processing_class=tok, peft_config=peft_cfg)
trainer.train()
```

Current trainer-library notes (verify on your installed version):

- The trainer takes `processing_class=tokenizer`; the older `tokenizer=` argument is removed or deprecated.
- Sequence length (`max_length`, renamed from `max_seq_length`) and `dataset_text_field` live on the config object, set once.
- With quantized loading, prepare the model for k-bit training (PEFT helper) unless the trainer does it for you; enabling gradient checkpointing and casting norms is part of that.
- Adapter-only save: `model.save_pretrained(adapter_dir)`; a few megabytes versus a full model.

## Mapping a fast-path wrapper to the plain path

| Wrapper-style setting | Plain equivalent |
|---|---|
| combined load of model and tokenizer with kernel patching | `AutoModelForCausalLM` plus `AutoTokenizer` |
| `load_in_4bit=True` | `BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", ...)` |
| wrapper `get_peft_model(r, target_modules, lora_alpha, lora_dropout, bias, random_state)` | `peft.LoraConfig(...)` plus `get_peft_model`; seed set before it |
| wrapper gradient checkpointing mode | `gradient_checkpointing=True` (somewhat less VRAM saving) |
| `optim="adamw_8bit"` | same string on the config |
| rank-stabilized flag | `LoraConfig(use_rslora=...)` |

When to drop to the plain path: conversational datasets with assistant-only loss, or any mode where the wrapper's trainer lacks the dataset shape you use (some wrapper trainers recognize only a few column layouts, and a messages-shaped dataset with assistant-only loss may be unsupported). Also drop when a point release regresses a mode. Reproduce narrowly first (is it the wrapper or the config?), then fall back; hyperparameters do not change, only which library sets them. Wrapper-specific gotchas seen in practice and worth checking if you use one: an attention-implementation argument that is silently ignored (assert the resolved implementation on the model config), a padding-free flag that defaults to a truthy value (set it false explicitly), and importing the wrapper anywhere in the process patching the trainer globally.

Chat-template caveat: some trainer libraries auto-patch the tokenizer's template with generation markers only for exact matches against a known list of templates. If your model's template differs by a character, the auto-patch silently does not apply and assistant-only loss raises. Fix by wrapping the assistant-turn content in a copy of the real template with generation markers (role marker outside the span, end-of-turn token inside), keeping every branch of the original (tool calling, special cases); load the patched template in memory only, never overwrite the base model's template file.

## Failure modes

- fp16 divergence on non-bf16 GPUs (force bf16 or change hardware).
- Rank too high on a small dataset (overfits; match rank to the table).
- Removing target modules to save memory (negligible savings, real quality loss); use QLoRA or reduce rank, batch or length instead.
- Learning rate ported from full fine-tune (adapter under-trains).
- Template at training differs from template at inference or eval (degrades silently).

All three config failure modes look like a training-loop bug (loss spikes, plateaus, memorization) but are config choices that contradict the recipe. Check config against this file before debugging the loop.
