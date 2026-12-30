#!/usr/bin/env python3
"""Convert a Markdown deck into a single-file HTML presentation (fixed 1920x1080 stage).

Slide boundaries: lines of '---' (hr) or top-level '# ' headings (h1); 'auto' picks hr when there
are at least 2 separators, else h1 when there are at least 2 H1s. A single-slide result is refused
(that is a poster, not a deck). Directives are HTML comments inside a slide:
  <!-- layout: cover|content|divider|data|quote|two-col|closing -->   (first slide defaults to cover)
  <!-- dark -->                       dark theme for this slide
  <!-- notes: presenter notes -->     (multi-line allowed; shown in presenter mode, key P)
  <!-- col -->                        column break for two-col
  data layout: first line '# 42%' is the big number, next paragraph the label.
  quote layout: a '> quote' line plus an optional '-- Attribution' line.
Exit codes: 0 ok, 1 input missing, 2 invalid input (no boundaries, one slide, strict notes), 3 write error.
"""
from __future__ import annotations

import argparse
import html
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "..", "assets", "deck-template.html")
NOTES_RE = re.compile(r"<!--\s*(?:notes|speaker-notes|presenter)\s*:\s*(.*?)\s*-->", re.I | re.S)
LAYOUT_RE = re.compile(r"<!--\s*layout\s*:\s*([\w-]+)\s*-->", re.I)
DARK_RE = re.compile(r"<!--\s*dark\s*-->", re.I)
COL_RE = re.compile(r"<!--\s*col\s*-->", re.I)


def inline(t: str) -> str:
    t = html.escape(t, quote=False)
    t = re.sub(r"!\[([^\]]*)\]\(([^)\s]+)\)", r'<img alt="\1" src="\2">', t)
    t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2">\1</a>', t)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*([^*]+)\*\*", r'<span class="hl">\1</span>', t)
    return re.sub(r"(?<![*\w])\*([^*]+)\*(?!\w)", r"<em>\1</em>", t)


def blocks(md: str) -> str:
    """Small Markdown subset: H2/H3, paragraphs, lists, code fences, tables, images."""
    out, lines, i = [], md.strip("\n").splitlines(), 0
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("```"):
            i += 1
            code = []
            while i < len(lines) and not lines[i].startswith("```"):
                code.append(lines[i]); i += 1
            out.append("<pre><code>" + html.escape("\n".join(code)) + "</code></pre>")
        elif re.match(r"#{2,3} ", ln):
            n = 2 if ln.startswith("## ") else 3
            out.append(f"<h{n}>{inline(ln[n + 1:].strip())}</h{n}>")
        elif re.match(r"\s*([-*]|\d+\.) ", ln):
            tag = "ol" if re.match(r"\s*\d+\.", ln) else "ul"
            items = []
            while i < len(lines) and re.match(r"\s*([-*]|\d+\.) ", lines[i]):
                items.append("<li>" + inline(re.sub(r"^\s*([-*]|\d+\.) ", "", lines[i])) + "</li>"); i += 1
            i -= 1
            out.append(f"<{tag}>" + "".join(items) + f"</{tag}>")
        elif "|" in ln and i + 1 < len(lines) and re.match(r"\s*\|?[\s:-]+\|[\s:|-]*$", lines[i + 1]):
            rows = [ln]; i += 2
            while i < len(lines) and "|" in lines[i]:
                rows.append(lines[i]); i += 1
            i -= 1
            cells = lambda r: [c.strip() for c in r.strip().strip("|").split("|")]
            head = "".join(f"<th>{inline(c)}</th>" for c in cells(rows[0]))
            body = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in cells(r)) + "</tr>" for r in rows[1:])
            out.append(f"<table><tr>{head}</tr>{body}</table>")
        elif ln.strip():
            para = [ln]
            while i + 1 < len(lines) and lines[i + 1].strip() and not re.match(r"(#|```|\s*([-*]|\d+\.) )", lines[i + 1]):
                i += 1; para.append(lines[i])
            out.append("<p>" + inline(" ".join(para)) + "</p>")
        i += 1
    return "\n".join(out)


def split_slides(text: str, boundary: str) -> tuple[list[str], str]:
    lines = text.splitlines()
    hr = sum(1 for l in lines if re.match(r"^---\s*$", l))
    h1 = sum(1 for l in lines if re.match(r"^# \S", l))
    if boundary == "auto":
        boundary = "hr" if hr >= 2 else "h1" if h1 >= 2 else ""
    if not boundary:
        return [], ""
    groups, cur = [], []
    for l in lines:
        if boundary == "hr" and re.match(r"^---\s*$", l):
            groups.append(cur); cur = []
        elif boundary == "h1" and re.match(r"^# \S", l) and any(x.strip() for x in cur):
            groups.append(cur); cur = [l]
        else:
            cur.append(l)
    groups.append(cur)
    return ["\n".join(g).strip() for g in groups if "\n".join(g).strip()], boundary


