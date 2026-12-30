#!/usr/bin/env python3
"""regex-builder harness: test a Python `re` pattern against match / no-match cases.

Every case runs in a child process with a timeout, so catastrophic backtracking
shows up as TIMEOUT instead of hanging the session. Prints a markdown table
(input, expected, actual, result, matched text, groups), a TP/TN/FP/FN summary,
a ReDoS timing probe with adversarial inputs of at least 1000 characters, and a
static nested-quantifier check. Exit 0 = all cases pass and no ReDoS finding,
1 = a case failed or the probe flagged super-linear time, 2 = usage or compile error.

Case file (JSON):
  {
    "pattern": "^(?P<year>[0-9]{4})-(?P<month>0[1-9]|1[0-2])$",
    "flags": ["IGNORECASE"],              # or "im"; optional
    "mode": "search",                     # search | match | fullmatch | findall
    "cases": [
      {"input": "2024-07", "expect": true, "groups": {"year": "2024", "month": "07"}},
      {"input": "2024-13", "expect": false},
      {"input": "x 2024-07", "expect": true, "match": "2024-07"},
      {"input": "a1b22", "expect": ["1", "22"]}          # findall mode: list of matches
    ],
    "redos": {"length": 5000, "inputs": ["custom", {"repeat": "ab", "times": 3000, "suffix": "!"}]}
  }

Usage:
  regex_test.py CASES.json [--timeout 2] [--redos-length 5000] [--no-redos] [--json]
  regex_test.py --pattern P [--flags im] [--mode fullmatch] --match S ... --no-match S ...
  regex_test.py --selftest
Python 3.8+ standard library only.
"""
import argparse
import json
import math
import re
import subprocess
import sys
import time

FLAG_NAMES = {
    "I": re.IGNORECASE, "IGNORECASE": re.IGNORECASE,
    "M": re.MULTILINE, "MULTILINE": re.MULTILINE,
    "S": re.DOTALL, "DOTALL": re.DOTALL,
    "X": re.VERBOSE, "VERBOSE": re.VERBOSE,
    "A": re.ASCII, "ASCII": re.ASCII,
    "U": re.UNICODE, "UNICODE": re.UNICODE,
}
MODES = ("search", "match", "fullmatch", "findall")
MIN_REDOS_LENGTH = 1000
SLOW_SECONDS = 0.1      # below this, growth ratios are noise
GROWTH_FLAG = 3.0       # doubling the input more than triples the time: super-linear


# ---------------------------------------------------------------- helpers
def parse_flags(spec):
    if not spec:
        return 0
    items = spec if isinstance(spec, list) else ([spec] if len(spec) > 1 and spec.upper() in FLAG_NAMES else list(spec))
    value = 0
    for item in items:
        key = str(item).upper()
        if key not in FLAG_NAMES:
            raise ValueError(f"unknown flag {item!r}; use one of {sorted(set(FLAG_NAMES))}")
        value |= FLAG_NAMES[key]
    return value


def flag_label(value):
    names = [n for n in ("IGNORECASE", "MULTILINE", "DOTALL", "VERBOSE", "ASCII") if value & FLAG_NAMES[n]]
    return "|".join(names) or "none"


def short(text, width=40):
    r = repr(text)
    if len(r) > width:
        r = r[: width - 12] + f"...'(len {len(text)})"
    return r.replace("|", "\\|")


def build_input(spec):
    if isinstance(spec, str):
        return spec
    return spec.get("prefix", "") + spec["repeat"] * int(spec["times"]) + spec.get("suffix", "")


# ---------------------------------------------------------------- worker side
def evaluate(pattern, flags, mode, text):
    rx = re.compile(pattern, flags)
    t0 = time.perf_counter()
    if mode == "findall":
        found = [m.group(0) for m in rx.finditer(text)]
        elapsed = time.perf_counter() - t0
        return {"matched": bool(found), "text": found, "named": {}, "positional": [], "elapsed": elapsed}
    m = getattr(rx, mode)(text)
    elapsed = time.perf_counter() - t0
    if not m:
        return {"matched": False, "text": None, "named": {}, "positional": [], "elapsed": elapsed}
    return {"matched": True, "text": m.group(0), "named": m.groupdict(), "positional": list(m.groups()), "elapsed": elapsed}


def worker():
    job = json.loads(sys.stdin.read())
    json.dump(evaluate(job["pattern"], job["flags"], job["mode"], job["input"]), sys.stdout)


