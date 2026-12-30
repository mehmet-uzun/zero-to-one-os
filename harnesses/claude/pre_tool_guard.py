#!/usr/bin/env python3
"""Claude Code Harness PreToolUse guard: blocks destructive rm -rf, force push, and hard reset."""

from __future__ import annotations

import json
import re
import sys

BLOCKED_PATTERNS = [
    (re.compile(r"\brm\s+-[a-zA-Z]*r[a-zA-Z]*f|\brm\s+-[a-zA-Z]*f[a-zA-Z]*r"), "Yikici rm -rf yasaktir; onayli silmede trash kullan."),
    (re.compile(r"\bgit\s+reset\s+--hard\b"), "git reset --hard yasaktir; gerekirse git reset --keep kullan."),
    (re.compile(r"\bgit\s+push\b[^\n]*(--force|-f\b)"), "git push --force yasaktir; push islemini yalniz kullanici yapar."),
]


def main() -> None:
    try:
        raw = sys.stdin.read(65536)
        payload = json.loads(raw) if raw.strip() else {}
    except Exception:
        print("{}")
        return

    tool_input = payload.get("tool_input") or {}
    cmd = str(tool_input.get("command") or "")
    for rx, reason in BLOCKED_PATTERNS:
        if rx.search(cmd):
            out = {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": f"[Z2O-GUARD] {reason}",
                }
            }
            print(json.dumps(out, ensure_ascii=False))
            return
    print("{}")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        print("{}")
