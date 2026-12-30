# Three serving workflows

Copy the checklist into your notes and tick items as you go.

## A. Production API (OpenAI-compatible)

```
- [ ] 1. Targets written down (TTFT P95, tokens/s at concurrency N, memory, quality floor)
- [ ] 2. Launch config chosen for the model size class (below)
- [ ] 3. Limited traffic test passes (bench_endpoint.py), no errors
- [ ] 4. Metrics scraped (TTFT histogram, running requests, KV-cache usage, prefix-cache hit rate)
- [ ] 5. Containerized, health probes, pinned engine and model revision
- [ ] 6. Soak at 1.5-2x peak, then verify targets vs measured
```

Config by size class (starting points; flags may differ per release):

```bash
# small model, one GPU
vllm serve <model-id> --gpu-memory-utilization 0.9 --max-model-len 8192
# large model, tensor parallel, quantized weights
vllm serve <quantized-model-id> --tensor-parallel-size 4 --quantization awq --gpu-memory-utilization 0.9
# prefix-heavy production
vllm serve <model-id> --enable-prefix-caching --gpu-memory-utilization 0.9
```

Run a load test before real traffic. Example target shape: TTFT P95 under 500 ms for short prompts, GPU utilization above 80 percent under load, zero OOM lines in the log. The numbers are examples; use your own SLO.

```bash
python3 scripts/bench_endpoint.py --base-url http://localhost:8000/v1 --model <model-id> \
  --prompts prompts.jsonl --concurrency 16 --requests 200 --max-tokens 256
```

Metrics worth alerting on: time-to-first-token histogram P95, requests running and waiting, KV-cache usage (sustained above about 90 percent means queueing or preemption is next), prefix-cache hit rate, request success rate. Scrape the engine's `/metrics` endpoint with Prometheus; metric names differ per version, list them with `curl -s HOST:PORT/metrics | grep -i -E "ttft|first_token|cache|running|waiting"`.

Container and orchestration notes: one engine process per GPU group; request GPUs explicitly; readiness probe on `/health` with an initial delay long enough for model load (minutes for large models); liveness probe separate and slower; `least_conn` style balancing for multiple replicas; proxy read timeouts of several minutes for long generations; pin image digest and model revision.

Readiness wait loop:

```bash
until curl -sf http://localhost:8000/health >/dev/null; do echo "waiting for engine"; sleep 5; done
```

## B. Offline batch inference

```
- [ ] 1. Input prepared as JSONL (id, prompt), count logged
- [ ] 2. Engine configured for throughput, not latency
- [ ] 3. Run with the engine's batch API, results written incrementally
- [ ] 4. Results validated (parse rate, empty output rate), failures re-queued
```

```python
from vllm import LLM, SamplingParams
import json

llm = LLM(model="<model-id>", tensor_parallel_size=2, gpu_memory_utilization=0.9, max_model_len=4096)
sampling = SamplingParams(temperature=0.7, top_p=0.95, max_tokens=512)
rows = [json.loads(l) for l in open("prompts.jsonl")]
outs = llm.generate([r["prompt"] for r in rows], sampling)   # the engine batches internally; do not chunk by hand
with open("results.jsonl", "w") as f:
    for r, o in zip(rows, outs):
        f.write(json.dumps({"id": r["id"], "text": o.outputs[0].text, "tokens": len(o.outputs[0].token_ids)}) + "\n")
```

Throughput levers: higher max concurrent sequences, higher memory fraction, prefix caching when prompts share a header, sort by length to reduce padding waste in engines that need it. Latency does not matter here; cost per million tokens does, so quantization is usually worth it (check quality first).

## C. Quantized model service

```
- [ ] 1. Method chosen with the decision tree (SKILL.md)
- [ ] 2. Pre-quantized artifact found, or own quantization run done with calibration data
- [ ] 3. Launched with the matching quantization flag; startup log confirms the format
- [ ] 4. Task-eval verdicts baseline vs quantized, degradation within the agreed threshold
- [ ] 5. Benchmarked: memory, TTFT, tokens/s vs the unquantized baseline
```

```bash
vllm serve <awq-model-id> --quantization awq --tensor-parallel-size 1 --gpu-memory-utilization 0.95 --max-model-len 4096
```

A 70B model that needs about 140 GB in 16-bit needs about 35-40 GB at 4-bit weights, but KV cache and activations come on top, so cap the context length. Use pre-quantized artifacts only from publishers you trust, pinned by revision; they are code-adjacent downloads.

Accept or reject by the agreed threshold on your own eval (for example no more than 1-2 percent relative degradation on the task metric, zero new failures in known-bad cases). Details: [export.md](export.md), [quantization.md](quantization.md).

## D. Model swap behind a stable alias

Use when a promoted checkpoint replaces the model an application already calls. The goal is that application code never changes on a swap.

```
- [ ] 1. Application code calls a stable alias (for example "support-model"), never a checkpoint or revision name
- [ ] 2. The alias-to-model mapping lives server side (gateway or router config), with the previous mapping kept
- [ ] 3. Candidate deployed and reported ready (health endpoint passes, startup log shows the intended dtype)
- [ ] 4. Candidate woken and verified with a real request on the actual template (finish reason is a normal stop, output not truncated)
- [ ] 5. Alias flipped atomically only after step 4; one config write, no half-switched state
- [ ] 6. Previous mapping retained for rollback; flipping back is one write
- [ ] 7. Post-flip: successful requests from the real application observed, not only your smoke call
```

Rules:

- A requested switch is not a completed switch. Track it as pending until verification passes; a failed verification leaves the old mapping in place and can be retried with the same selection.
- Keep four states separate and report them separately: ready (deployed and healthy), warm (a worker is loaded now), selected (the alias points at it), used (real application traffic arrives). Metrics that are unavailable are unknown, not zero.
- Reading metrics does not wake a scale-to-zero model, and historical traffic does not prove it is warm now. Verify with a request.
- Benchmark selection is separate from serving selection. Choosing which model an eval compares against must not change which model is live, and the reverse.
- Check `finish_reason` and a truncated flag before trusting a test answer. If the input plus the reserved output exceeds the context window, return an error and change the request or the serving context; never shrink the output budget silently.
- Serving context is sized separately from training sequence length; a model that trained at a short length may need a larger serving window for the eval workload, which does not require retraining.
- Clearing the alias (no model selected) is its own explicit action, not a side effect of a failed swap.
