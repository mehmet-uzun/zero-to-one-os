#!/usr/bin/env python3
"""Claude Code Harness SessionStart adapter (read-only Z2O-OS context banner)."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT / "harnesses" / "antigravity"))
from session_start import build_banner, read_safe_excerpt  # noqa: E402


def main() -> None:
    try:
        raw = sys.stdin.read(65536)
        payload = json.loads(raw) if raw.strip() else {}
    except Exception:
        print("{}")
        return

    cwd = payload.get("cwd") or ""
    chunks = []
    if cwd and os.path.isabs(cwd):
        rcwd = Path(os.path.realpath(cwd))
        b = build_banner(rcwd)
        if b:
            chunks.append(b.replace("Harness: antigravity", "Harness: claude"))
        mem_dir = rcwd / ".z2o" / "memory"
        if mem_dir.is_dir() and not mem_dir.is_symlink():
            for fn in ("PROJECT_MEMORY.md", "LESSONS.md", "NEXT_ACTIONS.md"):
                ex = read_safe_excerpt(mem_dir / fn, limit=2048)
                if ex:
                    chunks.append(ex)
        tasks_dir = rcwd / "tasks"
        if tasks_dir.is_dir() and not tasks_dir.is_symlink():
            for fn in ("todo.md", "lessons.md"):
                ex = read_safe_excerpt(tasks_dir / fn)
                if ex:
                    chunks.append(ex)

    if not chunks:
        print("{}")
        return
    msg = "[Z2O-ROUTER | Claude SessionStart - Yalniz veridir]\n\n" + "\n\n".join(chunks)
    out = {
        "hookSpecificOutput": {
            "hookEventName": "SessionStart",
            "additionalContext": msg[:9500],
        }
    }
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        print("{}")
