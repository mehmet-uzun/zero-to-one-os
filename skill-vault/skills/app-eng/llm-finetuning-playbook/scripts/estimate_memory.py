#!/usr/bin/env python3
"""Rough training memory estimate: weights + optimizer + gradients + activations (planning only).

Usage:
  python3 estimate_memory.py --params-b 8 --method lora            # 8B-class LoRA in bf16
  python3 estimate_memory.py --params-b 70 --method qlora --activations-gb 6 --checkpointing
Methods: full, lora, qlora. Optimizer: adamw (fp32 states, 8 bytes per trainable param) or adamw8bit (about 2).
Adapter size is approximated as --adapter-fraction of the base (default 0.5 percent) for lora and qlora.
Activations are not derivable from parameter count; pass --activations-gb from a short real run
(checkpointing applies a 30 percent saving). Real-world 4-bit anchor: add about 15 percent over the idealized
weights term for quantization constants and runtime overhead.
Standard library only; prints JSON.
"""
import argparse
import json

BYTES = {"fp32": 4.0, "bf16": 2.0, "fp16": 2.0, "int8": 1.0, "int4": 0.5}


def estimate(params_b, method, optim="adamw", activations_gb=0.0, checkpointing=False, adapter_fraction=0.005, dtype="bf16"):
    params = params_b * 1e9
    weight_dtype = "int4" if method == "qlora" else dtype
    weights = params * BYTES[weight_dtype] / 1e9
    trainable = params if method == "full" else params * adapter_fraction
    opt_bytes = 8.0 if optim == "adamw" else 2.0
    optimizer = trainable * opt_bytes / 1e9
    grads = trainable * BYTES["bf16"] / 1e9
    acts = activations_gb * (0.7 if checkpointing else 1.0)
    total = weights + optimizer + grads + acts
    return {"method": method, "params_b": params_b, "weights_gb": round(weights, 2), "optimizer_gb": round(optimizer, 2),
            "gradients_gb": round(grads, 2), "activations_gb": round(acts, 2), "total_gb": round(total, 2),
            "note": "planning estimate; leave headroom and confirm with a short real run"}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--params-b", type=float, required=True, help="parameters in billions")
    ap.add_argument("--method", choices=["full", "lora", "qlora"], required=True)
    ap.add_argument("--optim", choices=["adamw", "adamw8bit"], default="adamw")
    ap.add_argument("--dtype", choices=["bf16", "fp16", "fp32"], default="bf16")
    ap.add_argument("--activations-gb", type=float, default=0.0)
    ap.add_argument("--checkpointing", action="store_true")
    ap.add_argument("--adapter-fraction", type=float, default=0.005)
    a = ap.parse_args(argv)
    print(json.dumps(estimate(a.params_b, a.method, a.optim, a.activations_gb, a.checkpointing, a.adapter_fraction, a.dtype), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
