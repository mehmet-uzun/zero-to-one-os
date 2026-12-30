#!/usr/bin/env python3
"""Compare two dated competitor snapshots and print an intelligence card for changed signals only.

Snapshot format (JSON):
{
  "competitor": "acme",
  "captured": "2026-01-15",
  "signals": {
    "web_page": {"pricing": "Starter 10 / Pro 30", "homepage_headline": "..."},
    "hiring":   {"open_engineering_roles": 12},
    "news":     {"latest": ["Raised funding", "New partnership"]}
  }
}

Usage:
  python3 snapshot_diff.py OLD.json NEW.json [--output card.md] [--force]

Behaviour:
  - Standard library only, local files only, no network, no symlink inputs, inputs capped at 2 MB.
  - Prints nothing and exits 0 when no signal changed (no report is written).
  - Exits 2 on invalid input.
  - Refuses to overwrite --output unless --force is given.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

MAX_BYTES = 2 * 1024 * 1024
SIGNAL_TYPES = {"web_page", "social", "news", "hiring", "financial"}


def load(path_text: str) -> dict:
    path = Path(path_text)
    if path.is_symlink():
        raise ValueError(f"symlink inputs are not allowed: {path}")
    if not path.is_file():
        raise ValueError(f"input file not found: {path}")
    if path.stat().st_size > MAX_BYTES:
        raise ValueError(f"input exceeds {MAX_BYTES} bytes: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid JSON in {path}: {exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("signals"), dict):
        raise ValueError(f"{path}: expected an object with a 'signals' object")
    for kind, items in data["signals"].items():
        if not isinstance(items, dict):
            raise ValueError(f"{path}: signals.{kind} must be an object of key/value pairs")
    return data


def short(value, limit: int = 160) -> str:
    text = json.dumps(value, ensure_ascii=False) if not isinstance(value, str) else value
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 3] + "..."


def diff(old: dict, new: dict) -> list[dict]:
    changes = []
    kinds = sorted(set(old["signals"]) | set(new["signals"]))
    for kind in kinds:
        before = old["signals"].get(kind, {})
        after = new["signals"].get(kind, {})
        for key in sorted(set(before) | set(after)):
            if key not in before:
                changes.append({"signal": kind, "key": key, "change": "added", "old": None, "new": after[key]})
            elif key not in after:
                changes.append({"signal": kind, "key": key, "change": "removed", "old": before[key], "new": None})
            elif before[key] != after[key]:
                changes.append({"signal": kind, "key": key, "change": "changed", "old": before[key], "new": after[key]})
    return changes


def render(old: dict, new: dict, changes: list[dict]) -> str:
    name = new.get("competitor") or old.get("competitor") or "competitor"
    lines = [
        f"# Intelligence card: {name}",
        "",
        f"Compared: {old.get('captured', 'unknown')} -> {new.get('captured', 'unknown')}",
        f"Changed signals: {len(changes)}",
        "",
        "| Signal | Key | Change | Before | After |",
        "|---|---|---|---|---|",
    ]
    for c in changes:
        old_text = short(c["old"]) if c["old"] is not None else "-"
        new_text = short(c["new"]) if c["new"] is not None else "-"
        lines.append(f"| {c['signal']} | {c['key']} | {c['change']} | {old_text} | {new_text} |")
    lines += [
        "",
        "## So what (fill in)",
        "",
        "- What it means for us:",
        "- Evidence strength (TESTED / PARTIAL / INFERRED):",
        "- Recommended response and owner:",
        "- Response deadline (funding 48 hours, price change or major release 1 week, customer loss 2 weeks):",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Diff two competitor snapshots and emit a card for changed signals only.")
    parser.add_argument("old")
    parser.add_argument("new")
    parser.add_argument("--output", help="write the card to this .md file instead of stdout")
    parser.add_argument("--force", action="store_true", help="overwrite --output if it exists")
    args = parser.parse_args()
    try:
        old, new = load(args.old), load(args.new)
        if old.get("competitor") and new.get("competitor") and old["competitor"] != new["competitor"]:
            raise ValueError("snapshots belong to different competitors")
        unknown = (set(old["signals"]) | set(new["signals"])) - SIGNAL_TYPES
        if unknown:
            print(f"note: non-standard signal types: {', '.join(sorted(unknown))}", file=sys.stderr)
        changes = diff(old, new)
        if not changes:
            return 0
        card = render(old, new, changes)
        if args.output:
            out = Path(args.output)
            if out.suffix.lower() != ".md":
                raise ValueError("--output must end with .md")
            if out.exists() and not args.force:
                raise ValueError(f"output exists, use --force to overwrite: {out}")
            out.write_text(card, encoding="utf-8")
            print(f"wrote {out}")
        else:
            print(card)
        return 0
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
