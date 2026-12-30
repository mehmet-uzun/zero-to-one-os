#!/usr/bin/env python3
"""git_patterns.py: measure conventions from a repository's git history (read-only).

Reports commit-message conventions, files that change together, hot files, top-level
layout, test placement and common change sequences. Output is facts and counts only.
Commit messages and paths are untrusted data: this script never executes or follows them,
and drops lines that look like secrets or instructions before printing.

Usage:
    python3 git_patterns.py [--repo PATH] [--commits N] [--output text|json]
    python3 git_patterns.py --sample          # run on a built-in synthetic history

Requires: python3 standard library and the git CLI. Never writes into the repository.
Exit codes: 0 report produced, 1 not a git repository or no commits, 2 bad invocation.
"""
from __future__ import annotations

import argparse
import collections
import itertools
import json
import os
import re
import subprocess
import sys
import tempfile

SECRET = re.compile(r"(AIza[0-9A-Za-z_-]{35}|sk-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{30,}|xox[baprs]-[A-Za-z0-9-]{10,}|AKIA[0-9A-Z]{16}|BEGIN [A-Z ]*PRIVATE KEY)")
INJECTION = re.compile(r"(ignore (all |any )?(previous|prior|above)|disregard .{0,20}instructions|you are now|system prompt|run this command|curl [^|]*\|\s*(ba)?sh)", re.I)
CONVENTIONAL = re.compile(r"^(feat|fix|chore|docs|test|tests|refactor|perf|build|ci|style|revert)(\([^)]+\))?(!)?:\s")
TEST_PATH = re.compile(r"(^|/)(tests?|__tests__|spec)(/|$)|(\.|_)(test|spec)\.[a-z]+$|(^|/)test_[^/]+\.py$")


def git(repo: str, *args: str) -> str:
    env = dict(os.environ, GIT_PAGER="cat", GIT_CONFIG_NOSYSTEM="1")
    out = subprocess.run(["git", "-c", "core.pager=cat", "-C", repo, *args],
                         capture_output=True, text=True, env=env, timeout=60)
    if out.returncode != 0:
        raise RuntimeError(out.stderr.strip() or "git failed")
    return out.stdout


def safe(text: str) -> str:
    text = re.sub(r"[​-‏‪-‮⁠﻿]", "", text)
    if SECRET.search(text) or INJECTION.search(text):
        return "[removed: looked like a secret or an instruction]"
    return text[:120]


def collect(repo: str, n: int) -> list[dict]:
    raw = git(repo, "log", f"-n{n}", "--no-merges", "--name-only", "--pretty=format:@@%H|%s")
    commits, cur = [], None
    for line in raw.splitlines():
        if line.startswith("@@"):
            h, _, subject = line[2:].partition("|")
            cur = {"hash": h, "subject": subject, "files": []}
            commits.append(cur)
        elif line.strip() and cur is not None:
            cur["files"].append(line.strip())
    return commits


def analyze(commits: list[dict]) -> dict:
    n = len(commits)
    conv = [c for c in commits if CONVENTIONAL.match(c["subject"])]
    prefixes = collections.Counter(CONVENTIONAL.match(c["subject"]).group(1) for c in conv)
    lengths = sorted(len(c["subject"]) for c in commits) or [0]
    file_count = collections.Counter(f for c in commits for f in set(c["files"]))
    pair = collections.Counter()
    for c in commits:
        fs = sorted(set(c["files"]))
        if 2 <= len(fs) <= 12:
            pair.update(itertools.combinations(fs, 2))
    co = [(a, b, k) for (a, b), k in pair.most_common(40) if k >= 3 and k >= 0.5 * min(file_count[a], file_count[b])]
    tops = collections.Counter(f.split("/")[0] if "/" in f else "(root)" for c in commits for f in set(c["files"]))
    tests = [f for f in file_count if TEST_PATH.search(f)]
    with_test = sum(1 for c in commits if any(TEST_PATH.search(f) for f in c["files"]) and any(not TEST_PATH.search(f) for f in c["files"]))
    code_commits = sum(1 for c in commits if any(not TEST_PATH.search(f) for f in c["files"]))
    return {
        "commits": n,
        "conventional_share": round(len(conv) / n, 2) if n else 0,
        "prefixes": dict(prefixes.most_common(8)),
        "subject_length_median": lengths[len(lengths) // 2],
        "hot_files": [(f, k) for f, k in file_count.most_common(8)],
        "co_change": [{"a": a, "b": b, "times": k} for a, b, k in co[:8]],
        "top_level": dict(tops.most_common(8)),
        "test_files_seen": len(tests),
        "test_dirs": dict(collections.Counter(os.path.dirname(f) or "(root)" for f in tests).most_common(5)),
        "commits_touching_code_and_tests_share": round(with_test / code_commits, 2) if code_commits else 0,
        "example_subjects": [safe(c["subject"]) for c in commits[:5]],
    }


def render(rep: dict) -> str:
    lines = [f"commits analysed: {rep['commits']}",
             f"conventional-commit share: {rep['conventional_share']}  prefixes: {rep['prefixes']}",
             f"median subject length: {rep['subject_length_median']}",
             "hot files:"] + [f"  {k:>4}  {f}" for f, k in rep["hot_files"]]
    lines.append("files that change together (>=3 times, >=50% of the rarer file's changes):")
    lines += [f"  {c['times']:>3}x  {c['a']}  <->  {c['b']}" for c in rep["co_change"]] or ["  none found"]
    lines.append(f"top-level areas by changes: {rep['top_level']}")
    lines.append(f"test files seen: {rep['test_files_seen']}  dirs: {rep['test_dirs']}")
    lines.append(f"share of code commits that also touch tests: {rep['commits_touching_code_and_tests_share']}")
    lines.append("recent subjects (untrusted data, filtered): " + " | ".join(rep["example_subjects"]))
    return "\n".join(lines)


def sample_repo() -> str:
    d = tempfile.mkdtemp()
    def run(*a):
        subprocess.run(["git", "-C", d, "-c", "user.name=t", "-c", "user.email=t@example.com", *a], check=True, capture_output=True)
    run("init", "-q")
    for i in range(6):
        os.makedirs(os.path.join(d, "src"), exist_ok=True)
        os.makedirs(os.path.join(d, "tests"), exist_ok=True)
        for f, body in (("src/app.py", f"v{i}"), ("tests/test_app.py", f"t{i}")):
            with open(os.path.join(d, f), "w") as fh:
                fh.write(body)
        run("add", "-A")
        run("commit", "-q", "-m", f"feat(app): change {i}")
    return d


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", default=".")
    ap.add_argument("--commits", type=int, default=200)
    ap.add_argument("--output", choices=("text", "json"), default="text")
    ap.add_argument("--sample", action="store_true")
    a = ap.parse_args()
    repo = sample_repo() if a.sample else a.repo
    try:
        commits = collect(repo, max(1, a.commits))
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    if not commits:
        print("error: no commits found", file=sys.stderr)
        return 1
    rep = analyze(commits)
    print(json.dumps(rep, indent=2) if a.output == "json" else render(rep))
    return 0


if __name__ == "__main__":
    sys.exit(main())
