#!/usr/bin/env python3
"""Smoke-test gate for an exported or quantized model: compare pre-export and post-export outputs.

Inputs are JSONL files with rows {"task_id": "...", "output": "..."} produced with identical
deterministic decoding (temperature 0, fixed seed) before and after export.
  --mode lossless : byte/string match is the gate (16-bit merge).
  --mode graded   : lossy export; the gate is grader verdict agreement. --verdicts is JSONL with
                    rows {"task_id": "...", "pre_pass": bool, "post_pass": bool}, produced by running the
                    project's real graders on both outputs. Byte differences are only logged.
Exit 0 when every task passes the gate, 1 otherwise, 2 on input errors. Standard library only.
"""
import argparse
import json
import sys


def read_jsonl(path):
    rows = {}
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
                rows[str(row["task_id"])] = row
            except (ValueError, KeyError) as exc:
                raise SystemExit("%s line %d: bad row (%s)" % (path, n, exc))
    return rows


def compare(pre, post, mode, verdicts=None):
    report = []
    for tid, prow in pre.items():
        if tid not in post:
            report.append({"task_id": tid, "match": False, "reason": "missing in post"})
            continue
        a, b = str(prow["output"]).strip(), str(post[tid]["output"]).strip()
        byte_match = a == b
        if mode == "lossless":
            match, reason = byte_match, "" if byte_match else "byte diff"
        else:
            v = (verdicts or {}).get(tid)
            if v is None:
                match, reason = False, "no verdict row"
            else:
                match = bool(v["pre_pass"]) == bool(v["post_pass"])
                reason = "" if match else "verdict flipped (pre=%s post=%s)" % (v["pre_pass"], v["post_pass"])
        report.append({"task_id": tid, "match": match, "byte_match": byte_match, "reason": reason,
                       "pre": a[:200], "post": b[:200]})
    return report


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pre", required=True)
    ap.add_argument("--post", required=True)
    ap.add_argument("--mode", choices=["lossless", "graded"], required=True)
    ap.add_argument("--verdicts")
    args = ap.parse_args(argv)
    if args.mode == "graded" and not args.verdicts:
        print("--verdicts is required for --mode graded", file=sys.stderr)
        return 2
    try:
        pre, post = read_jsonl(args.pre), read_jsonl(args.post)
        verdicts = read_jsonl(args.verdicts) if args.verdicts else None
    except (OSError, SystemExit) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    if not pre:
        print("no rows in --pre", file=sys.stderr)
        return 2
    report = compare(pre, post, args.mode, verdicts)
    failures = [r for r in report if not r["match"]]
    print(json.dumps({"mode": args.mode, "total": len(report), "failures": len(failures),
                      "byte_matches": sum(1 for r in report if r.get("byte_match"))}, indent=2))
    for r in failures:
        print("MISMATCH %s: %s\n  pre : %s\n  post: %s" % (r["task_id"], r["reason"], r.get("pre", ""), r.get("post", "")))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
