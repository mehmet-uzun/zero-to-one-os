#!/usr/bin/env python3
"""Non-destructive side-by-side installer for Antigravity harness (defaults to --dry-run)."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
SRC_PLUGINS = REPO_ROOT / "plugins"
DST_PLUGINS = Path.home() / ".gemini" / "config" / "plugins"


def main() -> None:
    parser = argparse.ArgumentParser(description="Install z2o-* plugins side-by-side into Antigravity (never touches agy-*).")
    parser.add_argument("--dry-run", action="store_true", default=True)
    parser.add_argument("--apply", action="store_true", help="Copy z2o-* plugins side-by-side")
    args = parser.parse_args()

    z2o_dirs = sorted(p for p in SRC_PLUGINS.iterdir() if p.is_dir() and p.name.startswith("z2o-"))
    plan = [{"plugin": p.name, "src": str(p), "dst": str(DST_PLUGINS / p.name)} for p in z2o_dirs]

    if not args.apply:
        print(json.dumps({
            "harness": "antigravity",
            "mode": "dry-run",
            "existing_preserved": "Mevcut agy-* ve ucuncu taraf pluginlere dokunulmaz",
            "would_install_count": len(plan),
            "plugins": [x["plugin"] for x in plan],
            "apply_command": f"python3 {Path(__file__).resolve()} --apply",
            "rollback_note": "Geri alma: ~/.gemini/config/plugins/z2o-* klasorlerini trash ile tasi",
        }, indent=2, ensure_ascii=False))
        return

    DST_PLUGINS.mkdir(parents=True, exist_ok=True)
    for item in plan:
        dst = Path(item["dst"])
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(item["src"], dst)
    print(json.dumps({"harness": "antigravity", "mode": "applied", "installed": [x["plugin"] for x in plan]}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
