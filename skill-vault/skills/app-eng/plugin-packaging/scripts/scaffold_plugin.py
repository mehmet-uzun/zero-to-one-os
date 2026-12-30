#!/usr/bin/env python3
"""scaffold_plugin.py: create a plugin skeleton and register it in a marketplace file.

Creates <marketplace-root>/plugins/<name>/ with .claude-plugin/plugin.json, skills/, a README
stub and a .gitignore for local state files; adds an entry to
<marketplace-root>/.claude-plugin/marketplace.json (created when missing, unless --no-register).

Usage:
    python3 scaffold_plugin.py NAME --marketplace-root . --description "What it does" \
        [--author-name NAME] [--keywords a,b] [--category productivity] [--no-register]
    python3 scaffold_plugin.py --self-test

Requires: python3 standard library. Writes only under --marketplace-root.
Exit codes: 0 done, 1 refused (exists, bad name), 2 bad invocation.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def write_json(path: Path, data: dict) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def scaffold(name, root, description, author, keywords, category, register):
    if not NAME_RE.match(name):
        raise SystemExit(f"refused: '{name}' is not kebab-case (lowercase letters, digits, single hyphens)")
    plugin_dir = root / "plugins" / name
    if plugin_dir.exists():
        raise SystemExit(f"refused: {plugin_dir} already exists")
    market = root / ".claude-plugin" / "marketplace.json"
    data = None
    if register:
        if market.exists():
            data = json.loads(market.read_text(encoding="utf-8"))
            if any(p.get("name") == name for p in data.get("plugins", [])):
                raise SystemExit(f"refused: '{name}' is already registered in {market}")
        else:
            data = {"name": root.resolve().name, "owner": {"name": author or "Unknown"}, "plugins": []}
    (plugin_dir / ".claude-plugin").mkdir(parents=True)
    (plugin_dir / "skills").mkdir()
    manifest = {"name": name, "version": "0.1.0", "description": description}
    if author:
        manifest["author"] = {"name": author}
    if keywords:
        manifest["keywords"] = keywords
    write_json(plugin_dir / ".claude-plugin" / "plugin.json", manifest)
    (plugin_dir / "README.md").write_text(
        f"# {name}\n\n{description}\n\n## Install\n\n```\n/plugin marketplace add <source>\n/plugin install {name}@<marketplace-name>\n```\n\n"
        "## Components\n\nList each skill, agent, command and hook with one line on when it triggers.\n", encoding="utf-8")
    (plugin_dir / ".gitignore").write_text(".claude/*.local.md\n.DS_Store\nnode_modules/\n", encoding="utf-8")
    if register:
        entry = {"name": name, "source": f"./plugins/{name}", "description": description, "version": "0.1.0"}
        if category:
            entry["category"] = category
        if keywords:
            entry["keywords"] = keywords
        data.setdefault("plugins", []).append(entry)
        market.parent.mkdir(parents=True, exist_ok=True)
        write_json(market, data)
    print(f"created {plugin_dir}")
    if register:
        print(f"registered in {market}")
    print("next: add components, then `claude plugin validate <dir> --strict`")


def self_test() -> int:
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        scaffold("demo-tools", root, "Demo", "Acme Team", ["demo"], "productivity", True)
        assert (root / "plugins/demo-tools/.claude-plugin/plugin.json").exists()
        assert json.loads((root / ".claude-plugin/marketplace.json").read_text())["plugins"][0]["name"] == "demo-tools"
        try:
            scaffold("demo-tools", root, "Demo", None, [], None, True)
        except SystemExit:
            pass
        else:
            raise AssertionError("duplicate not refused")
        try:
            scaffold("Bad_Name", root, "x", None, [], None, True)
        except SystemExit:
            pass
        else:
            raise AssertionError("bad name not refused")
    print("self-test ok")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("name", nargs="?")
    ap.add_argument("--marketplace-root", default=".")
    ap.add_argument("--description", default="")
    ap.add_argument("--author-name")
    ap.add_argument("--keywords", default="")
    ap.add_argument("--category")
    ap.add_argument("--no-register", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if not a.name or not a.description:
        ap.error("NAME and --description are required")
    kw = [k.strip() for k in a.keywords.split(",") if k.strip()]
    scaffold(a.name, Path(a.marketplace_root), a.description, a.author_name, kw, a.category, not a.no_register)
    return 0


if __name__ == "__main__":
    sys.exit(main())
