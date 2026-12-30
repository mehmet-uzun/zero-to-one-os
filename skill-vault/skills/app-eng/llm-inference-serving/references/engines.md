# Engine selection

Choose by workload shape and hardware. Everything here is a starting point: confirm the engine is still maintained and read its release notes first. Flag names change between releases; run `<engine> --help`.

| Situation | Engine | Why |
|---|---|---|
| Multi-user GPU API, mixed prompts, OpenAI-compatible endpoint, any vendor GPU | vLLM | Paged KV cache and continuous batching, widest model and quantization support, simplest setup |
| Many requests share a long prefix (system prompt, tool list, few-shot block, multi-turn history) | SGLang | Radix-tree automatic prefix cache; also strong for JSON, regex and grammar-constrained output and agent loops |
| NVIDIA-only, maximum throughput or lowest latency, the model has a supported build, a compile step is acceptable | TensorRT-LLM | Compiled engines, FP8 and FP4, in-flight batching, disaggregated prefill and generation |
| CPU, Apple silicon, laptop, edge device, single user | llama.cpp (GGUF) | Small footprint formats, no GPU needed |
| Dev box, one user, quick local trial | a local runner (for example Ollama) | Not for multi-user production traffic |
| Existing deployment on an engine now in maintenance mode | keep, plan migration | Do not start new deployments on it; migrate to vLLM or SGLang |
| One server must front LLMs together with vision or audio models, or ensembles | an inference server that hosts several backends | Pick it for orchestration, not for LLM speed |

Rules of thumb:

- Start with vLLM unless the workload clearly matches a row above. Switching engines later is cheap because the API is OpenAI-compatible.
- Do not pick an engine from a vendor throughput headline. Replay your own prompt mix (length distribution, shared-prefix ratio) with `scripts/bench_endpoint.py` against two candidates and compare TTFT P95 and tokens per second at the same concurrency.
- Prefix sharing is the main reason an engine wins on agent and RAG traffic. Measure the prefix-cache hit rate before concluding anything.

## vLLM minimal launches

```bash
# 7B-13B on one GPU
vllm serve <model-id> --gpu-memory-utilization 0.9 --max-model-len 8192 --port 8000

# 30B-70B across GPUs (tensor parallel size must divide the attention heads; use powers of two)
vllm serve <model-id> --tensor-parallel-size 4 --gpu-memory-utilization 0.9 --port 8000

# production extras: prefix caching (on by default in recent releases; confirm), metrics at /metrics on the serve port
vllm serve <model-id> --enable-prefix-caching --host 0.0.0.0 --port 8000
```

Query with any OpenAI client by setting `base_url=http://HOST:8000/v1` and a dummy key. Health: `GET /health`; model list: `GET /v1/models`.

## SGLang minimal launch

```bash
python -m sglang.launch_server --model-path <model-id> --port 30000            # radix prefix cache on by default
python -m sglang.launch_server --model-path <model-id> --tp 4 --port 30000     # multi-GPU
```

OpenAI-compatible at `/v1`. Constrained output (JSON schema, regex, EBNF) is a per-request parameter; see [constrained-decoding.md](constrained-decoding.md). Choose it over vLLM when system prompts, tool definitions or few-shot examples are repeated across requests; for simple one-shot generation without shared prefix the two are close, so keep the more mature one.

## TensorRT-LLM (optional, NVIDIA only)

Use when the target is NVIDIA data-center GPUs, the model architecture has a supported build and you need the last increment of throughput or latency. Costs: a heavier build and compile step, pinned CUDA and TensorRT versions, narrower model support than vLLM.

- Serving: `trtllm-serve <model-id> --tp_size 4 --max_batch_size 256 --max_num_tokens 4096` exposes OpenAI-compatible chat completions. A compiled engine can be served with the same chat-completions API so clients do not change.
- Quantization: FP8 on Hopper and newer, FP4 on Blackwell-class only after checking your exact SKU (see [export.md](export.md) on a Blackwell-class edge board where FP4 was slower than FP8). INT4 weights-only for memory.
- Parallelism: tensor, pipeline, expert (mixture-of-experts), multi-node.
- Disaggregated serving: separate prefill workers (compute-bound, long prompts) from generation workers (memory-bound) when long prompts hurt decode latency of other users. Adds operational complexity; try chunked prefill first.
- Multi-adapter serving: many LoRA adapters over one base model.
- Pin versions: engines compiled for one TensorRT-LLM and CUDA version do not load on another.

## llama.cpp (CPU, edge, Apple silicon)

Use GGUF files, built from your merged checkpoint (see [export.md](export.md)). For raw-prompt tests use the completion binary rather than the chat-first CLI; the chat CLI re-templates prompts and may wait on stdin.

## Hardware sizing (rule of thumb, bf16 weights, verify with the memory math)

| Model size | Practical minimum |
|---|---|
| 7B-13B | one 24 GB GPU (quantized) or one 40-80 GB GPU |
| 30B-40B | two 40 GB GPUs with tensor parallelism, or one 80 GB GPU quantized |
| 70B and up | four 40 GB or two 80 GB GPUs; or one 40-80 GB GPU with 4-bit weights and a short context |

KV cache grows with context length and concurrency; the table assumes modest context. Recompute with [quantization.md](quantization.md) for your numbers.
