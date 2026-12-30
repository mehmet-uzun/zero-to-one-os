# Quantization, memory math, pruning

## Memory math

- Weights: parameters x bytes per parameter. 16-bit = 2 bytes, 8-bit = 1, 4-bit = 0.5 (plus scales and zero points, so about 0.55 to 0.6 in practice).
- KV cache per token: 2 x layers x kv-heads x head-dim x bytes per element. Multiply by context length and concurrent sequences. Grouped-query attention models have far fewer kv-heads than attention heads; read `config.json`.
- Overhead: activations, CUDA graphs, fragmentation; leave 5 to 15 percent headroom.
- Example: a 70B model is about 140 GB in 16-bit, about 70 GB in 8-bit, about 35-40 GB in 4-bit weights, before KV cache.

## Method comparison

| Method | Bits | Calibration data | Typical quality loss (verify on your eval) | Notes |
|---|---|---|---|---|
| FP16 / BF16 | 16 | no | none | baseline; BF16 on Ampere and newer |
| FP8 | 8 | optional | very small | needs FP8-capable GPU; best speed and memory trade on those |
| W8A8 INT8 | 8 | yes | small | safe for long-context, code, math on GPUs without FP8 |
| AWQ | 4 | yes (a few hundred samples) | small | recommended 4-bit for GPU serving; protects salient channels |
| GPTQ | 4 (3 possible) | yes | small to moderate | broad model availability; superseded for new exports; group size 128 is the usual default |
| bitsandbytes NF4 | 4 | no | small | simple in-process loading, good for QLoRA, not the fastest for serving |
| HQQ | 8 to 1 | no | method and bit-width dependent | minutes to quantize, supports mixed precision per layer |
| GGUF (Q4_K_M, Q8_0, imatrix) | 4 to 8 | imatrix needs a text corpus | small at Q4_K_M with imatrix | llama.cpp, CPU and edge |
| SqueezeLLM-style 3-bit | 3 | yes | larger | only when memory forces it; check task eval |

Published degradation percentages in model cards come from broad benchmarks on specific models and kernels. Treat them as hints and decide with your own eval.

## AWQ

Find a pre-quantized artifact from a publisher you trust and pin the revision, or quantize your own (needs a GPU with enough memory to load the full model, and calibration text):

```python
from awq import AutoAWQForCausalLM
from transformers import AutoTokenizer
model = AutoAWQForCausalLM.from_pretrained("<model-path>")
tok = AutoTokenizer.from_pretrained("<model-path>")
model.quantize(tok, quant_config={"zero_point": True, "q_group_size": 128, "w_bit": 4, "version": "GEMM"})
model.save_quantized("<out>"); tok.save_pretrained("<out>")
```

Serve: `vllm serve <out> --quantization awq`. Calibration: 128 to 512 diverse samples from the target domain, representative of production inputs; better calibration means better accuracy.

## GPTQ

Group size trade-off (the arguments are the same ones that matter in the config): 128 is the standard default; 32 gives better accuracy at larger size and slower kernels; 256 and above are faster and less accurate. `desc_act` (activation ordering) improves accuracy but can disable the fastest kernels; some fast kernels require it off. Kernel backends (ExLlama-style, Marlin on Ampere and newer, Triton on Linux) differ in speed; the engine picks one, check the log. Calibration: 128 or more samples of 512 tokens from the target domain, not generic web text if your domain is narrow.

## HQQ (calibration-free)

Use when you have no calibration data, need a fast turnaround, or want to try 2 to 3 bit. Group size 64 is a good default at 4-bit, 16 to 32 for 2-bit. Mixed precision by layer type works well: attention projections at 4-bit, MLP projections at 2 to 4 bit. Backends differ in speed (a Marlin-style kernel for 4-bit on Ampere and newer, others for flexibility). Always verify generation quality and the task eval after quantizing. Supports LoRA training on top of the quantized model.

```python
from transformers import AutoModelForCausalLM, HqqConfig
cfg = HqqConfig(nbits=4, group_size=64, axis=1)
model = AutoModelForCausalLM.from_pretrained("<model-path>", quantization_config=cfg, device_map="auto")
model.save_pretrained("<out>")
```

## FP8

Hopper-class and newer GPUs. Dynamic runtime quantization needs no prepared artifact (`--quantization fp8`); a checkpoint exported to FP8 gives more predictable behavior. Confirm from the startup log that FP8 is really active; a silent bf16 fallback loses the memory savings with no error.

## Testing strategy for any method

1. Baseline: your task eval on the unquantized model, frozen.
2. Quantize.
3. Same eval, same decoding settings, same prompts.
4. Accept if the degradation is within the threshold you set beforehand (commonly 1 to 2 percent relative) and no known-bad case regressed; otherwise change format or precision, not only the recipe.

```python
degradation = (baseline - quantized) / baseline * 100
```

## Pruning (optional, use sparingly)

Pruning removes weights; it does not make a model faster unless the hardware has a sparse kernel for the pattern.

- Magnitude pruning: baseline, drops accuracy the most at 50 percent.
- Weight x input-activation pruning (Wanda-style): one-shot, needs a small calibration set, typically better than magnitude.
- Second-order methods (SparseGPT-style): best one-shot quality, more compute.
- 2:4 semi-structured sparsity (keep 2 of every 4 weights): the pattern that NVIDIA sparse tensor cores accelerate on Ampere and newer; unstructured sparsity gives memory savings in storage only.
- Structured pruning (heads, layers, neurons) gives real speedups with larger quality loss; usually needs recovery fine-tuning.
- Start at 30 percent, 50 percent is the usual ceiling without retraining, 70 percent and above degrades noticeably.
- Always run the task eval before and after; layer-wise schedules (prune less in early layers) help.
