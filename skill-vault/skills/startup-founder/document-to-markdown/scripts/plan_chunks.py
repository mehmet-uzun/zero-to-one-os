#!/usr/bin/env python3
"""Plan how to read a large Markdown file without flooding context, and print single chunks.

Plan priority: top-level headings (sections, merged up to --max-chars) > 50-page blocks (needs
'<!-- sayfa: N -->' markers) > 30000-character blocks. Writes chunks.json (offsets into the file).
Usage:
  python3 plan_chunks.py doc.md                  # writes doc.md.chunks.json, prints a table
  python3 plan_chunks.py doc.md --print 3        # print chunk 3 only
Requirements: Python 3.10+ (stdlib only).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

PAGE = re.compile(r"<!-- sayfa: (\d+) -->")
HEAD = re.compile(r"(?m)^#{1,2} +(.+)$")


def pages_in(text: str) -> tuple[str, str] | None:
    nums = [int(n) for n in PAGE.findall(text)]
    return (str(min(nums)), str(max(nums))) if nums else None


def plan(text: str, max_chars: int, page_block: int) -> tuple[str, list[dict]]:  # noqa: C901
    heads = [(m.start(), m.group(1).strip()) for m in HEAD.finditer(text)]
    cuts: list[tuple[int, str]]
    strategy = "by-char"
    if len(heads) >= 3:
        strategy = "by-heading"
        cuts = [(0, "front matter")] if heads[0][0] > 0 else []
        cuts += heads
        merged: list[tuple[int, str]] = []
        for pos, label in cuts:
            if merged and pos - merged[-1][0] < max_chars // 3:
                continue  # fold tiny sections into the previous chunk
            merged.append((pos, label))
        cuts = merged
    elif PAGE.search(text):
        strategy = "by-page"
        marks = [(m.start(), int(m.group(1))) for m in PAGE.finditer(text)]
        cuts = [(pos, f"pages {n}-{n + page_block - 1}") for pos, n in marks if (n - 1) % page_block == 0]
        if not cuts or cuts[0][0] > 0:
            cuts.insert(0, (0, "start"))
    else:
        cuts = [(i, f"chars {i}-{min(i + max_chars, len(text))}") for i in range(0, max(len(text), 1), max_chars)]
    chunks = []
    bounds = [c[0] for c in cuts] + [len(text)]
    for i, (pos, label) in enumerate(cuts):
        end = bounds[i + 1]
        # split an over-long section on paragraph boundaries
        while end - pos > max_chars * 1.5:
            cut = text.rfind("\n\n", pos + max_chars // 2, pos + max_chars)
            cut = cut if cut != -1 else pos + max_chars
            chunks.append((pos, cut, label + " (part)"))
            pos = cut
        chunks.append((pos, end, label))
    out = []
    for i, (s, e, label) in enumerate(chunks):
        seg = text[s:e]
        if not seg.strip():
            continue  # empty chunk: skip, keep going
        pg = pages_in(seg)
        if strategy == "by-page":
            label = ("pages " + (f"{pg[0]}-{pg[1]}" if pg else "continued")) + (" (part)" if label.endswith("(part)") else "")
        out.append({"i": len(out), "label": label[:80], "start": s, "end": e, "chars": e - s,
                    "pages": f"{pg[0]}-{pg[1]}" if pg else None})
    return strategy, out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("markdown", type=Path)
    ap.add_argument("--max-chars", type=int, default=30000)
    ap.add_argument("--page-block", type=int, default=50)
    ap.add_argument("--print", dest="show", type=int, metavar="N", help="print chunk N from an existing plan")
    ap.add_argument("-o", "--output", type=Path)
    args = ap.parse_args()
    text = args.markdown.read_text(encoding="utf-8")
    plan_path = args.output or args.markdown.with_name(args.markdown.name + ".chunks.json")
    if args.show is not None:
        data = json.loads(plan_path.read_text(encoding="utf-8"))
        ch = next((c for c in data["chunks"] if c["i"] == args.show), None)
        if ch is None:
            print(f"no chunk {args.show}", file=sys.stderr)
            return 1
        print(text[ch["start"]:ch["end"]])
        return 0
    strategy, chunks = plan(text, args.max_chars, args.page_block)
    plan_path.write_text(json.dumps({"source": args.markdown.name, "chunking": strategy, "total_chars": len(text),
                                     "chunks": chunks}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{strategy}: {len(chunks)} chunks -> {plan_path}")
    for c in chunks:
        print(f"  {c['i']:3} {c['chars']:7} chars  pages={c['pages'] or '-':9} {c['label']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
