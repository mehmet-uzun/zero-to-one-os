# Performance optimization

## Ground rules

1. Measure a baseline first at a stated concurrency: TTFT P50 and P95, tokens per second, GPU utilization, KV-cache usage.
2. Change one knob at a time; re-measure; keep a results table.
3. Target improvements, not magic numbers: for example throughput +30 to +100 percent, TTFT -20 to -50 percent, GPU utilization above 85 percent. If a single change claims much more, suspect the benchmark.

## How the memory and batching work

- **Paged KV cache**: the cache is split into fixed-size blocks (like virtual memory pages), allocated on demand from a free pool, so fragmentation waste drops and blocks can be shared between sequences that share a prefix. It is why long and variable-length requests fit.
- **Continuous batching**: new requests join the running batch as slots free up; prefill (new prompt) and decode (ongoing generation) steps mix in one batch. GPU stays busy instead of waiting for the longest sequence in a static batch.
- **Prefix caching**: computed KV blocks for a repeated prefix are reused. With a 500-token system prompt and 100 tokens of user text, only the 100 are computed per request after the first one, so TTFT drops sharply. Works on exact token prefix match: keep stable content first (system prompt, tools, few-shot), variable content last; a timestamp at the top of the prompt destroys the hit rate.
- **Chunked prefill**: splits long prompts so decode steps of other users are not starved; reduces TTFT variance for mixed traffic, important above roughly 16K-token prompts.

## Tuning order

1. **Memory fraction** (`--gpu-memory-utilization`): try 0.85, 0.9, 0.95. Higher means more KV blocks and more batch capacity, less OOM headroom.
2. **Max context** (`--max-model-len`): set to what the product needs, not the model maximum. Frees KV space.
3. **Max concurrent sequences** (`--max-num-seqs`): raise (128, 256, 512) for throughput, lower (64) for latency-sensitive interactive traffic.
4. **Prefix caching** for repeated headers; **chunked prefill** for long prompts or mixed traffic.
5. **Tensor parallelism**: only if the model does not fit or prefill is the bottleneck; use the number of GPUs that divides the attention heads (powers of two); it needs a fast interconnect.
6. **Quantization**: FP8 on supported GPUs for speed and memory; 4-bit for fitting. Re-run the task eval.
7. **Speculative decoding**: a draft model about 3 to 10 times smaller than the target (or n-gram speculation without a draft model) proposes several tokens, the target verifies them in one pass. Helps long outputs (above roughly 100 to 200 tokens) with low diversity; may cost memory and does little for short outputs. Output equals the target model's distribution in exact-verification implementations, but verify with your eval, and check the engine's current flag names.

Two preset shapes (starting points):

```bash
# throughput (batch-heavy)
vllm serve <model-id> --max-num-seqs 512 --gpu-memory-utilization 0.95 --enable-prefix-caching
# latency (interactive)
vllm serve <model-id> --max-num-seqs 64 --gpu-memory-utilization 0.85 --enable-chunked-prefill
```

## Benchmark tools

- Engine built-ins: `vllm bench throughput`, `vllm bench latency`, `vllm bench serve` (names vary by version; check `vllm bench --help`).
- This skill: `scripts/bench_endpoint.py` works against any OpenAI-compatible streaming endpoint, so the same test compares engines.
- Replay real prompts (anonymized) rather than a single fixed prompt; prefix-cache results from one repeated prompt are meaningless.

## Symptom to knob

| Symptom | First thing to try |
|---|---|
| Low throughput, GPU below 80 percent | raise max concurrent sequences; enable prefix caching; check the client is actually concurrent |
| Memory full but GPU idle | lower max context; quantize; add GPUs |
| TTFT above 1 s | chunked prefill; prefix cache; lower concurrency; check queueing (waiting requests metric) |
| Slow decode (tokens per second per user) | FP8 or speculative decoding; fewer concurrent sequences |
| OOM mid-run | lower memory fraction; lower max context; lower max concurrent sequences |
| Quality dropped after speed change | revert quantization step; run task eval before and after every change |
