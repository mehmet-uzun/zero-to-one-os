#!/usr/bin/env python3
"""Run a pinned Lighthouse N times on one URL, take the medians and apply a budget gate.

Usage:
  python3 lh_run.py <url> | --url <url> [--runs 3] [--out-dir perf/lighthouse] [--form-factor mobile|desktop]
                    [--categories performance] [--budget lh-budget.json]
                    [--min-score 90] [--max-lcp 2500] [--max-tbt 200] [--max-cls 0.1]
                    [--baseline perf/baseline.json] [--write summary.json] [--max-score-drop 5]
                    [--lh-arg=--throttling.cpuSlowdownMultiplier=4 ...] [--timeout 240]
                    [--npx npx] [--json] [--dry-run]

Each run is (Lighthouse version pinned, error reporting off, no upload):
  npx -y lighthouse@13.5.0 <url> --output=json --output-path=<out-dir>/runN.json --quiet
      --no-enable-error-reporting --chrome-flags=--headless --only-categories=performance
      [--preset=desktop] [extra --lh-arg values]

The run reports go to lh_median.py (same folder) for medians, spread and the optional baseline
regression gate; this script then checks the medians of the performance score, LCP, TBT and CLS
against the budget. The summary goes to --write or, by default, <out-dir>-summary.json, so
<out-dir> holds only runN.json reports. Numbers are lab data (one machine, simulated throttling), not field data.

Requirements: Node.js >= 22.19 with npx (the first run downloads lighthouse@13.5.0 from the npm
registry into the npm cache) and a local Chrome or Chromium (CHROME_PATH selects one).
Lighthouse launches Chrome, which a command sandbox usually blocks: run this script as one
approved command outside the sandbox. Upload targets (temporary-public-storage) are refused;
--lh-arg accepts only an allowlist of measurement options (names normalized from camelCase
and --no- first), so output, profile and reporting options stay fixed. The npx command can be replaced
with --npx or LH_RUN_NPX (tests).

Exit codes: 0 pass, 1 budget breach, regression or inconsistent runs, 2 usage or run error.
"""

import argparse
import contextlib
import io
import json
import os
import shlex
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lh_median  # noqa: E402

LIGHTHOUSE_VERSION = "13.5.0"
DEFAULT_BUDGET = {"performance_min": 90, "lcp_ms": 2500, "tbt_ms": 200, "cls": 0.1}
FIXED_FLAGS = ["--output=json", "--quiet", "--no-enable-error-reporting", "--chrome-flags=--headless"]
# Extra arguments may only tune the measurement. Everything else (output, error reporting,
# uploads, Chrome flags, profile, gather/audit mode, config, port, plugins) stays fixed.
# Lighthouse's yargs parser accepts camelCase, "--no-" negation (with a value too) and short
# aliases, so names are normalized first and checked against an allowlist, not a denylist.
ALLOWED_EXACT = ("throttling-method", "max-wait-for-load", "emulated-user-agent",
                 "blocked-url-patterns", "extra-headers", "locale", "only-audits", "skip-audits",
                 "disable-full-page-screenshot")
ALLOWED_PREFIX = ("throttling.", "screen-emulation.")
FORBIDDEN_TEXT = ("temporary-public-storage", "upload.", "--upload")


def build_command(npx, url, output_path, categories, form_factor, extra):
    cmd = [npx, "-y", "lighthouse@" + LIGHTHOUSE_VERSION, url] + FIXED_FLAGS[:1]
    cmd += ["--output-path=" + output_path] + FIXED_FLAGS[1:]
    cmd.append("--only-categories=" + categories)
    if form_factor == "desktop":
        cmd.append("--preset=desktop")
    return cmd + list(extra)


def option_name(arg):
    """Normalize '--fooBar=x' / '--no-foo-bar' / '--foo_bar' to 'foo-bar'; None if not '--name'."""
    if not arg.startswith("--") or len(arg) < 3:
        return None
    name = arg[2:].split("=", 1)[0]
    name = "".join("-" + ch.lower() if ch.isupper() else ch for ch in name)
    name = name.replace("_", "-").lower()
    if name.startswith("no-"):
        name = name[3:]
    return name


