# Export formats and the smoke test

Applies to a promoted fine-tuned checkpoint or LoRA adapter on its way to deployment. Only a promoted checkpoint is exported: a rejected one never reaches this step.

Input: the checkpoint (or adapter) plus the target: GPU class, serving stack, and whether long-context, code or math workloads are in scope. Output: the artifact plus a smoke-test report comparing 3 to 5 golden outputs before and after export.

## Format map (pick by hardware and deployment shape)

| Target | Workload | Format |
|---|---|---|
| Datacenter GPU, FP8-capable (Hopper class and newer) | generic chat | FP8 |
| Datacenter GPU | long-context, code, math | FP8 or W8A8, never INT4 |
| Older GPU generation | generic | AWQ INT4 |
| Edge device, laptop, CPU | llama.cpp serving | GGUF Q4_K_M built from an imatrix |
| Blackwell-class small board with FP4 hardware but no native conversion path in your kernel build | any | measure FP4 against FP8 first; one such board ran FP4 about a third slower than FP8, so default to FP8 (via a nightly engine build if needed) or GGUF |

```yaml
hopper_or_newer: fp8
older_gpu: awq-int4
edge_llama_cpp: gguf-q4_k_m+imatrix
```

- GPTQ is superseded for new exports; AWQ keeps more accuracy at the same bit width and has wider current tooling.
- FP4 formats fit large Blackwell-class deployments; verify on your exact hardware.

### Merged vs adapter-only (a separate axis from the format)

- Merged: adapter folded into base weights. Bigger artifact, no base-model dependency at serve time, most portable.
- Adapter-only: small artifact, supports several adapters on one base. The server must load the exact same base revision; a wrong base silently changes outputs. Pin the base revision in the artifact metadata.

### Workload overrides

Long-context, code and math break first at INT4: quantization error compounds across long sequences and precise token-level work. Stay on FP8 or W8A8 for them even if INT4 looks cheaper. Do not validate this with a broad knowledge benchmark; run the real task graders through the exported artifact. If a task eval regresses after an INT4 export on these workloads, switch format; AWQ and GPTQ variants share the same failure mode at the same bit width.

## Commands

Placeholders: `CHECKPOINT_DIR`, `MERGED_DIR`, `GGUF_DIR`, `BASE_MODEL`.

### Merged safetensors (adapter folded in)

With the training library you used, save a 16-bit merged model (for example Unsloth: `model.save_pretrained_merged(MERGED_DIR, tokenizer, save_method="merged_16bit")`), or with PEFT:

```python
from peft import AutoPeftModelForCausalLM
m = AutoPeftModelForCausalLM.from_pretrained(CHECKPOINT_DIR, torch_dtype="bfloat16")
m = m.merge_and_unload()
m.save_pretrained(MERGED_DIR, safe_serialization=True)
```

Save the tokenizer and chat template with it. Merge from full-precision base weights, not from a 4-bit loaded base.

### GGUF with imatrix (llama.cpp)

Build llama.cpp with the default configuration; trying to build only selected targets or disabling examples and server can break the default build. Install the repository's own `gguf-py` package and `sentencepiece` before converting.

```bash
cmake -B build && cmake --build build --config Release -j"$(nproc)"
pip install ./gguf-py sentencepiece

python convert_hf_to_gguf.py "$MERGED_DIR" --outfile "$GGUF_DIR/model-f16.gguf" --outtype f16
./build/bin/llama-imatrix -m "$GGUF_DIR/model-f16.gguf" -f calibration-corpus.txt -o "$GGUF_DIR/imatrix.dat" --chunks 200
./build/bin/llama-quantize --imatrix "$GGUF_DIR/imatrix.dat" "$GGUF_DIR/model-f16.gguf" "$GGUF_DIR/model-Q4_K_M.gguf" Q4_K_M
```

The calibration corpus should be domain-representative text, several hundred KB at least; a generic corpus works when none exists. Skipping the imatrix works but loses accuracy at Q4_K_M. Export Q8_0 as well when in doubt: if Q8_0 passes and Q4_K_M fails, the loss is from the quant level, not the conversion. Binary paths vary by version.

Raw-prompt smoke testing: use the completion binary, which exits after generating and does not re-template the prompt:

```bash
./build/bin/llama-completion -m "$GGUF_DIR/model-Q4_K_M.gguf" -p "$(cat prompt.txt)" -n 512 --temp 0 --seed 0
```

The chat-first CLI re-templates prompts as chat turns and can wait on stdin forever in scripts.

### AWQ

See [quantization.md](quantization.md). Not for long-context, code or math targets.

### FP8 load check (vLLM)

```bash
vllm serve "$MERGED_DIR" --quantization fp8 --served-model-name checkpoint-fp8 --port 8000 > vllm-fp8-load.log 2>&1 &
VLLM_PID=$!
ready=0
for _ in $(seq 1 30); do
  curl -sf http://localhost:8000/v1/models | grep -q checkpoint-fp8 && { ready=1; break; }
  sleep 2
done
[ "$ready" -eq 1 ] || { echo "FAILED: endpoint not up in 60s"; kill "$VLLM_PID"; exit 1; }
grep -qi fp8 vllm-fp8-load.log && echo "FP8 confirmed in startup log" || { echo "FAILED: no FP8 in log (silent bf16 fallback?)"; kill "$VLLM_PID"; exit 1; }
```

An endpoint being alive does not prove FP8 loaded. Adjust the wait for large models.

## The smoke test (mandatory for every export)

File-existence checks prove nothing; a malformed export still loads. No exception for "should just work" formats.

1. Load the artifact in the actual target runtime (vLLM for FP8 and AWQ, llama.cpp for GGUF), not another framework.
2. Run 3 to 5 golden prompts, taken from the project's frozen goldens, not an ad hoc set.
3. Use deterministic decoding (temperature 0, fixed seed) persisted and reused for the pre-export run and the post-export run. Drift in these settings creates false mismatches.
4. Compare to the pre-export generations:
   - Lossless export (16-bit merge): byte match is the gate; any diff is a bug.
   - Lossy export (any quantized format): byte match is expected to fail. The gate is the task grader's verdict, graded on the pre-export output and the post-export output; a verdict flip is a failure. Log byte diffs for triage only.
5. Exit non-zero on any gate failure. Re-run on every quantization method or runtime version bump, not only the first export.

Use the bundled comparer:

```bash
# lossless: byte match
python3 scripts/smoke_compare.py --pre pre.jsonl --post post.jsonl --mode lossless
# lossy: verdict agreement; verdicts.jsonl rows: {"task_id":..., "pre_pass": true, "post_pass": true}
python3 scripts/smoke_compare.py --pre pre.jsonl --post post.jsonl --mode graded --verdicts verdicts.jsonl
```

`pre.jsonl` and `post.jsonl` rows: `{"task_id": "...", "output": "..."}`. Produce the verdicts by running the project's real graders on both outputs; never stub the grader with a byte match.

### Failure signatures

- Garbled or run-on output: chat template baked into the export differs from the one used in training and eval (turn boundaries or special tokens misplaced).
- Fluent but semantically wrong output: precision lost on the output head (`lm_head` quantized when it should not be).
- Only some prompts fail on long inputs or arithmetic: INT4 on a workload that needs FP8.
- Adapter-only artifact behaves oddly: wrong base revision loaded.

A promote verdict says the unexported checkpoint is good; it says nothing about the export pipeline.
