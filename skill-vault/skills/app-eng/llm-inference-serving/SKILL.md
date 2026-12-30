---
name: llm-inference-serving
description: "Self-hosting or speeding up an open-weights model: serving engine choice by workload and hardware, quantization and export format (GGUF), KV and prefix cache, TTFT and throughput, constrained decoding. model sunumu, kuantizasyon, çıkarım gecikmesi."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# LLM inference serving

Pick a serving engine, quantization and export format for an open-weights model from the workload and the hardware, run it as a production API, offline batch job or quantized service, and prove it with measured TTFT, throughput and KV-cache numbers plus a task-level quality check. This skill is the single home for quantization and export-format knowledge; fine-tuning hands its checkpoint here.

## When to use

- Self-hosting an open-weights model behind an OpenAI-compatible endpoint, or running large offline batches.
- Choosing between serving engines, or between FP8, AWQ, GPTQ, bitsandbytes, HQQ and GGUF for a given GPU, CPU or edge target.
- Diagnosing out-of-memory, slow first token (TTFT), low throughput or quality loss after quantization.
- Exporting a promoted fine-tuned checkpoint (merged, adapter-only, quantized) and smoke-testing the artifact.
- Forcing valid JSON, regex, enum or grammar output from a local model (logit-level constrained decoding).

## When not to use

- Calling a hosted API (Anthropic, OpenAI and similar): `llm-api-integration`. Structured output for remote APIs lives there; here only logit-level constraints on local models.
- Choosing cheaper hosted models or routing between them: `llm-cost-routing`.
- Deciding whether to fine-tune and how: `llm-finetuning-playbook`. Running the whole fine-tuning job: the `/llm-finetune` command.
- Building the eval that decides whether a quantized model is good enough: `llm-eval-harness`; independent promote or reject verdict: `llm-eval-gatekeeper`.
- Retrieval design: `rag-pipeline`.

## Requirements

- A GPU for the engine paths (CPU or edge device for the GGUF path), a container runtime, model-store access (a token for gated models).
- One open-source engine: vLLM, SGLang, TensorRT-LLM or llama.cpp. Single-vendor engines are an optional branch, never the default.
- `python3` 3.8+ for the bundled scripts (standard library only). No paid service is needed; paid GPU hours are the only cost, so state the estimate before renting.
- Flags, defaults and package versions drift between releases. Run the engine's `--help` and read its release notes before copying any command in this skill; treat the commands as a shape, not a contract.

## Steps

1. **Write the target down before touching anything.** Model and size class, prompt and output length distribution, concurrency, P50 and P95 TTFT, tokens per second, hardware (GPU model and memory, or CPU, or device), monthly budget, quality floor on your own eval. Do not choose an engine or format without these.
2. **Pick the engine** from the table in [references/engines.md](references/engines.md): vLLM is the default for multi-user GPU serving, SGLang when many requests share a long prefix (system prompt, tools, few-shot) or you need heavy structured output, TensorRT-LLM only for NVIDIA-only maximum throughput where a supported build exists, llama.cpp for CPU, Apple silicon and edge. Do not start a new deployment on an engine that has moved to maintenance mode, and do not put a single-user local tool behind multi-user traffic.
3. **Check memory feasibility** with the arithmetic in [references/quantization.md](references/quantization.md): weights (parameters x bytes) plus KV cache (2 x layers x kv-heads x head-dim x bytes x tokens x concurrent sequences) plus runtime overhead must fit under the engine's memory fraction.
4. **Pick quantization with the decision tree** (below), not by habit. Always measure on your own task eval; a broad benchmark does not stress the failure modes (see Pitfalls).
5. **Run the matching workflow**: A (production API), B (offline batch), C (quantized service), D (model swap behind a stable alias). Each has a copyable checklist in [references/workflows.md](references/workflows.md).
6. **Measure** with `scripts/bench_endpoint.py` against the live endpoint (TTFT, inter-token latency, tokens per second, error rate at fixed concurrency) and read the engine's own metrics for KV-cache usage and prefix-cache hit rate.
7. **Tune one knob at a time** using [references/optimization.md](references/optimization.md); re-benchmark after every change and keep a table of knob, value, TTFT P95, tokens per second, memory.
8. **Gate quality** before shipping any quantized or exported artifact: load it in the real target runtime and run the smoke test ([references/export.md](references/export.md), `scripts/smoke_compare.py`).
9. **Hand off a runbook**: pinned model revision and engine version, launch command, health and metrics endpoints, alert thresholds, rollback (previous artifact runnable in minutes; when replacing a live model, workflow D: stable alias, verify, atomic flip, previous mapping kept).

## Quantization decision tree

Apply in order and stop at the first match:

