# Troubleshooting

Commands use vLLM syntax; the same causes apply to other engines. Verify flag names with `--help`.

## Out of memory

### During model load

Cause: weights plus KV cache reservation exceed VRAM. Try in order:

1. `--gpu-memory-utilization 0.7` (then 0.75, 0.8).
2. `--max-model-len 4096` instead of the model maximum.
3. Quantize (`--quantization awq` with a matching pre-quantized model, or `fp8` on supported GPUs).
4. Split across GPUs: `--tensor-parallel-size 2`.
5. `--max-num-seqs 128` (default is usually 256).

### During inference

Cause: KV cache fills as sequences grow. Lower the memory fraction (0.85), lower concurrent sequences (64), cap `max_tokens` in the client.

### With a quantized model

Cause: flag does not match the artifact, or the wrong dtype. Pass the matching `--quantization` value, try `--dtype float16`, read `quantization_config` in the model's `config.json`.

## Performance

### Low throughput

1. `watch -n 1 nvidia-smi`; utilization below 80 percent means the batch is too small: raise `--max-num-seqs`, confirm the client sends concurrent requests.
2. Memory at 100 percent but compute idle: reduce `--max-model-len`.
3. Enable prefix caching and chunked prefill.
4. Tensor-parallel size must be a power of two that divides the head count.

### High TTFT

- Long prompts: chunked prefill. Repeated prompts: prefix caching.
- Queueing under load: look at the waiting-requests metric; lower concurrency per replica or add replicas.
- Model too big for one GPU: tensor parallelism parallelizes prefill.

### Slow decode

Check the model size in the startup log is what you expect. Consider FP8 on supported GPUs, or speculative decoding for long outputs.

## Model loading

| Symptom | Cause and fix |
|---|---|
| model not found | wrong repo id (check exact case); gated model needs a login or token in the environment; custom architecture needs `--trust-remote-code` (this executes code from the model repo: pin the revision and read it first) |
| tokenizer not found | download tokenizer files first, or point to a local directory that contains them |
| flash attention import error | install the matching wheel for your CUDA and torch, or use the engine's fallback attention backend |

## Network

- Connection refused: server not up (`curl http://HOST:8000/health`), bound to localhost only (use `--host 0.0.0.0` behind a firewall or auth proxy, never unauthenticated on the internet), port in use (`lsof -i :8000`), firewall.
- Slow over the network: raise client timeouts (long generations take minutes), use connection pooling and retries with backoff, check latency to the server.

## Quantization problems

- "format not supported": pass the right `--quantization` value (awq, gptq, fp8) and check the model card.
- Poor quality after quantization: confirm the artifact really is quantized as claimed; try a less aggressive method or FP8; compare against the unquantized model on your task eval, not by eyeballing; for long-context, code and math switch to FP8 or W8A8.
- Raising temperature does not fix a quantization quality problem; do not paper over it.

## Distributed serving

- Init failed: same master address and port on all nodes, unique rank per node, same world size; ports reachable (`nc -zv NODE PORT`).
- NCCL errors: set `NCCL_DEBUG=INFO`, `NCCL_SOCKET_IFNAME=<interface>`, raise the timeout; as a debugging step only, disable peer-to-peer (`NCCL_P2P_DISABLE=1`) and expect lower speed.
- Mixed GPU models or uneven interconnect cause stalls; keep replicas homogeneous.

## Debugging commands

```bash
export VLLM_LOGGING_LEVEL=DEBUG
nvidia-smi --query-gpu=memory.used,memory.free,utilization.gpu --format=csv -l 1
curl -s http://localhost:8000/v1/models
curl -s http://localhost:8000/v1/completions -H "Content-Type: application/json" \
  -d '{"model":"<model-id>","prompt":"Hello","max_tokens":10}'
vllm --version; python3 -c "import vllm; print(vllm.__version__)"
```

Bug report bundle: debug log, `nvidia-smi` output, engine and driver versions, the full launch command, expected vs actual behavior. Strip tokens and private prompts first.
