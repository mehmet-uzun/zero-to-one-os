#!/usr/bin/env python3
"""Evaluator: wall-clock time of a command. Prints p50_ms, p95_ms.
Fixed ground truth: lock this file with `experiment.py init --lock`.

  eval_speed.py --cmd "python src/app.py --bench" [--runs 5] [--warmup 1]
"""
import argparse, statistics, subprocess, sys, time

p = argparse.ArgumentParser()
p.add_argument("--cmd", required=True)
p.add_argument("--runs", type=int, default=5)
p.add_argument("--warmup", type=int, default=1)
a = p.parse_args()
for _ in range(a.warmup):
    subprocess.run(a.cmd, shell=True, capture_output=True, timeout=300)
ts = []
for i in range(a.runs):
    t0 = time.perf_counter()
    r = subprocess.run(a.cmd, shell=True, capture_output=True, timeout=300)
    ts.append((time.perf_counter() - t0) * 1000)
    if r.returncode != 0:
        sys.exit(f"run {i + 1} failed (exit {r.returncode}): {r.stderr.decode()[:200]}")
ts.sort()
print(f"p50_ms: {statistics.median(ts):.2f}")
print(f"p95_ms: {ts[min(len(ts) - 1, int(len(ts) * 0.95))]:.2f}")
print(f"runs: {a.runs}")
