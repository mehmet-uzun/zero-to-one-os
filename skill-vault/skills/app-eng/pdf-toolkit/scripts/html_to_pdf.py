#!/usr/bin/env python3
"""Render HTML or Markdown to PDF with a local headless Chromium-family browser, offline by default.

Remote images, CSS url(...), srcset and SVG href references are replaced by a visible
placeholder unless --allow-network is given. --strict fails (exit 3) on any missing, remote or
out-of-tree asset instead of warning. stdout prints only the output path.
Markdown uses the 'markdown' package when installed, else a small built-in converter
(headings, paragraphs, lists, code fences, tables, emphasis, links, images).
Browser lookup: $PDF_BROWSER, then common Chrome/Chromium/Edge/Brave paths and PATH names.
"""
from __future__ import annotations

import argparse
import html
import os
import re
import shutil
import subprocess
import sys
import tempfile

import _common

BROWSER_CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
    "google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome", "msedge",
]
PRINT_CSS = """
@page { size: %(size)s; margin: %(margin)s; }
body { font-family: Helvetica, "Liberation Sans", Arial, sans-serif; font-size: 11pt; line-height: 1.45; }
img, svg { max-width: 100%%; height: auto; }
pre, table, figure, img { break-inside: avoid; }
h1, h2, h3 { break-after: avoid; }
pre { background: #f4f4f4; padding: 8pt; white-space: pre-wrap; font-size: 9.5pt; }
table { border-collapse: collapse; } td, th { border: 1px solid #999; padding: 3pt 6pt; }
.blocked { border: 1px dashed #c00; color: #c00; padding: 4pt; font-size: 9pt; }
"""


def find_browser() -> str | None:
    env = os.environ.get("PDF_BROWSER")
    if env and (os.path.isfile(env) or shutil.which(env)):
        return env
    for cand in BROWSER_CANDIDATES:
        if os.path.isfile(cand) or shutil.which(cand):
            return cand
    return None


def md_inline(t: str) -> str:
    t = html.escape(t, quote=False)
    t = re.sub(r"!\[([^\]]*)\]\(([^)\s]+)\)", r'<img alt="\1" src="\2">', t)
    t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2">\1</a>', t)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
    return re.sub(r"(?<![*\w])\*([^*]+)\*(?!\w)", r"<em>\1</em>", t)


def md_to_html(text: str) -> str:
    try:
        import markdown  # type: ignore
        return markdown.markdown(text, extensions=["tables", "fenced_code"])
    except ImportError:
        pass
    out, lines, i = [], text.splitlines(), 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("```"):
            i += 1
            code = []
            while i < len(lines) and not lines[i].startswith("```"):
                code.append(lines[i]); i += 1
            out.append("<pre><code>" + html.escape("\n".join(code)) + "</code></pre>")
        elif re.match(r"#{1,6} ", line):
            n = len(line) - len(line.lstrip("#"))
            out.append(f"<h{n}>{md_inline(line[n:].strip())}</h{n}>")
        elif re.match(r"\s*([-*]|\d+\.) ", line):
            tag = "ol" if re.match(r"\s*\d+\.", line) else "ul"
            items = []
            while i < len(lines) and re.match(r"\s*([-*]|\d+\.) ", lines[i]):
                items.append("<li>" + md_inline(re.sub(r"^\s*([-*]|\d+\.) ", "", lines[i])) + "</li>"); i += 1
            i -= 1
            out.append(f"<{tag}>" + "".join(items) + f"</{tag}>")
        elif "|" in line and i + 1 < len(lines) and re.match(r"\s*\|?[\s:-]+\|[\s:|-]*$", lines[i + 1]):
            rows = [line]; i += 2
            while i < len(lines) and "|" in lines[i]:
                rows.append(lines[i]); i += 1
            i -= 1
            cells = lambda r: [c.strip() for c in r.strip().strip("|").split("|")]
            head = "".join(f"<th>{md_inline(c)}</th>" for c in cells(rows[0]))
            body = "".join("<tr>" + "".join(f"<td>{md_inline(c)}</td>" for c in cells(r)) + "</tr>" for r in rows[1:])
            out.append(f"<table><tr>{head}</tr>{body}</table>")
        elif line.strip():
            para = [line]
            while i + 1 < len(lines) and lines[i + 1].strip() and not re.match(r"(#|```|\s*([-*]|\d+\.) )", lines[i + 1]):
                i += 1; para.append(lines[i])
            out.append("<p>" + md_inline(" ".join(para)) + "</p>")
        i += 1
    return "\n".join(out)


REMOTE = re.compile(r"^(https?:)?//", re.I)


