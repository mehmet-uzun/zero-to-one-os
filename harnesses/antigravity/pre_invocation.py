#!/usr/bin/env python3
"""Antigravity Harness PreInvocation adapter -> unified tools/z2o_route.py."""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT / "tools"))

from z2o_route import (  # noqa: E402
    format_hook_envelope,
    is_silent_prompt,
    log_decision,
    route_prompt,
)


def main() -> None:
    try:
        raw = sys.stdin.read(131072)
        payload = json.loads(raw) if raw.strip() else {}
    except Exception:
        print("{}")
        return

    if int(payload.get("invocationNum", 0)) != 0:
        print("{}")
        return

    prompt = str(payload.get("lastUserInput") or "").strip()
    if is_silent_prompt(prompt):
        print("{}")
        return

    result = route_prompt(prompt, cwd=payload.get("cwd"), top_k=3, harness="antigravity")
    env = format_hook_envelope(result)
    log_decision(prompt, result, "injected" if env else "silent_general")
    print(json.dumps(env, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        print("{}")
