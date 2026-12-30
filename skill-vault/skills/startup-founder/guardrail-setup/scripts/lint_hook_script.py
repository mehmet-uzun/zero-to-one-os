#!/usr/bin/env python3
"""Static checks for hook scripts (bash/sh and Python).

    lint_hook_script.py SCRIPT [SCRIPT ...] [--event PreToolUse]

Flags the mistakes that silently turn a gate into a no-op or a liability:
    - exit 1 used to "block" (only exit 2 or a JSON decision blocks)
    - decision JSON echoed to stderr (Claude Code parses stdout only)
    - top-level "decision" in a PreToolUse hook (use hookSpecificOutput)
    - hookSpecificOutput without hookEventName
    - network calls, sleeps and endless loops in a hook
    - hard-coded home paths, reads of secret files, writes to /dev/tty
    - no stdin read, no shebang, Python json.load(sys.stdin) without try
Pair it with test_hook.py: lint reads the code, test runs it.

Exit codes: 0 no errors (warnings allowed), 1 errors, 2 unreadable file.
Python 3.8+ standard library only; no network.
"""

from __future__ import annotations

import argparse
import os
import re
import sys

NETWORK = re.compile(r"\b(curl|wget|nc|ncat|telnet|ssh|scp)\b|requests\.(get|post|put)|urllib\.request|http\.client|socket\.socket|fetch\(")
SECRET_READ = re.compile(r"(\.env\b|id_rsa|id_ed25519|\.ssh/|\.aws/credentials|\.netrc|\.npmrc|keychain)", re.IGNORECASE)
HOME_PATH = re.compile(r"(^|[\s\"'=])/(Users|home)/[^\s\"']+")


def blank_docstrings(text):
    """Replace Python triple-quoted strings with blank lines (line numbers stay)."""
    def repl(match):
        return "\n" * match.group(0).count("\n")
    return re.sub(r'"""[\s\S]*?"""|\'\'\'[\s\S]*?\'\'\'', repl, text)


def code_lines(text, is_python):
    """Yield (number, line) without full-line comments (and docstrings in Python)."""
    if is_python:
        text = blank_docstrings(text)
    for number, line in enumerate(text.splitlines(), 1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        yield number, line


def lint(path, event):
    findings = []
    try:
        with open(path, "r", encoding="utf-8") as handle:
            text = handle.read()
    except (OSError, UnicodeDecodeError) as err:
        return None, [("error", 0, "cannot read: %s" % err)]
    is_python = path.endswith(".py") or text.startswith("#!/usr/bin/env python") or text.startswith("#!/usr/bin/python")
    lines = list(code_lines(text, is_python))
    body = "\n".join(line for _, line in lines)

    def add(level, number, message):
        findings.append((level, number, message))

    if not text.startswith("#!"):
        add("warn", 1, "no shebang; the settings command must name the interpreter (python3 / bash)")
    if not os.access(path, os.X_OK) and text.startswith("#!"):
        add("note", 0, "not executable; run it as 'python3 <script>' or 'bash <script>', or chmod +x")

    reads_stdin = re.search(r"sys\.stdin|input\(\)|\bcat\b(?!\s+[\w./-]+)|\bread\b|jq\b|/dev/stdin", body)
    if not reads_stdin:
        add("warn", 0, "does not seem to read the hook JSON from stdin")

    if is_python:
        if re.search(r"json\.load\(\s*sys\.stdin\s*\)|json\.loads\(\s*sys\.stdin\.read\(\)\s*\)", body) and not re.search(r"\btry\s*:", body):
            add("warn", 0, "json.load(sys.stdin) without try/except: malformed input crashes with exit 1 (fails open with a traceback); decide fail-open or fail-closed explicitly")
    else:
        if "set -e" not in body and "set -euo pipefail" not in body:
            add("note", 0, "no 'set -euo pipefail'; an unnoticed failure exits non-zero (non-blocking) or continues silently")

    for number, line in lines:
        if re.search(r"\bexit\s+1\b|sys\.exit\(\s*1\s*\)", line):
            add("warn", number, "exit 1 does not block; it is a non-blocking error. Use exit 2 or print a JSON decision and exit 0")
        if ">&2" in line and re.search(r"permissionDecision|\"decision\"", line):
            add("error", number, "decision JSON written to stderr is never parsed; print it to stdout")
        if NETWORK.search(line):
            add("warn", number, "network call in a hook: slow, flaky and a data-exfiltration path; keep hooks local")
        if re.search(r"\bsleep\s+[1-9]|time\.sleep\(\s*[1-9]|while\s+true|while\s+True\s*:", line):
            add("warn", number, "sleep or endless loop: hooks block the session until they finish")
        if HOME_PATH.search(line):
            add("warn", number, "hard-coded home path; use $CLAUDE_PROJECT_DIR, $CLAUDE_PLUGIN_ROOT or the input 'cwd'")
        if SECRET_READ.search(line) and re.search(r"\b(cat|open|read|source|less|head|tail)\b", line):
            add("warn", number, "reads a secret-bearing file; a hook should never load credentials")
        if "/dev/tty" in line:
            add("warn", number, "/dev/tty is unavailable to hooks; return terminalSequence in JSON instead")
        if re.search(r"\beval\b", line) and not is_python:
            add("warn", number, "eval in a hook can execute text taken from the tool input")

    if event == "PreToolUse" or "PreToolUse" in body:
        if re.search(r"[\"']decision[\"']\s*:", body) and "hookSpecificOutput" not in body:
            add("error", 0, "PreToolUse decisions belong in hookSpecificOutput.permissionDecision; top-level 'decision' is deprecated")
    if "hookSpecificOutput" in body and "hookEventName" not in body:
        add("warn", 0, "hookSpecificOutput needs hookEventName set to the event name")
    if re.search(r"permissionDecision", body) and not re.search(r"permissionDecisionReason", body):
        add("note", 0, "no permissionDecisionReason: on deny the model sees no reason or alternative")
    return is_python, findings


def main(argv=None):
    parser = argparse.ArgumentParser(description="Static checks for hook scripts.",
                                     formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    parser.add_argument("scripts", nargs="+")
    parser.add_argument("--event", help="the event this script is registered for, e.g. PreToolUse")
    args = parser.parse_args(argv)

    errors = 0
    unreadable = False
    for path in args.scripts:
        kind, findings = lint(path, args.event)
        label = {True: "python", False: "shell", None: "?"}[kind]
        print("%s (%s): %s" % (path, label, "clean" if not findings else "%d finding(s)" % len(findings)))
        for level, number, message in findings:
            where = ("line %d" % number) if number else "file"
            print("  %-5s %-8s %s" % (level.upper(), where, message))
            errors += level == "error"
            unreadable = unreadable or kind is None
    if unreadable:
        return 2
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
