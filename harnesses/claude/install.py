#!/usr/bin/env python3
"""Non-destructive side-by-side setup guide for Claude Code harness (never modifies ~/.claude)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent


def main() -> None:
    parser = argparse.ArgumentParser(description="Dry-run / opt-in commands for Claude Code marketplace install.")
    parser.add_argument("--dry-run", action="store_true", default=True)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    commands = [
        f"claude plugin marketplace add {REPO_ROOT}",
        "claude plugin install z2o-os@zero-to-one-os",
        "claude plugin install z2o-router@zero-to-one-os",
        "claude plugin install z2o-commands@zero-to-one-os",
    ]
    print(json.dumps({
        "harness": "claude",
        "mode": "dry-run-only-safe",
        "existing_preserved": "~/.claude icindeki mevcut kurulum ve ayarlara dokunulmaz",
        "marketplace_manifest": str(REPO_ROOT / ".claude-plugin" / "marketplace.json"),
        "opt_in_commands": commands,
        "rollback_command": "claude plugin marketplace remove zero-to-one-os",
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
