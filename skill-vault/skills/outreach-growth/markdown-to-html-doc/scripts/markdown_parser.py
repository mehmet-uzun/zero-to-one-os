#!/usr/bin/env python3
"""markdown_parser.py: CommonMark-subset parser that emits a JSON block tree.

Stdlib only, no network. Supported: headings 1-6, paragraphs, fenced code
(``` and ~~~), GFM tables with alignment, GFM callouts (> [!NOTE] ...),
blockquotes, ordered/unordered lists with nesting and task checkboxes,
horizontal rules, YAML front matter (skipped; title key used if present),
inline bold, italic, strikethrough, code, links, images.
Raw HTML in the markdown is escaped, never passed through.

A "Table of Contents" / "Contents" / "Icindekiler" section is dropped from the
body (the generated TOC replaces it).

Usage:
    python3 markdown_parser.py --input doc.md --output sections.json
    python3 markdown_parser.py --input - < doc.md
    python3 markdown_parser.py --sample
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any

CALLOUT_RE = re.compile(r"^>\s*\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]\s*$", re.I)
HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
FENCE_RE = re.compile(r"^(```+|~~~+)\s*([^\s`]*)\s*$")
HR_RE = re.compile(r"^(-{3,}|\*{3,}|_{3,})\s*$")
LI_RE = re.compile(r"^(\s*)([-*+]|\d+[.)])\s+(.*)$")
TABLE_DELIM_RE = re.compile(r"^\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$")
TABLE_ROW_RE = re.compile(r"^\s*\|.*\|\s*$")
BQ_RE = re.compile(r"^>\s?(.*)$")
TOC_TITLES = {"table of contents", "contents", "toc", "icindekiler", "içindekiler"}

TR_MAP = str.maketrans({"ç": "c", "ğ": "g", "ı": "i", "ö": "o", "ş": "s", "ü": "u",
                        "Ç": "c", "Ğ": "g", "İ": "i", "I": "i", "Ö": "o", "Ş": "s", "Ü": "u"})
SAFE_URL_RE = re.compile(r"^(https?:|mailto:|#|/|\./|\.\./|data:image/(png|jpe?g|gif|webp);base64,)", re.I)


def slugify(text: str) -> str:
    text = re.sub(r"<[^>]+>", "", text).translate(TR_MAP)
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = re.sub(r"[`*_~]", "", text)
    text = re.sub(r"[^a-zA-Z0-9\s-]", "", text)
    return re.sub(r"[\s-]+", "-", text.strip()).lower() or "section"


def _safe_url(url: str) -> str:
    url = url.strip()
    if SAFE_URL_RE.match(url) or not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", url):
        return html.escape(url, quote=True)
    return "#"  # javascript:, vbscript:, other schemes are neutralised


def render_inline_html(text: str) -> str:
    """Inline markdown to escaped HTML. Code spans are protected from emphasis rules."""
    stash: list[str] = []

    def keep(m: re.Match) -> str:
        stash.append(f"<code>{html.escape(m.group(1))}</code>")
        return f"\x00{len(stash) - 1}\x00"

    out = re.sub(r"`([^`]+)`", keep, text)
    out = html.escape(out, quote=False)
    out = re.sub(r"!\[([^\]]*)\]\(([^)\s]+)(?:\s+&quot;[^)]*&quot;)?\)",
                 lambda m: f'<img src="{_safe_url(html.unescape(m.group(2)))}" alt="{html.escape(html.unescape(m.group(1)), quote=True)}" loading="lazy">', out)
    out = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)",
                 lambda m: f'<a href="{_safe_url(html.unescape(m.group(2)))}">{m.group(1)}</a>', out)
    out = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", out)
    out = re.sub(r"(?<![\w_])__([^_]+)__(?![\w_])", r"<strong>\1</strong>", out)
    out = re.sub(r"(?<![\w*])\*([^*\s][^*]*)\*(?![\w*])", r"<em>\1</em>", out)
    out = re.sub(r"(?<![\w_])_([^_\s][^_]*)_(?![\w_])", r"<em>\1</em>", out)
    out = re.sub(r"~~([^~]+)~~", r"<del>\1</del>", out)
    return re.sub(r"\x00(\d+)\x00", lambda m: stash[int(m.group(1))], out)


def _split_row(row: str) -> list[str]:
    return [c.strip() for c in row.strip().strip("|").split("|")]


def parse_table(lines: list[str], i: int) -> tuple[dict, int]:
    headers = _split_row(lines[i])
    aligns = []
    for cell in _split_row(lines[i + 1]):
        aligns.append("center" if cell.startswith(":") and cell.endswith(":") else
                      "right" if cell.endswith(":") else "left")
    j = i + 2
    rows = []
    while j < len(lines) and TABLE_ROW_RE.match(lines[j]):
        rows.append(_split_row(lines[j]))
        j += 1
    return {"type": "table", "headers": headers, "aligns": aligns, "rows": rows}, j


def parse_list(lines: list[str], i: int) -> tuple[dict, int]:
    """Nested list by indentation. Returns a node with items[{text, checked, children}]."""
    root = {"type": "list", "ordered": bool(re.match(r"\d", LI_RE.match(lines[i]).group(2))), "items": []}
    stack: list[tuple[int, dict]] = [(-1, root)]
    last_item = None
    while i < len(lines):
        ln = lines[i]
        m = LI_RE.match(ln)
        if m:
            indent = len(m.group(1).replace("\t", "    "))
            text = m.group(3)
            checked = None
            t = re.match(r"^\[( |x|X)\]\s+(.*)$", text)
            if t:
                checked, text = t.group(1).lower() == "x", t.group(2)
            while len(stack) > 1 and indent <= stack[-1][0]:
                stack.pop()
            parent = stack[-1][1]
            if parent is not root and "children" not in parent:
                parent["children"] = {"type": "list", "ordered": bool(re.match(r"\d", m.group(2))), "items": []}
            container = root if parent is root else parent["children"]
            item = {"text": text, "checked": checked}
            container["items"].append(item)
            stack.append((indent, item))
            last_item = item
            i += 1
        elif ln.strip() and re.match(r"^\s{2,}\S", ln) and last_item is not None and not TABLE_ROW_RE.match(ln):
            last_item["text"] += " " + ln.strip()  # continuation line
            i += 1
        else:
            break
    return root, i


def _paragraphs(body: list[str]) -> list[str]:
    paras, cur = [], []
    for ln in body:
        if ln.strip():
            cur.append(ln.strip())
        elif cur:
            paras.append(" ".join(cur)); cur = []
    if cur:
        paras.append(" ".join(cur))
    return paras


def parse_quote(lines: list[str], i: int, callout: bool) -> tuple[dict, int]:
    kind = "NOTE"
    if callout:
        kind = CALLOUT_RE.match(lines[i]).group(1).upper()
        i += 1
    body = []
    while i < len(lines):
        m = BQ_RE.match(lines[i])
        if not m:
            break
        body.append(m.group(1))
        i += 1
    node = {"type": "callout" if callout else "blockquote", "paragraphs": _paragraphs(body)}
    if callout:
        node["kind"] = kind
    return node, i


def parse_code(lines: list[str], i: int) -> tuple[dict, int]:
    m = FENCE_RE.match(lines[i])
    fence, lang = m.group(1), m.group(2)
    body, i = [], i + 1
    while i < len(lines):
        if lines[i].startswith(fence[0] * len(fence)) and not lines[i].strip().strip(fence[0]):
            i += 1
            break
        body.append(lines[i])
        i += 1
    return {"type": "code", "language": re.sub(r"[^a-zA-Z0-9_+-]", "", lang), "body": "\n".join(body)}, i


def _is_block_start(ln: str, nxt: str | None) -> bool:
    return bool(HEADING_RE.match(ln) or FENCE_RE.match(ln) or HR_RE.match(ln) or BQ_RE.match(ln)
                or LI_RE.match(ln) or (TABLE_ROW_RE.match(ln) and nxt and TABLE_DELIM_RE.match(nxt)))


def parse_markdown(text: str) -> dict[str, Any]:
    fm_title = ""
    if text.startswith("---\n") or text.startswith("---\r\n"):
        end = re.search(r"^---\s*$", text[4:], re.M)
        if end:
            fm = text[4:4 + end.start()]
            t = re.search(r"^title:\s*[\"']?(.+?)[\"']?\s*$", fm, re.M)
            fm_title = t.group(1) if t else ""
            text = text[4 + end.end():].lstrip("\n")
    lines = text.splitlines()
    blocks: list[dict] = []
    seen: dict[str, int] = {}
    title, headings, sections = "", 0, 0
    skipping_toc = False
    i = 0
    while i < len(lines):
        ln = lines[i]
        if not ln.strip():
            i += 1
            continue
        h = HEADING_RE.match(ln)
        if h:
            level, txt = len(h.group(1)), h.group(2).strip()
            skipping_toc = txt.lower().strip(": ") in TOC_TITLES
            i += 1
            if skipping_toc:
                continue
            slug = slugify(txt)
            seen[slug] = seen.get(slug, 0) + 1
            anchor = slug if seen[slug] == 1 else f"{slug}-{seen[slug]}"
            headings += 1
            if level == 1 and not title:
                title = txt
            if level >= 2:
                sections += 1
            blocks.append({"type": "heading", "level": level, "text": txt, "anchor": anchor})
            continue
        if skipping_toc:  # drop the body of the contents section
            if LI_RE.match(ln):
                _, i = parse_list(lines, i)
            else:
                i += 1
            continue
        if HR_RE.match(ln):
            blocks.append({"type": "hr"}); i += 1; continue
        if FENCE_RE.match(ln):
            node, i = parse_code(lines, i); blocks.append(node); continue
        if CALLOUT_RE.match(ln):
            node, i = parse_quote(lines, i, True); blocks.append(node); continue
        if BQ_RE.match(ln):
            node, i = parse_quote(lines, i, False); blocks.append(node); continue
        if TABLE_ROW_RE.match(ln) and i + 1 < len(lines) and TABLE_DELIM_RE.match(lines[i + 1]):
            node, i = parse_table(lines, i); blocks.append(node); continue
        if LI_RE.match(ln):
            node, i = parse_list(lines, i); blocks.append(node); continue
        body = []
        while i < len(lines) and lines[i].strip() and not _is_block_start(lines[i], lines[i + 1] if i + 1 < len(lines) else None):
            body.append(lines[i].strip()); i += 1
        if not body:  # safety: never loop forever
            body.append(lines[i].strip()); i += 1
        blocks.append({"type": "paragraph", "text": " ".join(body)})
    return {"meta": {"title": title or fm_title, "line_count": len(text.splitlines()),
                     "heading_count": headings, "section_count": sections}, "blocks": blocks}


SAMPLE_MARKDOWN = """# Sample Specification

