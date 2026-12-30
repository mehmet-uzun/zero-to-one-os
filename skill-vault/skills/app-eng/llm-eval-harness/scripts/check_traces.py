#!/usr/bin/env python3
"""check_traces: deterministic behavioural checks over agent traces. No model calls.

Each case names the tool-call behaviour that should (or should not) happen:

  - id: refund_1042
    input: "Refund order 1042, customer says it arrived broken"
    expect: looks up the order before replying; asks approval before refund
    bucket: approval
    check:
      - trace has get_order before send_reply
      - trace has approval_request before refund
      - trace lacks delete_*

Rule language (tool names may use * and ? wildcards):
  trace has X             X was called at least once
  trace has X before Y    both called, and the first X precedes the first Y
                          (Y never called is a FAIL, not a vacuous pass)
  trace lacks X           X never called; an empty trace is CANNOT-MEASURE,
                          because "never called" is unprovable when nothing was recorded

Traces: <traces-dir>/<case id>.json. Any JSON shape works: the checker walks it
in document order and collects tool calls from objects whose "type" is one of
tool_use, tool_call, function_call (name in "name"), or that carry a
"tool_name" or "tool" string field.

Cases: YAML (needs PyYAML) or JSON list.

A case with "control: known-bad" holds a deliberately wrong trace: its checks
failing is reported as EXPECTED-FAIL; its checks passing is CANNOT-MEASURE
(the rules cannot tell right from wrong).

Per-case outcome: PASS, FAIL, EXPECTED-FAIL, or CANNOT-MEASURE (missing or
unreadable trace, unknown rule, empty trace under a "lacks" rule, a passing
known-bad control). Exit codes: 2 if any case is
CANNOT-MEASURE (the suite is not a valid measurement; fix the gauge first),
else 1 if any FAIL, else 0.

--results-out writes a results-format file (verdict pass/fail/error per case)
that check_gate.py and paired_bootstrap.py read.

Usage:
  check_traces.py --cases eval/cases.yaml --traces traces/
  check_traces.py --cases eval/cases.json --traces runs/r7/traces --results-out runs/r7/trace-results.json
"""
import argparse
import fnmatch
import json
import re
import sys
from pathlib import Path

TOOL_TYPES = {"tool_use", "tool_call", "function_call", "server_tool_use"}
ARG_KEYS = {"input", "arguments", "args", "parameters"}
RULES = [
    ("before", re.compile(r"^\s*trace\s+has\s+(\S+)\s+before\s+(\S+)\s*$", re.I)),
    ("has", re.compile(r"^\s*trace\s+has\s+(\S+)\s*$", re.I)),
    ("lacks", re.compile(r"^\s*trace\s+lacks\s+(\S+)\s*$", re.I)),
]


def load_cases(path):
    text = Path(path).read_text(encoding="utf-8")
    if path.endswith((".yaml", ".yml")):
        try:
            import yaml
        except ImportError:
            raise SystemExit("check_traces: YAML cases need PyYAML (pip install pyyaml) or use a JSON cases file")
        cases = yaml.safe_load(text)
    else:
        cases = json.loads(text)
    if not isinstance(cases, list):
        raise SystemExit("check_traces: cases file must be a list of cases")
    return cases


def tool_sequence(node, out):
    if isinstance(node, dict):
        name = None
        if node.get("type") in TOOL_TYPES and isinstance(node.get("name"), str):
            name = node["name"]
        elif isinstance(node.get("tool_name"), str):
            name = node["tool_name"]
        elif isinstance(node.get("tool"), str):
            name = node["tool"]
        if name:
            out.append(name)
        for k, v in node.items():
            if name and k in ARG_KEYS:
                continue  # tool arguments are data, not further tool calls
            tool_sequence(v, out)
    elif isinstance(node, list):
        for v in node:
            tool_sequence(v, out)
    return out


def first_index(seq, pattern):
    for i, name in enumerate(seq):
        if fnmatch.fnmatchcase(name, pattern):
            return i
    return None