def check_extra(extra):
    for arg in extra:
        if not isinstance(arg, str):
            # Python 3.9 argparse turns "--lh-arg=--" into a list instead of the string "--".
            return "refused --lh-arg %r: give one long option as --name or --name=value" % (arg,)
        low = arg.lower()
        if any(text in low for text in FORBIDDEN_TEXT):
            return "refused --lh-arg %r: report uploads are not allowed" % arg
        name = option_name(arg)
        if name is None:
            return ("refused --lh-arg %r: give one long option as --name or --name=value "
                    "(short aliases and bare values are not accepted)" % arg)
        if name not in ALLOWED_EXACT and not name.startswith(ALLOWED_PREFIX):
            return ("refused --lh-arg %r: only measurement options (--throttling.*, "
                    "--throttling-method, --screenEmulation.*, --max-wait-for-load, ...) may be "
                    "added; output, profile and reporting options are fixed by lh_run.py" % arg)
    return None


def load_budget(path, args):
    budget = dict(DEFAULT_BUDGET)
    if path:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        for key in DEFAULT_BUDGET:
            if data.get(key) is not None:
                budget[key] = data[key]
    overrides = {"performance_min": args.min_score, "lcp_ms": args.max_lcp,
                 "tbt_ms": args.max_tbt, "cls": args.max_cls}
    for key, value in overrides.items():
        if value is not None:
            budget[key] = value
    return budget


def check_budget(metrics, budget):
    rows = []
    specs = [("performance", "performance_min", ">="), ("lcp_ms", "lcp_ms", "<="),
             ("tbt_ms", "tbt_ms", "<="), ("cls", "cls", "<=")]
    for metric, key, op in specs:
        limit = budget[key]
        median = metrics.get(metric, {}).get("median")
        if median is None:
            status = "FAIL"  # no evidence is not a pass
        elif op == ">=":
            status = "PASS" if median >= limit else "FAIL"
        else:
            status = "PASS" if median <= limit else "FAIL"
        rows.append({"metric": metric, "median": median, "budget": op + " " + str(limit), "status": status})
    return rows


def parse(argv):
    p = argparse.ArgumentParser(description="Pinned Lighthouse runs, medians and a budget gate.")
    p.add_argument("url", nargs="?")
    p.add_argument("--url", dest="url_opt", help="same as the positional url")
    p.add_argument("--runs", type=int, default=3)
    p.add_argument("--out-dir", default=os.path.join("perf", "lighthouse"))
    p.add_argument("--form-factor", choices=["mobile", "desktop"], default="mobile")
    p.add_argument("--categories", default="performance")
    p.add_argument("--budget")
    p.add_argument("--min-score", type=float)
    p.add_argument("--max-lcp", type=float)
    p.add_argument("--max-tbt", type=float)
    p.add_argument("--max-cls", type=float)
    p.add_argument("--baseline")
    p.add_argument("--write")
    p.add_argument("--max-score-drop", type=float, default=5.0)
    p.add_argument("--lh-arg", action="append", default=[])
    p.add_argument("--timeout", type=float, default=240.0)
    p.add_argument("--npx", default=os.environ.get("LH_RUN_NPX", "npx"))
    p.add_argument("--json", action="store_true")
    p.add_argument("--dry-run", action="store_true")
    return p.parse_args(argv)


def fail(message):
    print("ERROR " + message)
    return 2


