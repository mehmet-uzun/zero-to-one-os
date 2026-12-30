#!/usr/bin/env python3
"""Run each probe file under a reference and a new implementation, classify the difference.

Usage:
  diff_probe.py --ref "python3 {file}" --new "mytool run {file}" --probes probes/ [--glob "*.py"]
                [--timeout 10] [--log divergences.md] [--json out.json] [--record]
Commands are split with shlex and run as argument lists (no shell). {file} is replaced by the probe path.
Run probes only locally or in a sandbox: they execute under the reference implementation.
Exit 0 all equal, 1 any divergence, 2 usage error.
"""
import argparse
import json
import shlex
import subprocess
import sys
from pathlib import Path


def run(template, path, timeout):
    argv = [p.replace("{file}", str(path)) for p in shlex.split(template)]
    try:
        r = subprocess.run(argv, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
        return {"code": r.returncode, "out": r.stdout.strip(), "err": r.stderr.strip().splitlines()[-1:] or [""]}
    except subprocess.TimeoutExpired:
        return {"code": "timeout", "out": "", "err": [""]}
    except OSError as e:
        return {"code": "spawn-error", "out": "", "err": [str(e)]}


def classify(ref, new):
    if ref["code"] == new["code"] and ref["out"] == new["out"]:
        return "same"
    ref_ok, new_ok = ref["code"] == 0, new["code"] == 0
    if ref_ok and new_ok:
        return "SILENT-DIVERGENCE"  # same code, different answer: worst kind
    if ref_ok and not new_ok:
        return "clean-error"  # new implementation refuses or crashes: recoverable
    if not ref_ok and new_ok:
        return "SILENT-DIVERGENCE"  # reference raises, new accepts
    return "error-differs"  # both fail, different type, message or output


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True)
    ap.add_argument("--new")
    ap.add_argument("--probes", required=True)
    ap.add_argument("--glob", default="*")
    ap.add_argument("--timeout", type=float, default=10.0)
    ap.add_argument("--log")
    ap.add_argument("--json")
    ap.add_argument("--record", action="store_true", help="write <probe>.expected from the reference output")
    a = ap.parse_args(argv)
    files = sorted(p for p in Path(a.probes).glob(a.glob) if p.is_file() and p.suffix != ".expected")
    if not files or (not a.new and not a.record):
        print("need probes and --new (or --record)", file=sys.stderr)
        return 2
    results = []
    for f in files:
        ref = run(a.ref, f, a.timeout)
        if a.record:
            f.with_suffix(f.suffix + ".expected").write_text(f"{ref['code']}\n{ref['out']}\n", encoding="utf-8")
            if not a.new:
                continue
        new = run(a.new, f, a.timeout)
        results.append({"probe": f.name, "class": classify(ref, new), "ref": ref, "new": new})
    order = {"SILENT-DIVERGENCE": 0, "error-differs": 1, "clean-error": 2, "same": 3}
    results.sort(key=lambda r: order[r["class"]])
    for r in results:
        print(f"{r['class']:18s} {r['probe']}")
    bad = [r for r in results if r["class"] != "same"]
    print(f"{len(results)} probes, {len(bad)} differ, {sum(r['class']=='SILENT-DIVERGENCE' for r in results)} silent")
    if a.json:
        Path(a.json).write_text(json.dumps(results, indent=1), encoding="utf-8")
    if a.log:
        lines = ["# Divergences", "", "Silent divergences first. Fill `Likelihood` and `Workaround` by hand.", ""]
        for r in bad:
            lines += [f"## {r['probe']}: {r['class']}", "", f"- Reference: exit {r['ref']['code']}, `{r['ref']['out'][:200]}`",
                      f"- New: exit {r['new']['code']}, `{r['new']['out'][:200]}`, {r['new']['err'][0][:200]}",
                      "- Likelihood: ", "- Workaround or fix: ", ""]
        Path(a.log).write_text("\n".join(lines), encoding="utf-8")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
