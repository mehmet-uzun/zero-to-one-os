#!/usr/bin/env python3
"""Zero-to-One OS 3-Harness Manager (Antigravity | Claude Code | Codex).

Provides unified status inspection, cross-harness routing tests, and
non-destructive opt-in installer invocation (--dry-run by default).
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HARNESSES_DIR = ROOT / "harnesses"
sys.path.insert(0, str(ROOT / "tools"))
from z2o_route import HARNESS_PROFILES, format_hook_envelope, route_prompt  # noqa: E402


def harness_status() -> dict:
    out = {}
    for name, prof in HARNESS_PROFILES.items():
        hdir = HARNESSES_DIR / name
        out[name] = {
            "label": prof["label"],
            "dir": str(hdir),
            "ready": hdir.is_dir() and (hdir / "hooks.json").is_file() and (hdir / "install.py").is_file(),
            "hooks_file": str(hdir / "hooks.json"),
            "installer": str(hdir / "install.py"),
            "models": prof["models"],
            "toml_agents_count": len(list((hdir / "agents").glob("*.toml"))) if (hdir / "agents").is_dir() else 0,
        }
    return {"status": "ok", "router": str(ROOT / "tools" / "z2o_route.py"), "harnesses": out}


def main() -> None:
    parser = argparse.ArgumentParser(description="Zero-to-One OS 3-Harness Manager")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("status", help="Inspect all 3 harness adapters")

    p_r = sub.add_parser("route", help="Route a prompt through a specific harness")
    p_r.add_argument("--harness", choices=["auto", "antigravity", "claude", "codex"], default="auto")
    p_r.add_argument("--query", required=True)
    p_r.add_argument("--cwd", default=None)
    p_r.add_argument("--envelope", action="store_true")

    p_i = sub.add_parser("install", help="Run a harness non-destructive installer (defaults to --dry-run)")
    p_i.add_argument("--harness", choices=["antigravity", "claude", "codex"], required=True)
    p_i.add_argument("--apply", action="store_true", help="Explicitly apply side-by-side install (never overwrites legacy configs)")

    p_s = sub.add_parser("setup", help="Forward arguments to tools/z2o_setup.py (onboarding, need, discover, import, contribute)")
    p_s.add_argument("setup_args", nargs=argparse.REMAINDER)

    args = parser.parse_args()
    if args.cmd == "status":
        print(json.dumps(harness_status(), indent=2, ensure_ascii=False))
        return

    if args.cmd == "route":
        res = route_prompt(args.query, cwd=args.cwd, harness=args.harness)
        payload = format_hook_envelope(res) if args.envelope else res
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return

    if args.cmd == "install":
        inst = HARNESSES_DIR / args.harness / "install.py"
        cmd = [sys.executable, str(inst), "--apply" if args.apply else "--dry-run"]
        proc = subprocess.run(cmd, text=True)
        sys.exit(proc.returncode)

    if args.cmd == "setup":
        setup_script = ROOT / "tools" / "z2o_setup.py"
        cmd = [sys.executable, str(setup_script), *args.setup_args]
        proc = subprocess.run(cmd, text=True)
        sys.exit(proc.returncode)


if __name__ == "__main__":
    main()