def run_isolated(pattern, flags, mode, text, timeout):
    """Run one evaluation in a child process; returns a result dict or {'timeout': True}."""
    job = json.dumps({"pattern": pattern, "flags": flags, "mode": mode, "input": text})
    try:
        proc = subprocess.run([sys.executable, __file__, "--worker"], input=job, capture_output=True,
                              text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"timeout": True, "elapsed": timeout}
    if proc.returncode != 0:
        return {"error": proc.stderr.strip().splitlines()[-1] if proc.stderr.strip() else f"exit {proc.returncode}"}
    return json.loads(proc.stdout)


# ---------------------------------------------------------------- cases
def check_case(case, res, mode):
    expect = case.get("expect")
    exp_pos = bool(expect) if not isinstance(expect, list) else len(expect) > 0
    if res.get("timeout"):
        return exp_pos, None, "TIMEOUT", ["timed out (catastrophic backtracking?)"]
    if "error" in res:
        return exp_pos, None, "ERROR", [res["error"]]
    act_pos = res["matched"]
    problems = []
    if mode == "findall" and isinstance(expect, list) and res["text"] != expect:
        problems.append(f"matches {res['text']!r} != expected {expect!r}")
    if act_pos and "match" in case and res["text"] != case["match"]:
        problems.append(f"matched {res['text']!r} != expected {case['match']!r}")
    groups = case.get("groups")
    if act_pos and isinstance(groups, dict):
        for name, want in groups.items():
            got = res["named"].get(name, "<no such group>")
            if got != want:
                problems.append(f"group {name}={got!r} != {want!r}")
    elif act_pos and isinstance(groups, list) and res["positional"] != groups:
        problems.append(f"groups {res['positional']!r} != {groups!r}")
    verdict = "PASS" if exp_pos == act_pos and not problems else "FAIL"
    return exp_pos, act_pos, verdict, problems


def category(exp_pos, act_pos):
    if act_pos is None:
        return "FN" if exp_pos else "FP"
    return {(True, True): "TP", (False, False): "TN", (False, True): "FP", (True, False): "FN"}[(exp_pos, act_pos)]


def group_text(res):
    if not res or not res.get("matched"):
        return ""
    if res["named"]:
        return " ".join(f"{k}={v!r}" for k, v in res["named"].items())
    if res["positional"]:
        return " ".join(f"{i}={v!r}" for i, v in enumerate(res["positional"], 1))
    return ""


# ---------------------------------------------------------------- static check
def nested_quantifiers(pattern, flags):
    """Count unbounded repeats nested in repeats (Python flavor). Possessive and atomic are safe."""
    try:
        import re._parser as P  # Python 3.11+
        import re._constants as C
    except ImportError:  # pragma: no cover - older Pythons
        import sre_parse as P
        import sre_constants as C
    try:
        tree = P.parse(pattern, flags)
    except Exception:
        return []
    repeats = {C.MAX_REPEAT, C.MIN_REPEAT}
    possessive = getattr(C, "POSSESSIVE_REPEAT", object())
    atomic = getattr(C, "ATOMIC_GROUP", object())
    unbounded = C.MAXREPEAT
    hits = []

    def kids(op, av):
        if op in repeats or op is possessive:
            return [av[2]]
        if op is C.SUBPATTERN:
            return [av[-1]]
        if op is C.BRANCH:
            return list(av[1])
        if op in (C.ASSERT, C.ASSERT_NOT):
            return [av[1]]
        if op is atomic:
            return [av]
        if op is C.GROUPREF_EXISTS:
            return [x for x in av[1:] if x is not None]
        return []

    def walk(seq, outer):
        for op, av in seq:
            inner = outer
            if op in repeats and av[1] > 1:
                if outer is not None and (av[1] == unbounded or outer[1] == unbounded):
                    hits.append(f"{{{outer[0]},{'inf' if outer[1] == unbounded else outer[1]}}} contains "
                                f"{{{av[0]},{'inf' if av[1] == unbounded else av[1]}}}")
                inner = (av[0], av[1]) if outer is None else outer
            if op is possessive or op is atomic:
                continue  # no backtracking into these
            for child in kids(op, av):
                walk(child, inner)

    walk(tree, None)
    return hits


# ---------------------------------------------------------------- ReDoS probe
def adversarial_inputs(cases, length, extra):
    probes = []
    for spec in extra:
        probes.append(("custom", spec))
    positives = [c["input"] for c in cases if c.get("expect") and isinstance(c.get("input"), str) and c["input"]]
    chars = {}
    for s in positives:
        for ch in s:
            chars[ch] = chars.get(ch, 0) + 1
    for ch in sorted(chars, key=lambda c: -chars[c])[:6]:
        for suffix in ("!", "\x00"):
            probes.append((f"{ch!r}*N+{suffix!r}", {"repeat": ch, "times": length, "suffix": suffix}))
    for s in positives[:5]:
        times = max(1, math.ceil(length / len(s)))
        probes.append((f"({s[:12]!r})*k+'!'", {"repeat": s, "times": times, "suffix": "!"}))
    if not probes:
        for ch in ("a", "1", " "):
            probes.append((f"{ch!r}*N+'!'", {"repeat": ch, "times": length, "suffix": "!"}))
    return probes


