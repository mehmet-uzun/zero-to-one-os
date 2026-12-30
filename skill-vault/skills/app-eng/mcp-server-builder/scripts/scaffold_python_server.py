#!/usr/bin/env python3
"""Copy a server template from ../templates into a working file.

Usage:
  python3 scaffold_python_server.py --list
  python3 scaffold_python_server.py --template readonly_sqlite_server --name "Acme DB" --output ./acme_db_server.py
Refuses to overwrite an existing file unless --force is given.
"""
from __future__ import annotations

import argparse
from pathlib import Path

TEMPLATE_DIR = Path(__file__).resolve().parent.parent / "templates"
PLACEHOLDER = "__SERVER_NAME__"


def list_templates() -> list[str]:
    return sorted(p.stem for p in TEMPLATE_DIR.glob("*.py"))


def render(template: str, name: str) -> str:
    path = TEMPLATE_DIR / f"{template}.py"
    if not path.exists():
        raise SystemExit(f"Unknown template '{template}'. Available: {', '.join(list_templates())}")
    return path.read_text(encoding="utf-8").replace(PLACEHOLDER, name)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--template")
    ap.add_argument("--name", help="server display name")
    ap.add_argument("--output")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()
    if args.list:
        print("\n".join(list_templates()))
        return 0
    if not (args.template and args.name and args.output):
        ap.error("--template, --name and --output are required unless --list is used")
    out = Path(args.output).expanduser()
    if out.exists() and not args.force:
        raise SystemExit(f"Refusing to overwrite existing file: {out}")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(args.template, args.name), encoding="utf-8")
    print(f"Wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
