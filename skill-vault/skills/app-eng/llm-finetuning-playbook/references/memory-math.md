# Memory math

Planning worksheet: will this size class, method and batch fit? It is an estimate, not a guarantee; leave headroom. Models are described by size class only.

Total footprint is approximately weights + optimizer states + gradients + activations, plus a near-zero term for LoRA adapters.

## 1. Weights

Parameters x bytes per parameter.

| dtype | bytes per parameter |
|---|---|
| fp32 | 4 |
| bf16 or fp16 | 2 |
| int8 | 1 |
| int4 (QLoRA NF4) | 0.5 |

The formula is the same for every method but the dtype differs, so the number differs: 8B-class LoRA in bf16 is about 16 GB of weights; the same model under 4-bit QLoRA is about 4 GB. Never reuse the weight number from one method for another.

## 2. Optimizer states

Only for trainable parameters. Full fine-tuning pays for every weight; LoRA and QLoRA only for adapters (negligible regardless of base size).

| Optimizer | bytes per trainable parameter |
|---|---|
| AdamW, fp32 states | 8 (momentum 4 + variance 4) |
| AdamW 8-bit | about 2 |

## 3. Gradients

Compute precision, usually bf16 at 2 bytes, for trainable parameters only.

## 4. Activations

Hardest to pin down: scales with batch size, sequence or packing length and architecture. Two levers matter more than precise estimation:

- Gradient checkpointing saves roughly 30 percent of the activation term at the cost of recompute.
- Sequence or packing length is a more direct lever than batch size.

## 5. Adapter overhead

A rank-r adapter on a linear layer adds r x (in + out) parameters. At rank 1 to 32 (RL) or up to about 256 (large SFT) it is a small fraction of a percent of the base; round to zero unless the rank is unusually high.

## Worked examples

```python
# 8B-class LoRA bf16
params = 8e9; weights_gb = params * 2 / 1e9; total = weights_gb + 0.2      # about 16 GB + activations
# 8B-class QLoRA
weights_gb = params * 0.5 / 1e9                                              # about 4 GB + activations
# 70B-class QLoRA
weights_gb = 70e9 * 0.5 / 1e9                                                # about 35 GB idealized
```

For 70B-class QLoRA treat about 40 GB as the real-world anchor once quantization constants and runtime overhead are in; bf16 weights alone would be about 140 GB. A plan that lands far above or below the anchor for the same class and method means dtype or method is wrong in your sums.

Online RL (GRPO) is heavier than SFT or DPO at the same size: policy, a reference model for the KL term, and a generation engine sampling many completions per prompt must all fit, see [grpo-rlvr.md](grpo-rlvr.md).

## Using the numbers

1. Pick the size class and method (catalog and recipes).
2. Sum weights + optimizer + gradients for that combination.
3. Add activations (apply the checkpointing saving if enabled).
4. Compare against the closest anchor above. A large gap from an anchor means recheck inputs before concluding the hardware cannot work.
5. Confirm with a short real run and record the observed peak. Some shared-memory and unified-memory machines break the naive estimate (transient load peaks, misleading monitor readings, thermal throttling); trust measured peak over arithmetic there. A QLoRA load that runs out of memory is not proof the model does not fit: dequantization buffers spike transiently during load; try bf16 LoRA or a smaller context before concluding.

`scripts/estimate_memory.py` implements steps 1 to 3 for a quick estimate.
