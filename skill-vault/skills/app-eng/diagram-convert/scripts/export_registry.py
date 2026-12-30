#!/usr/bin/env python3
"""Project a diagram's ``data-block-*`` attributes into a registry JSON sidecar.

For diagrams drawn with the traceable block decomposition pattern (tree nodes
carrying ``data-block-id``). The registry is a projection of the source, not a
second source of truth: every value comes verbatim from an attribute literally
present in the HTML, in document order, with no timestamp or inferred field.

    python3 export_registry.py diagram.html              # diagram.registry.json
    python3 export_registry.py diagram.html out.json     # explicit path
    python3 export_registry.py diagram.html --check      # structural check only

``--check`` is the separate, explicit structural step: duplicate IDs, parents
that do not resolve, and parent cycles. It writes nothing and exits 1 when it
finds a problem. Export itself never validates or repairs; it mirrors the source.

Exit codes: 0 ok, 1 structural problems found (--check), 2 invalid input.
Standard library only; no network access. Written for this skill from the
registry procedure in ../references/export-registry.md.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

# JSON key order follows the reference schema.
FIELDS = (
    ("id", "data-block-id"),
    ("parent", "data-block-parent"),
    ("name", "data-block-name"),
    ("input", "data-block-input"),
    ("output", "data-block-output"),
    ("constraint", "data-block-constraint"),
    ("assumption", "data-block-assumption"),
    ("impl", "data-block-impl"),
)
FIGURE_SVG_RE = re.compile(r"<svg\b[^>]*\brole\s*=\s*[\"']img[\"']", re.IGNORECASE)


class InputError(ValueError):
    """Raised for input the export must refuse."""


class BlockCollector(HTMLParser):
    """Collect elements carrying ``data-block-id`` in document order."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.blocks: list[dict[str, str]] = []

    def _collect(self, attrs: list[tuple[str, str | None]]) -> None:
        values = {name.lower(): value for name, value in attrs if value is not None}
        if "data-block-id" not in values:
            return
        block: dict[str, str] = {}
        for key, attribute in FIELDS:
            if attribute in values:
                block[key] = values[attribute].strip()
        self.blocks.append(block)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._collect(attrs)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._collect(attrs)


def collect_blocks(html: str) -> list[dict[str, str]]:
    collector = BlockCollector()
    collector.feed(html)
    collector.close()
    return collector.blocks


def build_registry(source: Path, html: str) -> dict[str, object]:
    if len(FIGURE_SVG_RE.findall(html)) > 1:
        raise InputError(
            "source holds more than one diagram figure (a gallery or "
            "multi-diagram page); pick a specific diagram file"
        )
    blocks = collect_blocks(html)
    if not blocks:
        raise InputError(
            "no data-block-id attributes in the source; this diagram does not use "
            "the traceable block decomposition pattern, so there is no registry"
        )
    return {"source": source.name, "blocks": blocks}


def structural_problems(blocks: list[dict[str, str]]) -> list[str]:
    problems: list[str] = []
    seen: dict[str, int] = {}
    for block in blocks:
        seen[block["id"]] = seen.get(block["id"], 0) + 1
    for block_id, count in seen.items():
        if count > 1:
            problems.append(f"duplicate id {block_id!r} ({count} blocks)")
    for block in blocks:
        if not block.get("name"):
            problems.append(f"block {block['id']!r} has no data-block-name")
        parent = block.get("parent")
        if parent is not None and parent not in seen:
            problems.append(f"block {block['id']!r} names missing parent {parent!r}")
    parents: dict[str, list[str]] = {}
    for block in blocks:
        parents.setdefault(block["id"], [])
        if block.get("parent") is not None:
            parents[block["id"]].append(block["parent"])
    problems.extend(f"parent cycle: {' -> '.join(cycle)}" for cycle in parent_cycles(parents))
    return problems


def parent_cycles(parents: dict[str, list[str]]) -> list[list[str]]:
    """Return each parent cycle once (iterative DFS; duplicate IDs keep all edges)."""
    white, grey, black = 0, 1, 2
    color = {node: white for node in parents}
    cycles: list[list[str]] = []
    seen: set[frozenset[str]] = set()
    for start in parents:
        if color[start] != white:
            continue
        path = [start]
        stack = [iter(parents[start])]
        color[start] = grey
        while stack:
            advanced = False
            for parent in stack[-1]:
                if parent not in color:
                    continue  # unresolved parent, reported separately
                if color[parent] == grey:
                    cycle = path[path.index(parent) :] + [parent]
                    key = frozenset(cycle)
                    if key not in seen:
                        seen.add(key)
                        cycles.append(cycle)
                elif color[parent] == white:
                    color[parent] = grey
                    path.append(parent)
                    stack.append(iter(parents[parent]))
                    advanced = True
                    break
            if not advanced:
                color[path.pop()] = black
                stack.pop()
    return cycles


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Emit or check the data-block registry of a diagram HTML file."
    )
    parser.add_argument("source", type=Path, help="source .html diagram file")
    parser.add_argument(
        "output",
        type=Path,
        nargs="?",
        help="output path (default: <source-stem>.registry.json next to the source)",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="report duplicate ids, unresolved parents, and cycles; write nothing",
    )
    args = parser.parse_args(argv)

    source: Path = args.source
    if not source.is_file():
        print(f"error: source not found: {source}", file=sys.stderr)
        return 2
    try:
        html = source.read_text(encoding="utf-8")
        registry = build_registry(source, html)
    except (InputError, UnicodeDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    blocks = registry["blocks"]
    assert isinstance(blocks, list)
    if args.check:
        problems = structural_problems(blocks)
        for problem in problems:
            print(problem)
        print(f"{len(blocks)} blocks, {len(problems)} problem(s)")
        return 1 if problems else 0

    output = (
        args.output
        if args.output is not None
        else source.with_name(source.stem + ".registry.json")
    )
    text = json.dumps(registry, indent=2, ensure_ascii=False) + "\n"
    output.write_text(text, encoding="utf-8")
    print(f"{output} ({len(blocks)} blocks, {len(text.encode('utf-8'))} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
