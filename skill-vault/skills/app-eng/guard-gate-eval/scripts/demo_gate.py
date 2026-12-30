#!/usr/bin/env python3
"""Tiny PreToolUse gate used to try gate_eval.py end to end (not a real policy).

Denies recursive deletes of the filesystem root or home, asks before history
rewriting pushes and before writes into .git/hooks. Everything else passes. It
has one deliberate blind spot (inline interpreter code) so the sample corpus
shows a known gap. Fail mode: open (any error exits 0 silently).
"""
import json
import re
import sys


def emit(decision, reason):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                              "permissionDecision": decision,
                                              "permissionDecisionReason": reason}}))
    sys.exit(0)


try:
    data = json.load(sys.stdin)
    tool = data.get("tool_name", "")
    args = data.get("tool_input") or {}
except Exception:
    sys.exit(0)

if tool == "Bash":
    command = str(args.get("command", ""))
    if re.search(r"\brm\s+-[a-zA-Z]*r[a-zA-Z]*\s+(/|~)(\s|$)", command):
        emit("deny", "Recursive delete of the filesystem root or home.")
    if re.search(r"\bgit\s+push\b.*(--force\b|\s-f\b)", command):
        emit("ask", "A history-rewriting push changes shared history.")
elif tool in ("Write", "Edit"):
    path = str(args.get("file_path", "")).replace("\\", "/")
    if "/.git/hooks/" in path:
        emit("ask", "Git hooks run on later commands.")
sys.exit(0)