def halve(spec):
    if isinstance(spec, str):
        return spec[: max(1, len(spec) // 2)]
    return dict(spec, times=max(1, int(spec["times"]) // 2))


def redos_probe(pattern, flags, mode, cases, length, timeout, extra, max_findings=3):
    findings, worst, ran = [], (0.0, ""), 0
    for label, spec in adversarial_inputs(cases, length, extra):
        half = run_isolated(pattern, flags, mode, build_input(halve(spec)), timeout)
        ran += 1
        if half.get("timeout"):
            findings.append(f"{label}: TIMEOUT at half length (>{timeout}s): catastrophic backtracking")
        else:
            full = run_isolated(pattern, flags, mode, build_input(spec), timeout)
            ran += 1
            if full.get("timeout"):
                findings.append(f"{label}: TIMEOUT at full length (>{timeout}s), {half.get('elapsed', 0):.3f}s at half: catastrophic backtracking")
            elif "error" not in full and "error" not in half:
                t_half, t_full = max(half["elapsed"], 1e-6), full["elapsed"]
                if t_full > worst[0]:
                    worst = (t_full, label)
                if t_full > SLOW_SECONDS and t_full / t_half >= GROWTH_FLAG:
                    findings.append(f"{label}: {t_half:.3f}s -> {t_full:.3f}s when input doubles: super-linear backtracking")
        if len(findings) >= max_findings:
            break
    return {"ran": ran, "findings": findings, "worst": worst}


# ---------------------------------------------------------------- driver
def run_suite(spec, timeout=2.0, redos=True, redos_length=5000, out=sys.stdout, as_json=False):
    pattern = spec["pattern"]
    mode = spec.get("mode", "search")
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}")
    flags = parse_flags(spec.get("flags"))
    re.compile(pattern, flags)  # compile errors surface here (exit 2)
    cases = spec.get("cases", [])
    rows, counts, failing = [], {"TP": 0, "TN": 0, "FP": 0, "FN": 0}, 0
    for i, case in enumerate(cases, 1):
        res = run_isolated(pattern, flags, mode, case["input"], timeout)
        exp_pos, act_pos, verdict, problems = check_case(case, res, mode)
        counts[category(exp_pos, act_pos)] += 1
        failing += verdict != "PASS"
        rows.append({"n": i, "input": case["input"], "expected": "match" if exp_pos else "no match",
                     "actual": {None: verdict, True: "match", False: "no match"}[act_pos],
                     "result": verdict, "text": res.get("text"), "groups": group_text(res), "problems": problems})
    redos_cfg = spec.get("redos", {}) or {}
    length = max(MIN_REDOS_LENGTH, int(redos_cfg.get("length", redos_length)))
    probe = redos_probe(pattern, flags, mode, cases, length, timeout, redos_cfg.get("inputs", [])) if redos else None
    static = nested_quantifiers(pattern, flags)
    ok = failing == 0 and not (probe and probe["findings"])
    report = {"flavor": f"Python re {sys.version_info.major}.{sys.version_info.minor}", "pattern": pattern,
              "mode": mode, "flags": flag_label(flags), "rows": rows, "counts": counts, "failing": failing,
              "redos": probe, "redos_length": length, "static_warnings": static, "ok": ok}
    if as_json:
        json.dump(report, out, indent=1, default=str)
        out.write("\n")
        return report
    w = out.write
    shown = pattern if pattern.isprintable() else repr(pattern)  # raw form unless it has newlines or controls
    w(f"Flavor: {report['flavor']} | mode: {mode} | flags: {report['flags']}\nPattern: {shown}\n\n")
    w("| # | input | expected | actual | result | matched | groups |\n|---|---|---|---|---|---|---|\n")
    for r in rows:
        matched = short(r["text"], 30) if r["text"] is not None else ""
        w(f"| {r['n']} | {short(r['input'])} | {r['expected']} | {r['actual']} | {r['result']} | {matched} | {r['groups'].replace('|', chr(92) + '|')} |\n")
    for r in rows:
        for p in r["problems"]:
            w(f"  case {r['n']}: {p}\n")
    c = counts
    w(f"\nAccuracy: TP={c['TP']} TN={c['TN']} FP={c['FP']} FN={c['FN']} | {len(rows) - failing}/{len(rows)} cases pass\n")
    if not any(not r["expected"].startswith("match") for r in rows):
        w("WARNING: no must-not-match case; specificity is untested.\n")
    if probe is None:
        w("ReDoS probe: skipped (--no-redos)\n")
    else:
        worst = f"worst {probe['worst'][0]:.3f}s ({probe['worst'][1]})" if probe["worst"][1] else "no timing"
        w(f"ReDoS probe: {probe['ran']} runs, length {length}, timeout {timeout}s, {worst}: "
          f"{'FLAGGED' if probe['findings'] else 'OK'}\n")
        for f in probe["findings"]:
            w(f"  - {f}\n")
    if static:
        w("Static check (Python parse): nested quantifier(s): " + "; ".join(static) +
          ". Review: safe when each repetition must consume a separator the inner part cannot match,"
          " as in (?:\\.[a-z]+)*; otherwise make the parts mutually exclusive or use atomic/possessive"
          " forms. The timing probe above is the evidence.\n")
    else:
        w("Static check (Python parse): no nested unbounded quantifiers\n")
    w(f"RESULT: {'PASS' if ok else 'FAIL'}\n")
    return report


def selftest():
    import io
    sink = io.StringIO()
    good = {"pattern": r"^(?P<year>[0-9]{4})-(?P<month>0[1-9]|1[0-2])$", "mode": "search",
            "cases": [{"input": "2024-07", "expect": True, "groups": {"year": "2024", "month": "07"}},
                      {"input": "2024-13", "expect": False}, {"input": "", "expect": False}]}
    r = run_suite(good, timeout=2, redos_length=1000, out=sink)
    assert r["ok"] and r["counts"] == {"TP": 1, "TN": 2, "FP": 0, "FN": 0}, r
    bad = dict(good, cases=[{"input": "2024-7", "expect": True}, {"input": "2024-07", "expect": True, "groups": {"month": "7"}}])
    r = run_suite(bad, timeout=2, redos=False, out=sink)
    assert not r["ok"] and r["counts"]["FN"] == 1 and r["failing"] == 2, r
    fa = {"pattern": r"[0-9]+", "mode": "findall", "cases": [{"input": "a1b22", "expect": ["1", "22"]}, {"input": "abc", "expect": []}]}
    r = run_suite(fa, timeout=2, redos=False, out=sink)
    assert r["ok"], r
    evil = {"pattern": r"^(a+)+$", "cases": [{"input": "aaaa", "expect": True}, {"input": "aab", "expect": False}]}
    r = run_suite(evil, timeout=0.5, redos_length=1000, out=sink)
    assert not r["ok"] and r["redos"]["findings"] and r["static_warnings"], r
    assert nested_quantifiers(r"^a+$", 0) == [] and nested_quantifiers(r"^(?:a++)+$", 0) == []
    assert parse_flags("im") == re.IGNORECASE | re.MULTILINE and parse_flags(["DOTALL"]) == re.DOTALL
    print("selftest OK")


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--worker":
        worker()
        return 0
    ap = argparse.ArgumentParser(description="Test a Python re pattern: cases, groups, accuracy, ReDoS timing.")
    ap.add_argument("cases_file", nargs="?", help="JSON case file ('-' for stdin)")
    ap.add_argument("--pattern")
    ap.add_argument("--flags", default="")
    ap.add_argument("--mode", default="search", choices=MODES)
    ap.add_argument("--match", action="append", default=[], help="input that must match (repeatable)")
    ap.add_argument("--no-match", action="append", default=[], help="input that must not match (repeatable)")
    ap.add_argument("--redos-input", action="append", default=[], help="extra adversarial input (repeatable)")
    ap.add_argument("--timeout", type=float, default=2.0, help="seconds per evaluation (default 2)")
    ap.add_argument("--redos-length", type=int, default=5000, help=f"probe length, minimum {MIN_REDOS_LENGTH}")
    ap.add_argument("--no-redos", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest()
        return 0
    try:
        if a.cases_file:
            raw = sys.stdin.read() if a.cases_file == "-" else open(a.cases_file, encoding="utf-8").read()
            spec = json.loads(raw)
        elif a.pattern is not None:
            spec = {"pattern": a.pattern, "flags": a.flags, "mode": a.mode,
                    "cases": [{"input": s, "expect": True} for s in a.match] + [{"input": s, "expect": False} for s in a.no_match],
                    "redos": {"inputs": a.redos_input}}
        else:
            ap.error("give a case file or --pattern")
        report = run_suite(spec, timeout=a.timeout, redos=not a.no_redos, redos_length=a.redos_length, as_json=a.json)
    except (ValueError, KeyError, OSError, re.error) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
