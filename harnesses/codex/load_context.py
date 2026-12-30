#!/usr/bin/env python3
"""Codex Harness SessionStart adapter (read-only Z2O-OS + tasks context loader)."""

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
        payload = {}

    cwd = payload.get("cwd") or os.getcwd()
    chunks = []
    if cwd and os.path.isabs(cwd):
        rcwd = Path(os.path.realpath(cwd))
        b = build_banner(rcwd)
        if b:
            chunks.append(b.replace("Harness: antigravity", "Harness: codex"))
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

    out = {
        "harness": "codex",
        "status": "ok",
        "context": "\n\n".join(chunks)[:9000] if chunks else "",
        "agents_dir": str(REPO_ROOT / "harnesses" / "codex" / "agents"),
    }
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        print("{}")
