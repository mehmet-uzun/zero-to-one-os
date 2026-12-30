#!/usr/bin/env python3
"""Find committed or staged secrets without ever printing them.

Modes
  (default)   working tree: tracked files plus untracked files that are not
              git-ignored (whole directory when PATH is not a git repository)
  --staged    added lines of the staged diff (pre-commit gate)
  --history   added lines of every commit reachable from any ref
              (--max-commits N limits the walk, --range BASE..HEAD scans one
              pull request's commits; the report says which was scanned)

Also reports
  - secret-bearing files that are tracked (.env, keys, keystores, credential
    JSON, terraform state) and, in history mode, ever committed
  - example env files (.env.example, .env.sample, .env.template, .env.dist)
    that contain real-looking values
  - common secret files that .gitignore does not cover

Every value is masked: first 4 characters, length and a fingerprint. Full
values never reach stdout, stderr or report files.

Baseline (gradual adoption on old repositories)
  --write-baseline FILE   store fingerprints of current findings
  --baseline FILE         report and fail only on findings not in FILE

Usage
  python3 secret_scan.py [PATH] [--staged | --history [--max-commits N | --range A..B]]
                         [--format text|json] [--fail-on high]
                         [--baseline FILE] [--write-baseline FILE]
Exit: 0 nothing at or above --fail-on, 1 findings, 2 usage or git error.
Standard library only; runs git read-only commands.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path

SEVERITIES = ["critical", "high", "medium", "low"]
RANK = {s: i for i, s in enumerate(SEVERITIES)}
SKIP_DIRS = {".git", "node_modules", "vendor", ".venv", "venv", "__pycache__", "dist", "build",
             "target", ".next", "coverage", ".tox", ".terraform"}
MAX_BYTES = 1_000_000

# (rule, severity, regex, group holding the secret value)
RULES = [
    ("aws-access-key-id", "critical", re.compile(r"\b((?:AKIA|ASIA)[0-9A-Z]{16})\b"), 1),
    ("aws-secret-access-key", "critical",
     re.compile(r"(?i)aws_?secret_?access_?key\s*[:=]\s*['\"]?([A-Za-z0-9/+=]{40})\b"), 1),
    ("github-token", "critical", re.compile(r"\b(gh[pousr]_[A-Za-z0-9]{36,})\b"), 1),
    ("github-fine-grained-token", "critical", re.compile(r"\b(github_pat_[A-Za-z0-9_]{22,})\b"), 1),
    ("gitlab-token", "critical", re.compile(r"\b(glpat-[A-Za-z0-9_-]{20,})\b"), 1),
    ("slack-token", "critical", re.compile(r"\b(xox[abposr]-[A-Za-z0-9-]{10,})\b"), 1),
    ("slack-webhook", "high", re.compile(r"(https://hooks\.slack\.com/services/T[A-Z0-9]+/B[A-Z0-9]+/[A-Za-z0-9]+)"), 1),
    ("stripe-live-key", "critical", re.compile(r"\b((?:sk|rk)_live_[0-9a-zA-Z]{20,})\b"), 1),
    ("stripe-webhook-secret", "high", re.compile(r"\b(whsec_[0-9a-zA-Z]{24,})\b"), 1),
    ("google-api-key", "high", re.compile(r"\b(AIza[0-9A-Za-z_-]{35})\b"), 1),
    ("google-oauth-client-secret", "high", re.compile(r"\b(GOCSPX-[A-Za-z0-9_-]{20,})\b"), 1),
    ("npm-token", "critical", re.compile(r"\b(npm_[A-Za-z0-9]{36})\b"), 1),
    ("pypi-token", "critical", re.compile(r"\b(pypi-AgE[A-Za-z0-9_-]{50,})"), 1),
    ("ai-provider-key", "critical", re.compile(r"(?<![A-Za-z0-9_-])(sk-(?:proj-|ant-[a-z0-9]{0,8}-?)?[A-Za-z0-9_-]{32,})"), 1),
    ("sendgrid-key", "high", re.compile(r"\b(SG\.[A-Za-z0-9_-]{22}\.[A-Za-z0-9_-]{43})\b"), 1),
    ("twilio-api-key", "high", re.compile(r"\b(SK[0-9a-fA-F]{32})\b"), 1),
    ("private-key-block", "critical", re.compile(r"(-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY(?: BLOCK)?-----)"), 1),
    ("connection-string-password", "high",
     re.compile(r"\b(?:postgres(?:ql)?|mysql|mariadb|mongodb(?:\+srv)?|redis|rediss|amqps?|mssql)://[^:\s/@'\"]+:([^@\s/'\"]{3,})@"), 1),
    ("jwt", "medium", re.compile(r"\b(eyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,})\b"), 1),
    ("generic-secret-assignment", "high",
     re.compile(r"(?i)\b[A-Za-z0-9_.-]*(?:secret|token|passwd|password|pwd|api[_-]?key|access[_-]?key|"
                r"private[_-]?key|client[_-]?secret|auth[_-]?key)[A-Za-z0-9_.-]*['\"]?\s*[:=]\s*['\"]?([^\s'\",;()<>]{8,})"), 1),
]

PLACEHOLDER = re.compile(r"(?i)(example|placeholder|changeme|change[_-]?me|your[_-]|<[^>]*>|x{4,}|\*{3,}|"
                         r"dummy|sample|fake|redacted|todo|replace|insert|lorem|^\.{3}|^none$|^null$|^true$|^false$)")
# A value that is a lookup, not a literal: not a finding at all.
REFERENCE = re.compile(r"(?i)(\$\{|\{\{|%\(|process\.env|os\.environ|getenv|\benv\[|env\(|secrets\.|"
                       r"vault:|settings\.|config\.|\bself\.|\bthis\.|\[\s*$)")
SECRET_FILES = re.compile(r"(?i)(^|/)(\.env(\.[\w-]+)?|[^/]*\.pem|[^/]*\.key|[^/]*\.p12|[^/]*\.pfx|[^/]*\.jks|"
                          r"[^/]*\.keystore|[^/]*\.p8|id_(rsa|dsa|ecdsa|ed25519)|credentials\.json|"
                          r"service[-_]?account[^/]*\.json|[^/]*\.tfstate(\.backup)?|\.pypirc|\.netrc|\.htpasswd)$")
EXAMPLE_ENV = re.compile(r"(?i)(^|/)\.env\.(example|sample|template|dist|defaults)$")
GITIGNORE_PROBES = [".env", ".env.local", "server.pem", "server.key", "id_rsa", "cert.p12",
                    "credentials.json", "terraform.tfstate"]


def entropy(s: str) -> float:
    if not s:
        return 0.0
    counts = {c: s.count(c) for c in set(s)}
    return -sum(n / len(s) * math.log2(n / len(s)) for n in counts.values())


def fingerprint(rule: str, value: str) -> str:
    return hashlib.sha256(f"{rule}:{value}".encode()).hexdigest()[:16]


def mask(value: str) -> str:
    return f"{value[:4]}... ({len(value)} chars)"


def classify(rule, sev, value):
    """Return (severity, note) after placeholder and plausibility checks, or None to drop."""
    if rule == "private-key-block":
        return sev, ""
    if rule in ("generic-secret-assignment", "connection-string-password") and REFERENCE.search(value):
        return None
    if PLACEHOLDER.search(value) or len(set(value)) <= 2:
        return "low", "placeholder-shaped: scanners and push protection still flag it"
    if rule == "aws-access-key-id" and value.endswith("EXAMPLE"):
        return "low", "documentation example key"
    if rule == "generic-secret-assignment":
        if re.fullmatch(r"[A-Za-z_][A-Za-z_.]*", value):      # identifier, not a value
            return None
        if re.fullmatch(r"[\d.]+", value):                    # numbers, versions, ports
            return None
        e = entropy(value)
        if e < 2.5:
            return "low", f"low entropy ({e:.1f})"
        if e < 3.5 or len(value) < 16:
            return "medium", f"entropy {e:.1f}"
        return "high", f"entropy {e:.1f}"
    if rule == "connection-string-password" and value.lower() in ("password", "pass", "secret", "postgres", "root"):
        return "low", "default or placeholder password"
    return sev, ""


def scan_text(text: str, path: str, where: str, commit: str = "", lines=None):
    """Scan text; lines is an optional list of original line numbers."""
    out = []
    for idx, line in enumerate(text.splitlines()):
        if len(line) > 4000:
            line = line[:4000]
        for rule, sev, rx, grp in RULES:
            for m in rx.finditer(line):
                value = m.group(grp)
                res = classify(rule, sev, value)
                if res is None:
                    continue
                severity, note = res
                snippet = line.replace(value, mask(value)).strip()
                out.append({"severity": severity, "rule": rule, "file": path,
                            "line": lines[idx] if lines else idx + 1, "where": where, "commit": commit,
                            "value": mask(value), "fingerprint": fingerprint(rule, value),
                            "snippet": snippet[:160], "note": note})
    return out


def git(root: Path, *args, check=True):
    r = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if check and r.returncode != 0:
        raise RuntimeError(r.stderr.strip() or f"git {' '.join(args)} failed")
    return r.stdout


def is_git(root: Path) -> bool:
    try:
        return git(root, "rev-parse", "--is-inside-work-tree", check=False).strip() == "true"
    except FileNotFoundError:
        return False


def readable(p: Path) -> str | None:
    try:
        if p.stat().st_size > MAX_BYTES:
            return None
        data = p.read_bytes()
    except OSError:
        return None
    if b"\x00" in data[:8192]:
        return None
    return data.decode("utf-8", errors="replace")


def tree_files(root: Path, in_git: bool):
    if in_git:
        tracked = [x for x in git(root, "ls-files", "-z").split("\0") if x]
        untracked = [x for x in git(root, "ls-files", "-z", "--others", "--exclude-standard").split("\0") if x]
        return [(f, "tracked") for f in tracked] + [(f, "untracked") for f in untracked]
    files = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for n in filenames:
            files.append((str((Path(dirpath) / n).relative_to(root)), "file"))
    return files


def file_level(path: str, where: str):
    if SECRET_FILES.search(path) and not EXAMPLE_ENV.search(path):
        sev = "high" if where in ("tracked", "history") else "medium"
        return [{"severity": sev, "rule": "secret-bearing-file", "file": path, "line": None, "where": where,
                 "commit": "", "value": "", "fingerprint": fingerprint("file", path), "snippet": "",
                 "note": "file type that normally holds secrets is " + ("committed" if where != "untracked" else "not ignored")}]
    return []


def example_env(text: str, path: str):
    out = []
    for i, line in enumerate(text.splitlines(), 1):
        m = re.match(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$", line)
        if not m:
            continue
        key, val = m.group(1), m.group(2).strip().strip("'\"")
        if not val or PLACEHOLDER.search(val) or REFERENCE.search(val) or re.fullmatch(r"[\d.]+|true|false|localhost|127\.0\.0\.1", val, re.I):
            continue
        if re.search(r"(?i)secret|token|key|password|passwd|pwd|credential", key) and (entropy(val) >= 3.0 or len(val) >= 20):
            out.append({"severity": "medium", "rule": "example-env-real-value", "file": path, "line": i,
                        "where": "tracked", "commit": "", "value": mask(val), "fingerprint": fingerprint(key, val),
                        "snippet": f"{key}={mask(val)}", "note": "example env files must hold placeholders only"})
    return out


def scan_tree(root: Path, in_git: bool):
    findings = []
    for rel, where in tree_files(root, in_git):
        findings += file_level(rel, where)
        text = readable(root / rel)
        if text is None:
            continue
        if EXAMPLE_ENV.search(rel):
            findings += example_env(text, rel)
        findings += scan_text(text, rel, where)
    if in_git:
        for probe in GITIGNORE_PROBES:
            r = subprocess.run(["git", "-C", str(root), "check-ignore", "-q", "--no-index", probe])
            if r.returncode == 1:
                findings.append({"severity": "low", "rule": "gitignore-gap", "file": ".gitignore", "line": None,
                                 "where": "config", "commit": "", "value": "", "fingerprint": fingerprint("gi", probe),
                                 "snippet": "", "note": f"'{probe}' would not be ignored; add a pattern for it"})
    return findings


def added_lines(lines, commits=None):
    """Yield (path, line_no, text, commit) for added lines of a -U0 unified diff.

    Lines starting with '@@COMMIT <sha>' (from --format) set the current commit.
    """
    commit, path, new_line = "", None, 0
    for raw in lines:
        raw = raw.rstrip("\n")
        if raw.startswith("@@COMMIT "):
            commit = raw.split()[1]
            if commits is not None:
                commits.add(commit)
            continue
        if raw.startswith("+++ "):
            p = raw[4:]
            path = None if p == "/dev/null" else (p[2:] if p.startswith("b/") else p)
            continue
        if raw.startswith("@@ "):
            m = re.match(r"@@ -\d+(?:,\d+)? \+(\d+)", raw)
            new_line = int(m.group(1)) if m else 0
            continue
        if raw.startswith("+") and path and len(raw) < 20000:
            yield path, new_line, raw[1:], commit
            new_line += 1


def scan_diff_stream(lines_iter, where):
    findings, ever_added = [], set()
    for path, ln, text, commit in lines_iter:
        for f in scan_text(text, path, where, commit, lines=[ln]):
            findings.append(f)
        ever_added.add(path)
    return findings, ever_added


def scan_staged(root: Path):
    diff = git(root, "diff", "--cached", "-U0", "--no-color", "--no-ext-diff", "--diff-filter=ACMR")
    findings, _ = scan_diff_stream(added_lines(diff.splitlines()), "staged")
    names = [x for x in git(root, "diff", "--cached", "--name-only", "--diff-filter=A", "-z").split("\0") if x]
    for n in names:
        findings += file_level(n, "staged")
    return findings


def scan_history(root: Path, max_commits: int | None, rev_range: str | None = None):
    revs = [rev_range] if rev_range else ["--all"]
    args = ["git", "-C", str(root), "log", *revs, "-p", "-U0", "--no-color", "--no-ext-diff",
            "--format=@@COMMIT %H"]
    if max_commits:
        args.insert(4, f"--max-count={max_commits}")
    proc = subprocess.Popen(args, stdout=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    commits = set()
    findings, _ = scan_diff_stream(added_lines(proc.stdout, commits), "history")
    proc.wait()
    ever = [x for x in git(root, "log", *revs, "--diff-filter=A", "--name-only", "--format=", "-z").split("\0") if x.strip()]
    for p in sorted(set(x.strip("\n") for x in ever)):
        findings += file_level(p, "history")
    # one row per secret: keep the oldest commit (git log walks newest first) and count commits
    merged = {}
    for f in findings:
        key = (f["fingerprint"], f["file"]) if f["rule"] == "secret-bearing-file" else f["fingerprint"]
        if key in merged:
            merged[key]["commits"] += 1
            merged[key]["commit"] = f["commit"] or merged[key]["commit"]
            merged[key]["file"], merged[key]["line"] = f["file"], f["line"]
        else:
            merged[key] = dict(f, commits=1)
    return list(merged.values()), len(commits)


def render(findings, meta):
    out = [f"Secret scan ({meta['mode']}): {meta['root']}"]
    if meta.get("note"):
        out.append(meta["note"])
    counts = {s: sum(1 for f in findings if f["severity"] == s) for s in SEVERITIES}
    out.append("Findings: " + "  ".join(f"{s}={counts[s]}" for s in SEVERITIES)
               + (f"  (baseline suppressed {meta['suppressed']})" if meta.get("suppressed") else ""))
    for f in findings:
        loc = f["file"] + (f":{f['line']}" if f.get("line") else "")
        extra = f" commit {f['commit'][:10]}" if f.get("commit") else ""
        if f.get("commits", 1) > 1:
            extra += f" (in {f['commits']} commits)"
        out.append(f"[{f['severity'].upper()}] {f['rule']} {loc} [{f['where']}]{extra}")
        if f.get("value"):
            out.append(f"    value: {f['value']} fp:{f['fingerprint']}")
        if f.get("snippet"):
            out.append(f"    {f['snippet']}")
        if f.get("note"):
            out.append(f"    note: {f['note']}")
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Masked secret scan of a working tree, staged diff or git history.")
    ap.add_argument("path", nargs="?", default=".")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--staged", action="store_true")
    mode.add_argument("--history", action="store_true")
    ap.add_argument("--max-commits", type=int)
    ap.add_argument("--range", dest="rev_range", help="with --history: only this revision range, e.g. BASE..HEAD")
    ap.add_argument("--format", choices=["text", "json"], default="text")
    ap.add_argument("--fail-on", choices=SEVERITIES + ["none"], default="high")
    ap.add_argument("--baseline")
    ap.add_argument("--write-baseline")
    args = ap.parse_args(argv)
    root = Path(args.path).resolve()
    if not root.is_dir():
        print(f"not a directory: {root}", file=sys.stderr)
        return 2
    in_git = is_git(root)
    if args.rev_range and not args.history:
        print("--range needs --history", file=sys.stderr)
        return 2
    if args.rev_range and args.rev_range.startswith("-"):
        print("--range must be a revision range, not a git option", file=sys.stderr)   # CI passes branch names here
        return 2
    if (args.staged or args.history) and not in_git:
        print("--staged and --history need a git repository", file=sys.stderr)
        return 2
    meta = {"root": str(root), "mode": "staged" if args.staged else "history" if args.history else "tree"}
    try:
        if args.staged:
            findings = scan_staged(root)
        elif args.history:
            findings, n = scan_history(root, args.max_commits, args.rev_range)
            meta["commits_scanned"] = n
            if args.rev_range:
                meta["note"] = f"Range {args.rev_range}: {n} commits."
            elif args.max_commits:
                meta["note"] = f"Partial history: newest {args.max_commits} commits only."
            else:
                meta["note"] = f"Full history: {n} commits across all refs."
        else:
            findings = scan_tree(root, in_git)
    except (RuntimeError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    findings.sort(key=lambda f: (RANK[f["severity"]], f["file"], f.get("line") or 0))
    if args.write_baseline:
        Path(args.write_baseline).write_text(json.dumps(sorted({f["fingerprint"] for f in findings}), indent=1) + "\n")
    if args.baseline:
        known = set(json.loads(Path(args.baseline).read_text()))
        kept = [f for f in findings if f["fingerprint"] not in known]
        meta["suppressed"] = len(findings) - len(kept)
        findings = kept
    if args.format == "json":
        print(json.dumps({"meta": meta, "findings": findings}, indent=2))
    else:
        print(render(findings, meta))
    if args.fail_on != "none" and any(RANK[f["severity"]] <= RANK[args.fail_on] for f in findings):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
