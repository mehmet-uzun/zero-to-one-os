#!/usr/bin/env python3
"""bump_version.py: bump a plugin version in plugin.json and its marketplace entry together.

The manifest version wins over the marketplace entry at load time, so a drift between the two
silently pins users to the older number. This script changes both or neither.

Usage:
    python3 bump_version.py NAME major|minor|patch [--marketplace-root .] [--dry-run]
    python3 bump_version.py --self-test

Layout assumed: <root>/plugins/<NAME>/.claude-plugin/plugin.json and
<root>/.claude-plugin/marketplace.json (entry may omit version).
Requires: python3 standard library. Exit codes: 0 done, 1 refused, 2 bad invocation.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

SEMVER = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")


def bump(version: str, part: str) -> str:
    m = SEMVER.match(version)
    if not m:
        raise SystemExit(f"refused: '{version}' is not MAJOR.MINOR.PATCH")
    ma, mi, pa = map(int, m.groups())
    return {"major": f"{ma + 1}.0.0", "minor": f"{ma}.{mi + 1}.0", "patch": f"{ma}.{mi}.{pa + 1}"}[part]


def write_json(path: Path, data: dict) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def run(name: str, part: str, root: Path, dry: bool) -> str:
    pj = root / "plugins" / name / ".claude-plugin" / "plugin.json"
    mj = root / ".claude-plugin" / "marketplace.json"
    for p in (pj, mj):
        if not p.exists():
            raise SystemExit(f"refused: missing {p}")
    manifest = json.loads(pj.read_text(encoding="utf-8"))
    market = json.loads(mj.read_text(encoding="utf-8"))
    entry = next((e for e in market.get("plugins", []) if e.get("name") == name), None)
    if entry is None:
        raise SystemExit(f"refused: '{name}' not in {mj}")
    old = manifest.get("version", "0.0.0")
    if "version" in entry and entry["version"] != old:
        raise SystemExit(f"refused: drift, plugin.json={old} but marketplace entry={entry['version']}; reconcile first")
    new = bump(old, part)
    manifest["version"] = new
    entry["version"] = new
    if not dry:
        write_json(pj, manifest)
        write_json(mj, market)
    print(f"{name}: {old} -> {new}" + (" (dry run)" if dry else ""))
    return new


def self_test() -> int:
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / "plugins/x/.claude-plugin").mkdir(parents=True)
        (root / ".claude-plugin").mkdir()
        write_json(root / "plugins/x/.claude-plugin/plugin.json", {"name": "x", "version": "1.2.3"})
        write_json(root / ".claude-plugin/marketplace.json", {"name": "m", "plugins": [{"name": "x", "source": "./plugins/x", "version": "1.2.3"}]})
        assert run("x", "minor", root, False) == "1.3.0"
        assert json.loads((root / ".claude-plugin/marketplace.json").read_text())["plugins"][0]["version"] == "1.3.0"
        write_json(root / ".claude-plugin/marketplace.json", {"name": "m", "plugins": [{"name": "x", "source": "./plugins/x", "version": "9.9.9"}]})
        try:
            run("x", "patch", root, False)
        except SystemExit:
            pass
        else:
            raise AssertionError("drift not refused")
    print("self-test ok")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("name", nargs="?")
    ap.add_argument("part", nargs="?", choices=["major", "minor", "patch"])
    ap.add_argument("--marketplace-root", default=".")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if not a.name or not a.part:
        ap.error("NAME and PART are required")
    run(a.name, a.part, Path(a.marketplace_root), a.dry_run)
    return 0


if __name__ == "__main__":
    sys.exit(main())