def main(argv=None):
    try:
        args = parse(argv)
    except SystemExit as exc:
        return exc.code if isinstance(exc.code, int) else 2

    args.url = args.url or args.url_opt
    if not args.url:
        return fail("give the page url (positional or --url)")
    if not args.url.startswith(("http://", "https://")):
        return fail("url must start with http:// or https:// (serve local files over http)")
    if args.runs < 3:
        return fail("use at least 3 runs; the gate reads medians")
    problem = check_extra(args.lh_arg)
    if problem:
        return fail(problem)
    try:
        budget = load_budget(args.budget, args)
    except (OSError, ValueError) as exc:
        return fail("cannot read budget: %s" % exc)

    out_dir = os.path.abspath(args.out_dir)
    paths = [os.path.join(out_dir, "run%d.json" % i) for i in range(1, args.runs + 1)]

    if args.dry_run:
        for path in paths:
            print(shlex.join(build_command(args.npx, args.url, path, args.categories,
                                           args.form_factor, args.lh_arg)))
        return 0

    npx = shutil.which(args.npx)
    if not npx:
        return fail("npx not found (%s): install Node.js >= 22.19, which ships npx" % args.npx)
    os.makedirs(out_dir, exist_ok=True)

    problems = []
    for i, path in enumerate(paths, 1):
        cmd = build_command(npx, args.url, path, args.categories, args.form_factor, args.lh_arg)
        print("[lh-run] run %d/%d: %s" % (i, args.runs, shlex.join(cmd)), file=sys.stderr)
        try:
            done = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                  universal_newlines=True, timeout=args.timeout)
        except subprocess.TimeoutExpired:
            return fail("run %d timed out after %s s" % (i, args.timeout))
        except OSError as exc:
            return fail("run %d could not start: %s" % (i, exc))
        if done.returncode != 0:
            lines = (done.stderr or done.stdout or "").strip().splitlines()
            # Node stack frames ("    at ...") bury the message; keep message lines plus 2 frames.
            frames = [ln for ln in lines if ln.lstrip().startswith("at ")]
            tail = "\n".join([ln for ln in lines if not ln.lstrip().startswith("at ")][-6:] + frames[:2])
            return fail("run %d exited %d (Chrome blocked by a sandbox is a common cause):\n%s"
                        % (i, done.returncode, tail))
        try:
            with open(path, encoding="utf-8") as fh:
                report = json.load(fh)
        except (OSError, ValueError) as exc:
            return fail("run %d wrote no readable report: %s" % (i, exc))
        if report.get("runtimeError"):
            err = report["runtimeError"]
            return fail("run %d: Lighthouse runtime error %s: %s" % (i, err.get("code"), err.get("message")))
        if report.get("lighthouseVersion") != LIGHTHOUSE_VERSION:
            problems.append("run%d: Lighthouse %s, expected the pinned %s"
                            % (i, report.get("lighthouseVersion"), LIGHTHOUSE_VERSION))

    # Default summary sits next to out-dir, so "<out-dir>/*.json" holds only run reports.
    summary_path = os.path.abspath(args.write) if args.write else out_dir.rstrip(os.sep) + "-summary.json"
    median_args = paths + ["--write", summary_path, "--max-score-drop", str(args.max_score_drop)]
    if args.baseline:
        median_args += ["--baseline", args.baseline]
    captured = io.StringIO()
    with contextlib.redirect_stdout(captured):
        median_code = lh_median.main(median_args)
    if median_code == 2:
        print(captured.getvalue(), end="")
        return 2
    with open(summary_path, encoding="utf-8") as fh:
        summary = json.load(fh)

    rows = check_budget(summary.get("metrics", {}), budget)
    budget_ok = all(row["status"] == "PASS" for row in rows)
    ok = median_code == 0 and budget_ok and not problems
    summary.update({"budget": rows, "budget_status": "PASS" if budget_ok else "FAIL",
                    "pinned_version": LIGHTHOUSE_VERSION, "version_problems": problems,
                    "data": "lab", "status": "PASS" if ok else "FAIL"})
    with open(summary_path, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)

    if args.json:
        print(json.dumps(summary, indent=2))
        return 0 if ok else 1

    for line in captured.getvalue().splitlines():
        print("MEDIAN GATE: " + line.split(":", 1)[1].strip() if line.startswith("STATUS:") else line)
    for line in problems:
        print("PROBLEM", line)
    print("[lh-run] budget on lab medians of %d runs (lab data, not field data)" % args.runs)
    print("%-12s %10s %12s %6s" % ("metric", "median", "budget", "status"))
    for row in rows:
        print("%-12s %10s %12s %6s" % (row["metric"], row["median"], row["budget"], row["status"]))
    print("BUDGET:", "PASS" if budget_ok else "FAIL")
    print("summary:", summary_path)
    print("STATUS:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
