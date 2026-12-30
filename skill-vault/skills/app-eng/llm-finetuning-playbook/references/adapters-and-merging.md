# Adapters, merging and related techniques

## Adapter methods

| Method | Trainable share | Best for |
|---|---|---|
| LoRA | 0.1 to 1 percent | general fine-tuning (default) |
| QLoRA | 0.1 to 1 percent | memory-bound (4-bit frozen base) |
| Weight-decomposed or rank-adaptive LoRA variants | similar | try only if plain LoRA underfits at a given rank |
| IA3 | about 0.01 percent | few-shot adaptation, minimal parameters |
| Prefix tuning | about 0.1 percent | generation control |
| Prompt tuning | about 0.001 percent | simple task adaptation |

Plain LoRA with all-linear targets is the default; the lighter methods trade quality for size. Evaluate on held-out data before merging; save adapters often (small files, easy rollback).

## Load, merge and switch

```python
from peft import AutoPeftModelForCausalLM, PeftModel
model = AutoPeftModelForCausalLM.from_pretrained("./adapter", device_map="auto")      # base resolved from adapter config
merged = model.merge_and_unload(); merged.save_pretrained("./merged", safe_serialization=True)   # then save the tokenizer too

# many adapters over one base: switch at run time
model.load_adapter("./adapter-b", adapter_name="b"); model.set_adapter("b")
with model.disable_adapter():
    base_out = model.generate(**inputs)
```

Merge from full-precision base weights, not a 4-bit loaded base. Adapter-only artifacts require the exact same base revision at serve time; pin it. Serving engines can load LoRA adapters per request; see `llm-inference-serving`. Troubleshooting: adapter not applying (print active adapters, trainable parameters, call `model.train()`), quality low (raise rank, target all linear, more data, lower LR), OOM (gradient checkpointing, smaller batch with more accumulation, QLoRA).

## Merging models without retraining

Combine fine-tuned models of the same architecture and tokenizer family without GPU training (a merge can run on CPU). Always evaluate the merged model on the frozen task eval and the drift suite; never deploy an untested merge.

| Method | Idea | Pick when |
|---|---|---|
| Linear (weighted average) | average parameters | 2+ similar models, simple |
| SLERP | spherical interpolation, preserves weight magnitude | exactly 2 models, smooth blend |
| Task arithmetic | add scaled task vectors (fine-tuned minus base) to the base | several specialized models from one base |
| TIES | task arithmetic plus sparsification and sign-conflict resolution | many task-specific models |
| DARE | randomly drop deltas and rescale the rest | reduce redundancy |

```yaml
merge_method: ties            # linear, slerp, task_arithmetic, ties, dare_ties
base_model: <base>
models:
  - model: <specialist-a>
    parameters: {density: 0.5, weight: 1.0}
  - model: <specialist-b>
    parameters: {density: 0.5, weight: 1.0}
parameters: {normalize: true}
dtype: bfloat16
```

Rules: same architecture only; weights roughly balanced (0.3 to 0.7 for two models); for TIES and DARE start at density 0.8 and lower it while quality holds; keep the base's first and last layers when layer-merging; check the merged tokenizer and chat template; verify licenses of every input model. A merge is an experiment, not a substitute for training data when a behavior is missing.

## Pruning (note)

Pruning removes weights without retraining (magnitude, weight-times-activation, second-order, 2:4 semi-structured). It speeds inference only where hardware has sparse kernels; before and after evals are mandatory. Details and thresholds live in `llm-inference-serving` (quantization reference).