def sanitize(doc: str, base_dir: str, allow_network: bool, strict: bool, warn) -> tuple[str, int]:
    """Replace remote or unreadable assets with a placeholder. Returns (html, problem_count)."""
    problems = 0

    def check(url: str) -> bool:
        nonlocal problems
        url = url.strip()
        if url.startswith(("data:", "#")):
            return True
        if REMOTE.match(url):
            if allow_network:
                return True
            warn(f"remote asset blocked: {url}")
            problems += 1
            return False
        path = os.path.normpath(os.path.join(base_dir, url.split("?")[0].split("#")[0]))
        if not os.path.isfile(path):
            warn(f"missing asset: {url}")
            problems += 1
            return False
        if not os.path.realpath(path).startswith(os.path.realpath(base_dir) + os.sep):
            warn(f"asset outside document directory: {url}")
            problems += 1
            if strict:
                return False
        return True

    def img_sub(m):
        src = re.search(r'src\s*=\s*["\']([^"\']+)["\']', m.group(0))
        if src and not check(src.group(1)):
            return f'<span class="blocked">[image blocked: {html.escape(src.group(1))}]</span>'
        return re.sub(r'\ssrcset\s*=\s*["\'][^"\']*["\']', "", m.group(0)) if not allow_network else m.group(0)

    doc = re.sub(r"<img\b[^>]*>", img_sub, doc, flags=re.I)

    def css_sub(m):
        return m.group(0) if check(m.group(2)) else "none"
    doc = re.sub(r"url\(\s*(['\"]?)([^)'\"]+)\1\s*\)", css_sub, doc, flags=re.I)

    def svg_sub(m):
        return m.group(0) if check(m.group(3)) else ""
    doc = re.sub(r'(<(?:use|image)\b[^>]*?\s)((?:xlink:)?href)\s*=\s*["\']([^"\']+)["\'][^>]*>', svg_sub, doc, flags=re.I)
    return doc, problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("input", help="Input .html, .htm, .md or .markdown file")
    parser.add_argument("output", nargs="?", help="Output PDF (default: input name with .pdf)")
    parser.add_argument("--page-size", default="A4", help="CSS page size, e.g. A4, letter, 'A4 landscape'")
    parser.add_argument("--margin", default="20mm", help="CSS page margin")
    parser.add_argument("--allow-network", action="store_true", help="Allow remote images and stylesheets")
    parser.add_argument("--strict", action="store_true", help="Exit 3 on any blocked, missing or out-of-tree asset")
    parser.add_argument("--no-print-css", action="store_true", help="Do not inject the default print stylesheet")
    parser.add_argument("--timeout", type=int, default=30, help="Browser timeout in seconds")
    args = parser.parse_args()
    _common.require_files(args.input)

    def warn(msg: str) -> None:
        print(f"warning: {msg}", file=sys.stderr)

    out_path = args.output or os.path.splitext(args.input)[0] + ".pdf"
    browser = find_browser()
    if not browser:
        print("Error: no Chromium-family browser found (set PDF_BROWSER).", file=sys.stderr)
        return _common.EXIT_INVALID
    with open(args.input, encoding="utf-8") as fh:
        src = fh.read()
    if args.input.lower().endswith((".md", ".markdown")):
        src = f"<!doctype html><meta charset='utf-8'><body>{md_to_html(src)}</body>"
    base_dir = os.path.dirname(os.path.abspath(args.input))
    doc, problems = sanitize(src, base_dir, args.allow_network, args.strict, warn)
    if args.strict and problems:
        print(f"Error: {problems} asset problem(s) in strict mode", file=sys.stderr)
        return _common.EXIT_PROCESSING
    if not args.no_print_css:
        css = f"<style>{PRINT_CSS % {'size': args.page_size, 'margin': args.margin}}</style>"
        doc = doc.replace("</head>", css + "</head>", 1) if "</head>" in doc else css + doc

    with tempfile.TemporaryDirectory() as tmp:
        # place next to the source so relative assets still resolve
        tmp_html = os.path.join(base_dir, f".render-{os.getpid()}.html")
        try:
            with open(tmp_html, "w", encoding="utf-8") as fh:
                fh.write(doc)
            cmd = [browser, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                   f"--user-data-dir={os.path.join(tmp, 'profile')}",
                   f"--print-to-pdf={os.path.abspath(out_path)}"]
            # The browser sandbox stays on. Containers that run as root cannot start it;
            # opt out explicitly with PDF_NO_SANDBOX=1 and only for HTML you trust.
            if os.environ.get("PDF_NO_SANDBOX") == "1":
                cmd.append("--no-sandbox")
            if not args.allow_network:
                cmd.append("--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE localhost")
            cmd.append("file://" + tmp_html)
            try:
                proc = subprocess.run(cmd, capture_output=True, text=True, timeout=args.timeout)
            except subprocess.TimeoutExpired:
                # some browser builds keep running after printing; accept a finished output file
                proc = subprocess.CompletedProcess(cmd, 0, "", "timed out")
                if not (os.path.isfile(out_path) and os.path.getsize(out_path) > 200):
                    print("Error: browser timed out", file=sys.stderr)
                    return _common.EXIT_PROCESSING
        finally:
            if os.path.exists(tmp_html):
                os.remove(tmp_html)
    if not os.path.isfile(out_path) or os.path.getsize(out_path) < 200:
        print(f"Error: browser produced no PDF: {proc.stderr.strip()[:300]}", file=sys.stderr)
        return _common.EXIT_PROCESSING
    print(os.path.abspath(out_path))
    return _common.EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
