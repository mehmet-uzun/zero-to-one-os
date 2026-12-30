#!/usr/bin/env python3
"""Evaluator: test pass rate from pytest or unittest output. Prints pass_rate (0-1).

  eval_pass_rate.py --cmd "pytest tests/ -q --tb=no"
"""
import argparse, re, subprocess, sys

p = argparse.ArgumentParser()
p.add_argument("--cmd", required=True)
a = p.parse_args()
r = subprocess.run(a.cmd, shell=True, capture_output=True, text=True, timeout=900)
out = r.stdout + "\n" + r.stderr
g = lambda pat: int(m.group(1)) if (m := re.search(pat, out)) else 0
passed, failed, errors = g(r"(\d+) passed"), g(r"(\d+) failed"), g(r"(\d+) errors?")
total = passed + failed + errors
if total == 0 and (m := re.search(r"Ran (\d+) tests?", out)):
    total = int(m.group(1))
    failed = g(r"failures=(\d+)") + g(r"errors=(\d+)")
    passed = total - failed
if total == 0:
    sys.exit("could not parse test counts:\n" + out[-400:])
print(f"pass_rate: {passed / total:.4f}")
print(f"passed: {passed}")
print(f"total: {total}")
