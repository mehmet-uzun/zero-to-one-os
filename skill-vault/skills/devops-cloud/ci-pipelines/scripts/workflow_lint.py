#!/usr/bin/env python3
"""Line-based safety lint for CI workflow YAML (stdlib only, no YAML parser).

Checks the rules that matter most and are easy to miss:
  E101 no top-level `permissions:` block (token defaults may be read-write)
  E102 job without `timeout-minutes:` (runaway job burns minutes)
  E103 action ref is a moving branch (@main, @master, @latest, @HEAD)
  W104 action ref is a tag, not a 40-char commit SHA
  E105 untrusted `${{ ... }}` expression inside a `run:` script (injection)
  E106 secret echoed in a `run:` script
  E107 `pull_request_target` workflow checks out the PR head ref
  W108 no top-level `concurrency:` group
  W109 deploy/publish/release job without `environment:`
  W110 deploy/publish/release workflow with `cancel-in-progress: true`
  W111 static cloud key secret where OIDC could be used

Usage:
  python3 workflow_lint.py                      # scans .github/workflows/*.yml
  python3 workflow_lint.py path/to/ci.yml ...   # specific files
  python3 workflow_lint.py --format json
  python3 workflow_lint.py --self-test
Exit: 1 if any E-level finding, else 0.
"""
import argparse
import json
import re
import sys
from pathlib import Path

UNTRUSTED = re.compile(
    r"\$\{\{\s*("
    r"github\.event\.(issue|pull_request|comment|review|review_comment|discussion|head_commit|commits|pages|workflow_run)[^}]*"
    r"|github\.head_ref|inputs\.[^}]*|github\.event\.inputs\.[^}]*"
    r")\}\}"
)
SHA_REF = re.compile(r"@[0-9a-f]{40}\b")
MOVING_REF = re.compile(r"@(main|master|latest|HEAD|dev|develop)\s*(#.*)?$")
DEPLOY_WORD = re.compile(r"deploy|publish|release|production|prod\b", re.I)
STATIC_KEY = re.compile(r"secrets\.(AWS_ACCESS_KEY_ID|AWS_SECRET_ACCESS_KEY|AZURE_CREDENTIALS|GCP_SA_KEY|GOOGLE_CREDENTIALS)", re.I)


def indent_of(line):
    return len(line) - len(line.lstrip(" "))