## Table of Contents

- Goals
- Architecture

## Goals

We will integrate **payments** with the existing checkout flow, see [the docs](https://example.com/docs).

| Phase | Timeline | Owner |
|-------|:--------:|------:|
| Design | Week 1 | Team A |
| Build | Week 2-3 | Team B |

- [x] Draft the spec
- [ ] Review it
  - nested item

## Architecture

```python
def handle(event):
    return event["id"]
```

> [!NOTE]
> Handlers must be idempotent.

> [!WARNING]
> Edge cases exist for digital goods.

## Risks

1. Delivery delays
2. Refund cascading
"""


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--input", help="markdown file, or - for stdin")
    ap.add_argument("--output", help="write JSON here (default stdout)")
    ap.add_argument("--sample", action="store_true")
    a = ap.parse_args(argv)
    if a.sample:
        text = SAMPLE_MARKDOWN
    elif a.input == "-":
        text = sys.stdin.read()
    elif a.input:
        p = Path(a.input)
        if not p.exists():
            print(f"error: input not found: {p}", file=sys.stderr); return 2
        text = p.read_text(encoding="utf-8")
    else:
        ap.print_help(); return 0
    result = parse_markdown(text)
    payload = json.dumps(result, indent=2, ensure_ascii=False)
    if a.output:
        Path(a.output).write_text(payload, encoding="utf-8")
        print(f"wrote {a.output}: {result['meta']['heading_count']} headings, {len(result['blocks'])} blocks")
    else:
        print(payload)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
