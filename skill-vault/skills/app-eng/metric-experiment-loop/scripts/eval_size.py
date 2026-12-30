#!/usr/bin/env python3
"""Evaluator: size in bytes of a file or directory, after an optional build.
Prints size_bytes.

  eval_size.py --path dist/main.js [--build "npm run build"]
"""
import argparse, os, subprocess, sys

p = argparse.ArgumentParser()
p.add_argument("--path", required=True)
p.add_argument("--build")
a = p.parse_args()
if a.build:
    r = subprocess.run(a.build, shell=True, capture_output=True, text=True, timeout=900)
    if r.returncode != 0:
        sys.exit(f"build failed: {r.stderr[-300:]}")
if os.path.isfile(a.path):
    size = os.path.getsize(a.path)
elif os.path.isdir(a.path):
    size = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(a.path) for f in fs)
else:
    sys.exit(f"not found: {a.path}")
print(f"size_bytes: {size}")
