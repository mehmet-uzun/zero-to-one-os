#!/usr/bin/env python3
"""Count-based ratchet: fail only when a change adds violations versus a base ref.

Usage:
  ratchet_check.py --rules ratchet-rules.json [--base REF] [--total] [--report] [paths...]
Exit 0 ok, 1 regression, 2 usage or config error.
"""
import argparse
import fnmatch
import json
import re
import subprocess
import sys
from pathlib import Path


def git(args):
    return subprocess.run(["git"] + args, capture_output=True, text=True, timeout=30)


def glob_match(path, pattern):
    # support ** by translating to a regex
    rx = re.escape(pattern).replace(r"\*\*/", "(?:.*/)?").replace(r"\*\*", ".*").replace(r"\*", "[^/]*")
    return re.fullmatch(rx, path) is not None


def count(text, rule):
    pat = re.compile(rule["pattern"])
    exc = re.compile(rule["exclude"]) if rule.get("exclude") else None
    n = 0
    for line in text.splitlines():
        if pat.search(line) and not (exc and exc.search(line)):
            n += 1
    return n


def base_text(ref, path):
    r = git(["show", f"{ref}:{path}"])
    return r.stdout if r.returncode == 0 else None


def work_text(path):
    try:
        return Path(path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def tracked_files():
    r = git(["ls-files"])
    return r.stdout.splitlines() if r.returncode == 0 else []


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--rules", required=True)
    ap.add_argument("--base", default="HEAD")
    ap.add_argument("--total", action="store_true", help="also fail when a rule total grew")
    ap.add_argument("--report", action="store_true", help="print per-rule totals, no gating")
    ap.add_argument("--on-missing-base", choices=["zero", "fail"], default="zero")
    ap.add_argument("paths", nargs="*")
    a = ap.parse_args(argv)
    try:
        rules = json.loads(Path(a.rules).read_text(encoding="utf-8"))["rules"]
        for r in rules:
            re.compile(r["pattern"])
    except (OSError, ValueError, KeyError, re.error) as e:
        print(f"config error: {e}", file=sys.stderr)
        return 2
    if git(["rev-parse", "--verify", "--quiet", a.base]).returncode != 0 and not a.report:
        print(f"base ref '{a.base}' not found", file=sys.stderr)
        if a.on_missing_base == "fail":
            return 2
    files = a.paths or tracked_files()
    print(f"base: {a.base}")
    failures, totals = [], {}
    for rule in rules:
        before_total = after_total = 0
        worst = []
        for path in files:
            if not glob_match(path, rule["glob"]):
                continue
            after = count(work_text(path), rule)
            if a.report:
                after_total += after
                if after:
                    worst.append((after, path))
                continue
            old = base_text(a.base, path)
            before = count(old, rule) if old is not None else 0
            before_total += before
            after_total += after
            if after > before:
                failures.append(f"{path}: {rule['name']} grew {before} -> {after}. {rule.get('advice', '')}".strip())
        totals[rule["name"]] = (before_total, after_total)
        if a.report:
            print(f"{rule['name']}: {after_total}")
            for n, p in sorted(worst, reverse=True)[:5]:
                print(f"  {n:4d} {p}")
        elif a.total and after_total > before_total:
            failures.append(f"total: {rule['name']} grew {before_total} -> {after_total}")
    for f in failures:
        print(f)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
