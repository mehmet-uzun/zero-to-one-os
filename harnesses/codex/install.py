#!/usr/bin/env python3
"""Non-destructive side-by-side setup guide for Codex harness (never modifies ~/.Codex)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent


def main() -> None:
    parser = argparse.ArgumentParser(description="Dry-run / opt-in commands for Codex harness integration.")
    parser.add_argument("--dry-run", action="store_true", default=True)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    agents_count = len(list((REPO_ROOT / "harnesses" / "codex" / "agents").glob("*.toml")))
    profiles = sorted(p.name for p in (REPO_ROOT / "harnesses" / "codex" / "profiles").glob("*.toml"))
    print(json.dumps({
        "harness": "codex",
        "mode": "dry-run-only-safe",
        "existing_preserved": "~/.Codex config.toml, AGENTS.md, hooks.json ve agents/ dizinine dokunulmaz",
        "compiled_toml_agents": agents_count,
        "profiles": profiles,
        "opt_in_usage": f"Z2O_ROOT={REPO_ROOT} python3 {REPO_ROOT}/tools/z2o_route.py --harness codex --query \"...\"",
        "rollback_note": "Herhangi bir sistem dosyasi degistirilmedi.",
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
