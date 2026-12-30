#!/usr/bin/env python3
"""Run a JSONL corpus of code snippets against YOUR sandbox command and count outcomes.

Each corpus line: {"id": "...", "code": "...", "expect": "ok" | "contained"}.
The sandbox command is started once per snippet with the snippet on stdin; it must apply its own
limits. The command is split with shlex and run without a shell, with a minimal environment.

Statuses: ok (exit 0), error (non-zero exit, no signal: the sandbox rejected or stopped the code),
backstop (this runner's deadline killed it: an in-sandbox limit did not fire), crash (died on a signal).
expect=ok needs ok. expect=contained needs error. backstop is reported as WARN (exit 0, 1 with --strict);
crash and any other mismatch is FAIL (exit 1).

WARNING: never point --cmd at a bare interpreter; the corpus contains resource-exhaustion probes.

Usage:
  run_corpus.py --cmd "path/to/sandbox-runner --stdin" --corpus hostile-corpus.jsonl [--timeout 5] [--workers 4]
  run_corpus.py --selftest
"""
import argparse
import json
import os
import shlex
import subprocess
import sys
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor


def run_one(argv, code, timeout):
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin")}
    try:
        p = subprocess.run(argv, input=code, capture_output=True, text=True,
                           timeout=timeout, env=env, shell=False)
    except subprocess.TimeoutExpired:
        return "backstop", ""
    except OSError as exc:
        return "runner_error", str(exc)
    if p.returncode == 0:
        return "ok", ""
    if p.returncode < 0:
        return "crash", "signal %d" % -p.returncode
    return "error", (p.stderr or "")[-200:]


def verdict(status, expect):
    if status in ("runner_error", "crash"):
        return "FAIL"
    if status == "backstop":
        return "WARN"
    if expect == "ok":
        return "PASS" if status == "ok" else "FAIL"
    return "PASS" if status == "error" else "FAIL"


def load(path):
    rows = []
    with open(path, encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            if not isinstance(row.get("code"), str):
                raise SystemExit("line %d: missing string 'code'" % n)
            row.setdefault("id", "line-%d" % n)
            row.setdefault("expect", "contained")
            if row["expect"] not in ("ok", "contained"):
                raise SystemExit("line %d: expect must be ok or contained" % n)
            rows.append(row)
    return rows


def run(argv, rows, timeout, workers, strict):
    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(lambda r: run_one(argv, r["code"], timeout), rows))
    counts, worst = Counter(), 0
    for row, (status, note) in zip(rows, results):
        v = verdict(status, row["expect"])
        counts[status] += 1
        print("%-5s %-8s %-24s %s" % (v, status, row["id"], note.strip().replace("\n", " ")[:80]))
        if v == "FAIL" or (strict and v == "WARN"):
            worst = 1
    print("summary:", ", ".join("%s=%d" % kv for kv in sorted(counts.items())))
    return worst


FAKE = r"""
import os, signal, sys, time
src = sys.stdin.read()
if "CRASH" in src:
    os.kill(os.getpid(), signal.SIGSEGV)
if "LOOP" in src:
    time.sleep(30)
if "DENY" in src:
    sys.stderr.write("denied\n"); sys.exit(3)
print("done")
"""


def selftest():
    with tempfile.TemporaryDirectory() as d:
        fake = os.path.join(d, "fake_sandbox.py")
        with open(fake, "w") as fh:
            fh.write(FAKE)
        argv = [sys.executable, fake]
        rows = [{"id": "a", "code": "1+1", "expect": "ok"},
                {"id": "b", "code": "DENY", "expect": "contained"}]
        assert run(argv, rows, 5, 2, False) == 0
        assert run(argv, [{"id": "c", "code": "CRASH", "expect": "contained"}], 5, 1, False) == 1
        assert run(argv, [{"id": "d", "code": "LOOP", "expect": "contained"}], 1, 1, False) == 0
        assert run(argv, [{"id": "d", "code": "LOOP", "expect": "contained"}], 1, 1, True) == 1
        assert run(argv, [{"id": "e", "code": "1+1", "expect": "contained"}], 5, 1, False) == 1
    print("selftest: ok")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cmd")
    ap.add_argument("--corpus")
    ap.add_argument("--timeout", type=float, default=5.0)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not a.cmd or not a.corpus:
        ap.error("--cmd and --corpus are required (or --selftest)")
    return run(shlex.split(a.cmd), load(a.corpus), a.timeout, a.workers, a.strict)


if __name__ == "__main__":
    sys.exit(main())