1. The GPU generation supports FP8 and there is no edge constraint: **FP8** (near-bf16 quality at about half the memory). Long-context, code and math workloads stay at FP8 or W8A8, never INT4.
2. GPU memory is the constraint and latency matters: **AWQ 4-bit** on pre-FP8 GPUs. GPTQ is the compatibility fallback when a model only ships in that format; do not pick it for a fresh export.
3. CPU, Apple silicon or edge: **GGUF Q4_K_M built from an imatrix** (llama.cpp). Footprint format, not a datacenter-throughput format.
4. Quality-critical with spare memory: **bitsandbytes NF4 with double quantization**, or just bf16 on Ampere and newer.
5. No memory constraint: bf16 (or fp16 on older GPUs).
6. No calibration data available, or you want to experiment with 2 to 3 bit: **HQQ** (calibration-free, fast; keep attention at 4-bit and compress MLP harder; verify quality).

Long outputs under a strict end-to-end P95: treat TTFT and per-token decode time separately. More quantization rarely closes a gap driven by output length; use speculative decoding or an output length cap instead.

## Verification

Done means all of these are on record:

- Target numbers vs measured numbers table (TTFT P50 and P95, tokens per second at the target concurrency, error rate, GPU memory, KV-cache usage) from `bench_endpoint.py` or the engine benchmark, with the exact launch command and engine version.
- No out-of-memory or restart in a soak run at least as long as one peak period, at 1.5 to 2x expected peak concurrency.
- Quality: baseline vs quantized or exported verdicts on your own task eval, with the degradation threshold agreed beforehand; smoke test exit code 0 in the target runtime.
- For quantization or export: the format and the reason (hardware, workload), plus proof the runtime actually loaded the intended dtype (startup log shows it).

## Pitfalls

- Copying the throughput multipliers from engine marketing pages. They depend on workload, hardware and version; benchmark your own prompts.
- Validating quantization with a broad knowledge benchmark. INT4 failures show up first as dropped context, broken syntax or arithmetic slips on your task; use the task eval.
- Switching quantization recipes when the real fix is switching format (INT4 to FP8) for long-context, code or math.
- Silent fallback: an engine can serve bf16 when you asked for FP8, or load the base model with the wrong adapter revision. Confirm from the startup log.
- Chat template mismatch after export: garbled or run-on output. Wrong precision on the output head: fluent but wrong answers.
- Tensor parallel sizes that do not divide the head count, or NCCL misconfiguration, look like random hangs; check interconnect before blaming the engine.
- Constrained decoding only works with logit access. Remote APIs cannot enforce regex or grammar; use their native structured-output feature instead.
- Setting the memory fraction to the maximum leaves no headroom; the first long request then triggers OOM.
- Pointing application code at a checkpoint name, so every model swap is a code change; or flipping the alias before the candidate is verified with a real request (workflow D).
- Treating TTFT and throughput as one number. Lower concurrency lowers latency and throughput together; report both at a stated concurrency.

## Constrained decoding (local models)

Use when output must parse: enum choice, regex, integer or float, JSON schema, grammar. Prefer the engine's built-in guided decoding (vLLM and SGLang accept a JSON schema, regex or grammar per request) for served models; use a library only for in-process generation. Details, API shape and token healing notes: [references/constrained-decoding.md](references/constrained-decoding.md).

## Less common branches

- Pruning (2:4 semi-structured sparsity, weight x activation pruning): only gives speed on hardware with sparse kernels, always needs before and after eval. [references/quantization.md](references/quantization.md).
- On-device system models (for example a phone OS foundation model): availability check first, small context limit, one request per session at a time. [references/on-device.md](references/on-device.md).

## References

- [references/engines.md](references/engines.md): engine selection table, minimal launch commands, TensorRT-LLM and SGLang notes, disaggregated serving.
- [references/workflows.md](references/workflows.md): the four copyable workflows (production API, offline batch, quantized service, alias swap).
- [references/optimization.md](references/optimization.md): KV cache, batching, prefix cache, speculative decoding, tuning order.
- [references/troubleshooting.md](references/troubleshooting.md): OOM, slow TTFT, low throughput, load errors, distributed errors.
- [references/quantization.md](references/quantization.md): memory math, AWQ, GPTQ, HQQ, FP8, bitsandbytes, pruning, calibration.
- [references/export.md](references/export.md): format map, merged vs adapter, commands, smoke test.
- [references/constrained-decoding.md](references/constrained-decoding.md): regex, choice, schema, grammar.
- [references/on-device.md](references/on-device.md): cloud-free system models.
- `scripts/bench_endpoint.py`, `scripts/smoke_compare.py`: stdlib tools; tests in `tests/`.