def lint_text(text, name="<text>"):
    findings = []
    lines = text.splitlines()

    def add(code, lineno, msg):
        findings.append({"file": name, "line": lineno, "code": code, "level": code[0], "message": msg})

    top_keys = {ln.split(":")[0] for ln in lines if re.match(r"^[A-Za-z_][\w-]*:", ln)}
    if "permissions" not in top_keys:
        add("E101", 1, "no top-level `permissions:`; set `contents: read` and grant more per job")
    if "concurrency" not in top_keys:
        add("W108", 1, "no top-level `concurrency:` group")
    is_prt = any(re.search(r"\bpull_request_target\b", ln) for ln in lines)

    # Job blocks: two-space keys under `jobs:`.
    jobs, in_jobs, cur = [], False, None
    for i, ln in enumerate(lines, 1):
        if re.match(r"^jobs:\s*$", ln):
            in_jobs = True
            continue
        if in_jobs and re.match(r"^\S", ln) and not ln.startswith("#"):
            in_jobs = False
        m = re.match(r"^  ([A-Za-z0-9_-]+):\s*$", ln) if in_jobs else None
        if m:
            cur = {"name": m.group(1), "start": i, "body": []}
            jobs.append(cur)
        elif cur is not None and in_jobs:
            cur["body"].append(ln)
    workflow_is_deploy = bool(DEPLOY_WORD.search(name)) or any(DEPLOY_WORD.search(j["name"]) for j in jobs)
    for job in jobs:
        body = "\n".join(job["body"])
        reusable_call = re.search(r"^    uses:", body, re.M)
        if not reusable_call and "timeout-minutes:" not in body:
            add("E102", job["start"], f"job `{job['name']}` has no `timeout-minutes:`")
        if DEPLOY_WORD.search(job["name"]) and "environment:" not in body:
            add("W109", job["start"], f"job `{job['name']}` looks like a deploy/publish job but has no `environment:` (no approval gate)")
    if workflow_is_deploy:
        for i, ln in enumerate(lines, 1):
            if re.search(r"cancel-in-progress:\s*true\b", ln):
                add("W110", i, "deploy/publish workflow cancels in-progress runs; a half-finished deploy can be killed (use false)")

    # Line rules and run-block tracking.
    run_indent = None
    for i, ln in enumerate(lines, 1):
        stripped = ln.strip()
        if run_indent is not None and stripped and indent_of(ln) <= run_indent:
            run_indent = None
        m_uses = re.match(r"^\s*-?\s*uses:\s*([^\s#]+)", ln)
        if m_uses:
            ref = m_uses.group(1)
            if ref.startswith("./") or ref.startswith("docker://"):
                pass
            elif MOVING_REF.search(ref + " "):
                add("E103", i, f"`{ref}` follows a moving branch; pin to a commit SHA")
            elif "@" in ref and not SHA_REF.search(ref):
                add("W104", i, f"`{ref}` is a tag; pin to a full commit SHA and keep the tag as a comment")
        m_run = re.match(r"^(\s*)-?\s*run:\s*(.*)$", ln)
        in_run = run_indent is not None or bool(m_run)
        if m_run:
            run_indent = indent_of(ln) if m_run.group(2).strip() in ("|", ">", "|-", ">-") else None
        if in_run:
            if UNTRUSTED.search(ln):
                add("E105", i, "untrusted expression inside `run:`; pass it through `env:` and quote \"$VAR\"")
            if re.search(r"(echo|printf|cat)\b.*\$\{\{\s*secrets\.", ln):
                add("E106", i, "secret printed in a script")
        if STATIC_KEY.search(ln):
            add("W111", i, "static cloud key from secrets; prefer OIDC (`id-token: write` on that job only)")
        if is_prt and re.search(r"ref:\s*\$\{\{\s*github\.event\.pull_request\.head\.(sha|ref)", ln):
            add("E107", i, "`pull_request_target` checks out untrusted PR code with a privileged token")
    return findings


SELF_TEST_BAD = """name: deploy
on:
  pull_request_target:
jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@main
        with:
          ref: ${{ github.event.pull_request.head.sha }}
      - run: |
          echo "${{ github.event.pull_request.title }}"
          echo ${{ secrets.TOKEN }}
"""
SELF_TEST_GOOD = """name: ci
on: [pull_request]
permissions:
  contents: read
concurrency:
  group: ${{ github.workflow }}-${{ github.ref }}
  cancel-in-progress: true
jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - uses: actions/checkout@0123456789abcdef0123456789abcdef01234567 # v4
      - run: echo "$TITLE"
        env:
          TITLE: ${{ github.event.pull_request.title }}
"""


def self_test():
    bad = {f["code"] for f in lint_text(SELF_TEST_BAD, "deploy.yml")}
    good = lint_text(SELF_TEST_GOOD, "ci.yml")
    expected = {"E101", "E102", "E103", "E105", "E106", "E107", "W108", "W109"}
    ok = expected <= bad and not good
    print(f"self-test bad: {sorted(bad)}")
    print(f"self-test good: {len(good)} finding(s)")
    print("SELF-TEST PASS" if ok else f"SELF-TEST FAIL (missing {sorted(expected - bad)})")
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*", help="workflow files (default: .github/workflows/*.y*ml)")
    ap.add_argument("--format", choices=["text", "json"], default="text")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    paths = [Path(f) for f in args.files] or sorted(Path(".github/workflows").glob("*.y*ml"))
    if not paths:
        print("no workflow files found", file=sys.stderr)
        return 0
    findings = []
    for p in paths:
        try:
            findings += lint_text(p.read_text(encoding="utf-8"), str(p))
        except OSError as exc:
            print(f"ERROR: {p}: {exc}", file=sys.stderr)
            return 2
    if args.format == "json":
        print(json.dumps(findings, indent=2))
    else:
        for f in findings:
            print(f"{f['file']}:{f['line']}: {f['code']} {f['message']}")
        errors = sum(1 for f in findings if f["level"] == "E")
        print(f"{len(paths)} file(s), {errors} error(s), {len(findings) - errors} warning(s)")
    return 1 if any(f["level"] == "E" for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