def render_slide(idx: int, total: int, raw: str, deck: str, meta: str) -> tuple[str, bool]:
    notes = "\n\n".join(m.strip() for m in NOTES_RE.findall(raw))
    raw = NOTES_RE.sub("", raw)
    m = LAYOUT_RE.search(raw)
    layout = (m.group(1).lower() if m else ("cover" if idx == 0 else "content"))
    dark = bool(DARK_RE.search(raw)) or layout in ("divider", "closing")
    raw = LAYOUT_RE.sub("", DARK_RE.sub("", raw)).strip()
    lines = raw.splitlines()
    title, sub = "", ""
    if lines and re.match(r"#{1,2} ", lines[0]):
        title = re.sub(r"^#{1,2} ", "", lines.pop(0)).strip()
    body_md = "\n".join(lines).strip()
    kicker = ""
    km = re.match(r"^\s*>\s*kicker:\s*(.+)$", body_md.splitlines()[0]) if body_md else None
    if km:
        kicker = km.group(1).strip(); body_md = "\n".join(body_md.splitlines()[1:]).strip()
    h = inline(title)
    out = [f'<section class="slide {layout}{" dark" if dark else ""}" data-screen-label="{idx + 1:02d} {html.escape(title[:40])}">']
    out.append(f'<div class="masthead"><span>{html.escape(deck)}</span><span>{html.escape(meta)}</span></div>')
    if kicker:
        out.append(f'<div class="kicker">{inline(kicker)}</div>')
    if layout == "data":
        label = re.sub(r"\s+", " ", body_md.split("\n\n")[0]) if body_md else ""
        out.append(f'<div class="big">{h}</div><div class="label">{inline(label)}</div>')
    elif layout == "quote":
        q = re.search(r"^>\s*(.+)$", body_md, re.M)
        a = re.search(r"^--\s*(.+)$", body_md, re.M)
        out.append(f'<blockquote>{inline(q.group(1) if q else title)}'
                   + (f'<cite>{inline(a.group(1))}</cite>' if a else "") + "</blockquote>")
    elif layout == "two-col":
        cols = COL_RE.split(body_md)
        out.append(f"<h2>{h}</h2>" if h else "")
        out.append('<div class="cols">' + "".join(f"<div>{blocks(c)}</div>" for c in cols) + "</div>")
    else:
        tag = "h1" if layout == "cover" else "h2"
        out.append(f"<{tag}>{h}</{tag}>" if h else "")
        if body_md:
            first, _, rest = body_md.partition("\n\n")
            if layout in ("cover", "divider", "closing") and not re.match(r"\s*([-*]|\d+\.|#|```|\|)", first):
                out.append(f'<p class="sub">{inline(re.sub(chr(10), " ", first))}</p>')
                body_md = rest
            out.append(blocks(body_md))
    out.append(f'<div class="footer"><span>{html.escape(deck)}</span><span></span></div>')
    if notes:
        out.append(f'<aside class="notes">{html.escape(notes)}</aside>')
    out.append("</section>")
    return "\n".join(x for x in out if x), bool(notes)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("input", help="Markdown deck")
    ap.add_argument("-o", "--output", help="Output .html (default: input name with .html)")
    ap.add_argument("--title", help="Deck title (default: first slide title)")
    ap.add_argument("--meta", default="", help="Right-hand masthead text (event, date, author)")
    ap.add_argument("--boundary", choices=["auto", "hr", "h1"], default="auto")
    ap.add_argument("--accent", help="Accent color override, e.g. #0057b8")
    ap.add_argument("--single", action="store_true", help="Allow a one-slide result (style preview files)")
    ap.add_argument("--strict-notes", action="store_true", help="Exit 2 when fewer than half the slides have notes")
    args = ap.parse_args()
    if not os.path.isfile(args.input):
        print(f"Error: file not found: {args.input}", file=sys.stderr)
        return 1
    with open(args.input, encoding="utf-8") as fh:
        text = fh.read()
    raws, used = split_slides(text, args.boundary)
    if not raws and args.single and text.strip():
        raws, used = [text.strip()], "single"
    if not raws:
        print("Error: no slide boundaries found (need '---' lines or several '# ' headings)", file=sys.stderr)
        return 2
    if len(raws) < 2 and not args.single:
        print("Error: only one slide; that is a poster, not a deck", file=sys.stderr)
        return 2
    first = re.match(r"#{1,2} (.+)", raws[0].strip())
    deck = args.title or (first.group(1).strip() if first else os.path.splitext(os.path.basename(args.input))[0])
    rendered, with_notes = [], 0
    for i, raw in enumerate(raws):
        if len(raw.splitlines()) > 40:
            print(f"warning: slide {i + 1} has {len(raw.splitlines())} source lines; consider splitting", file=sys.stderr)
        s, has = render_slide(i, len(raws), raw, deck, args.meta)
        rendered.append(s); with_notes += has
    coverage = with_notes / len(raws)
    if coverage < 0.5:
        msg = f"only {with_notes}/{len(raws)} slides have notes"
        if args.strict_notes:
            print(f"Error: {msg}", file=sys.stderr)
            return 2
        print(f"warning: {msg}", file=sys.stderr)
    with open(TEMPLATE, encoding="utf-8") as fh:
        page = fh.read()
    page = page.replace("{{TITLE}}", html.escape(deck)).replace("<!-- SLIDES -->", "\n\n".join(rendered))
    if args.accent:
        if not re.match(r"^#[0-9a-fA-F]{3,8}$", args.accent):
            print("Error: --accent must be a hex color", file=sys.stderr)
            return 2
        page = page.replace("--accent: #c04a1a;", f"--accent: {args.accent};", 1)
    out = args.output or os.path.splitext(args.input)[0] + ".html"
    try:
        with open(out, "w", encoding="utf-8") as fh:
            fh.write(page)
    except OSError as exc:
        print(f"Error: cannot write {out}: {exc}", file=sys.stderr)
        return 3
    print(f'{{"output": "{out}", "slides": {len(raws)}, "boundary": "{used}", "slides_with_notes": {with_notes}}}')
    return 0


if __name__ == "__main__":
    sys.exit(main())
