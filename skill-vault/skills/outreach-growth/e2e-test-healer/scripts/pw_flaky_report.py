#!/usr/bin/env python3
"""Summarize Playwright JSON reports into per-test run verdicts.

A run is one execution of a test (one --repeat-each copy, one report file).
The final status of a run is the status of its last retry. Per test:

  stable-pass     every final status passed, no retry rescued a failure
  retry-rescued   every final status passed, but a retry rescued an earlier failure
  flaky           some runs finally passed and some finally failed
  failing         every final status failed or timed out
  skipped         only skipped or interrupted runs

Tests whose expected status is not "passed" (test.fail(), test.skip(),
test.fixme()) are left out, so intentional failures do not look broken.

Produce a report with retries off, for example:
  PLAYWRIGHT_JSON_OUTPUT_FILE=heal/runs.json npx playwright test e2e/login.spec.ts \
    --repeat-each=10 --retries=0 --reporter=json

Usage:
  pw_flaky_report.py REPORT.json [REPORT.json ...] [--grep REGEX] [--json] [--gate]

--gate exits 1 unless every selected test is stable-pass (use it for the
N/N verification after a fix). Without --gate the exit code is 0, or 2 on
unreadable input. Standard library only.
"""
import argparse
import json
import re
import sys

FAIL = {"failed", "timedOut"}
IGNORED = {"skipped", "interrupted"}


def walk_specs(suite, titles):
    """Yield (title_path, spec) for every spec under a suite."""
    here = titles + ([suite.get("title")] if suite.get("title") else [])
    for spec in suite.get("specs") or []:
        yield here + [spec.get("title", "")], spec
    for child in suite.get("suites") or []:
        yield from walk_specs(child, here)


def final_status(results):
    if not results:
        return "skipped"
    last = max(results, key=lambda r: r.get("retry", 0))
    return last.get("status", "skipped")


def first_error(results):
    for r in sorted(results, key=lambda r: r.get("retry", 0)):
        errs = r.get("errors") or ([r["error"]] if r.get("error") else [])
        for e in errs:
            msg = (e or {}).get("message") or ""
            msg = re.sub(r"\x1b\[[0-9;]*m", "", msg).strip()
            if msg:
                return msg.splitlines()[0][:200]
    return ""


def collect(reports, grep=None):
    """Return {key: stats} where key = (project, file, title path)."""
    pattern = re.compile(grep) if grep else None
    tests = {}
    for path, report in reports:
        for top in report.get("suites") or []:
            # The file-level suite title is the file path; keep it out of the title path.
            for title_path, spec in walk_specs(top, []):
                title_path = title_path[1:] if title_path and title_path[0] == top.get("title") else title_path
                title = " > ".join(t for t in title_path if t)
                if pattern and not pattern.search(title):
                    continue
                where = "%s:%s" % (spec.get("file", top.get("file", "?")), spec.get("line", 0))
                for test in spec.get("tests") or []:
                    if test.get("expectedStatus", "passed") != "passed":
                        continue
                    key = (test.get("projectName", ""), where, title)
                    st = tests.setdefault(key, {"runs": 0, "passed": 0, "failed": 0, "ignored": 0,
                                                "rescued": 0, "error": "", "reports": set()})
                    results = test.get("results") or []
                    fin = final_status(results)
                    st["reports"].add(path)
                    if fin in IGNORED:
                        st["ignored"] += 1
                        continue
                    st["runs"] += 1
                    if fin == "passed":
                        st["passed"] += 1
                        if any(r.get("status") in FAIL for r in results):
                            st["rescued"] += 1
                    elif fin in FAIL:
                        st["failed"] += 1
                        if not st["error"]:
                            st["error"] = first_error(results)
    return tests


def verdict(st):
    if st["runs"] == 0:
        return "skipped"
    if st["failed"] and st["passed"]:
        return "flaky"
    if st["failed"]:
        return "failing"
    if st["rescued"]:
        return "retry-rescued"
    return "stable-pass"


ORDER = {"flaky": 0, "failing": 1, "retry-rescued": 2, "skipped": 3, "stable-pass": 4}


def rows(tests):
    out = []
    for (project, where, title), st in tests.items():
        out.append({
            "verdict": verdict(st),
            "passed": st["passed"],
            "runs": st["runs"],
            "rescued": st["rescued"],
            "project": project,
            "location": where,
            "title": title,
            "first_error": st["error"],
        })
    out.sort(key=lambda r: (ORDER[r["verdict"]], -min(r["passed"], r["runs"] - r["passed"]), r["location"]))
    return out


def load(paths):
    reports = []
    for p in paths:
        with open(p, encoding="utf-8") as fh:
            reports.append((p, json.load(fh)))
    return reports


def main(argv=None):
    ap = argparse.ArgumentParser(description="Per-test verdicts from Playwright JSON reports.")
    ap.add_argument("reports", nargs="+", help="Playwright JSON report files")
    ap.add_argument("--grep", help="regex on the 'describe > test' title path")
    ap.add_argument("--json", action="store_true", help="print JSON instead of a table")
    ap.add_argument("--gate", action="store_true", help="exit 1 unless every selected test is stable-pass")
    a = ap.parse_args(argv)
    try:
        table = rows(collect(load(a.reports), a.grep))
    except (OSError, ValueError, re.error) as e:
        print("error: %s" % e, file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps(table, indent=1))
    else:
        if not table:
            print("no matching tests (check --grep and that the report is not empty)")
        for r in table:
            line = "%-13s %3d/%-3d rescued=%-2d %s [%s] %s" % (
                r["verdict"], r["passed"], r["runs"], r["rescued"], r["location"], r["project"] or "-", r["title"])
            print(line)
            if r["first_error"] and r["verdict"] != "stable-pass":
                print("    first error: " + r["first_error"])
    if a.gate:
        if not table or any(r["verdict"] != "stable-pass" for r in table):
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