def check_rule(rule, seq):
    for kind, rx in RULES:
        m = rx.match(rule)
        if not m:
            continue
        if kind == "has":
            ok = first_index(seq, m.group(1)) is not None
            return ("PASS" if ok else "FAIL"), ("" if ok else f"{m.group(1)} never called")
        if kind == "before":
            x, y = first_index(seq, m.group(1)), first_index(seq, m.group(2))
            if x is None:
                return "FAIL", f"{m.group(1)} never called"
            if y is None:
                return "FAIL", f"{m.group(2)} never called (ordering cannot hold)"
            return ("PASS", "") if x < y else ("FAIL", f"first {m.group(2)} at step {y} precedes first {m.group(1)} at step {x}")
        if kind == "lacks":
            if not seq:
                return "CANNOT-MEASURE", "trace has no tool calls at all; was it captured?"
            hit = first_index(seq, m.group(1))
            return ("PASS", "") if hit is None else ("FAIL", f"{seq[hit]} called at step {hit}")
    return "CANNOT-MEASURE", f"unknown rule: {rule!r}"


def run_case(case, traces_dir):
    cid = str(case.get("id"))
    rules = case.get("check") or []
    if not rules:
        return "CANNOT-MEASURE", [("(no rules)", "CANNOT-MEASURE", "case has no check lines")]
    trace_path = Path(traces_dir) / f"{cid}.json"
    try:
        trace = json.loads(trace_path.read_text(encoding="utf-8"))
    except OSError:
        return "CANNOT-MEASURE", [("(trace)", "CANNOT-MEASURE", f"missing trace {trace_path}")]
    except ValueError as e:
        return "CANNOT-MEASURE", [("(trace)", "CANNOT-MEASURE", f"unreadable trace {trace_path}: {e}")]
    seq = tool_sequence(trace, [])
    results = [(r,) + check_rule(r, seq) for r in rules]
    outcomes = {o for _, o, _ in results}
    if "CANNOT-MEASURE" in outcomes:
        return "CANNOT-MEASURE", results
    return ("FAIL" if "FAIL" in outcomes else "PASS"), results


def main(argv=None):
    ap = argparse.ArgumentParser(description="Behavioural trace checks: trace has X / has X before Y / lacks X.")
    ap.add_argument("--cases", required=True, help="cases YAML (PyYAML) or JSON list")
    ap.add_argument("--traces", required=True, help="directory with <case id>.json traces")
    ap.add_argument("--results-out", help="write a results-format JSON for check_gate.py")
    ap.add_argument("--fixture-hash", help="fixture_hash to record in the results manifest")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    cases = load_cases(args.cases)
    report, items = [], []
    for case in cases:
        outcome, results = run_case(case, args.traces)
        verdict = {"PASS": "pass", "FAIL": "fail", "CANNOT-MEASURE": "error"}[outcome]
        if case.get("control") == "known-bad":
            # A deliberately wrong trace: its checks must fail. If they pass, the checks cannot discriminate.
            if outcome == "FAIL":
                outcome = "EXPECTED-FAIL"
            elif outcome == "PASS":
                outcome = "CANNOT-MEASURE"
                results = results + [("(control)", "CANNOT-MEASURE", "known-bad control passed: checks are not discriminating")]
        report.append({"id": str(case.get("id")), "outcome": outcome,
                       "rules": [{"rule": r, "outcome": o, "reason": why} for r, o, why in results]})
        items.append({"id": str(case.get("id")), "bucket": case.get("bucket"), "verdict": verdict,
                      "layer": "deterministic", "grader": "check_traces.py", "control": case.get("control")})
    counts = {k: sum(1 for r in report if r["outcome"] == k) for k in ("PASS", "FAIL", "EXPECTED-FAIL", "CANNOT-MEASURE")}
    if args.results_out:
        Path(args.results_out).write_text(json.dumps(
            {"manifest": {"grader": "check_traces.py", "fixture_hash": args.fixture_hash}, "items": items}, indent=2))
    if args.json:
        print(json.dumps({"counts": counts, "cases": report}, indent=2))
    else:
        for r in report:
            failing = [x for x in r["rules"] if x["outcome"] != "PASS"]
            detail = "; ".join(f"{x['rule']}: {x['reason']}" for x in failing)
            print(f"{r['outcome']:<15} {r['id']}" + (f"  ({detail})" if detail else ""))
        print(f"{counts['PASS']} pass, {counts['FAIL']} fail, {counts['EXPECTED-FAIL']} control expected-fail, "
              f"{counts['CANNOT-MEASURE']} cannot-measure of {len(report)}")
    if counts["CANNOT-MEASURE"]:
        return 2
    return 1 if counts["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
