#!/usr/bin/env python3
"""brand_dna_extract.py: pull brand DNA candidates from locally saved HTML and CSS files.

It never goes to the network. Save the pages first with whatever fetch tool is
available (for example `curl -sL https://acme.example/ -o page.html` and the
linked stylesheets), then run:

  python3 brand_dna_extract.py page.html styles.css [--top 12]
  python3 brand_dna_extract.py --demo

Output (JSON on stdout): ranked color candidates (hex, count, CSS variable
names), font family candidates, meta tags (title, description, og:*,
theme-color) and the first headings. The model turns these candidates into
.agents/brand-dna.json; the counts are evidence, not the final decision.
Standard library only.
"""
import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from html.parser import HTMLParser
from pathlib import Path

HEX_RE = re.compile(r"#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})\b")
RGB_RE = re.compile(r"rgba?\(\s*(\d{1,3})[\s,]+(\d{1,3})[\s,]+(\d{1,3})(?:[\s,/]+[\d.%]+)?\s*\)")
VAR_RE = re.compile(r"(--[A-Za-z0-9_-]+)\s*:\s*([^;}{]+)")
FONT_FAMILY_RE = re.compile(r"font-family\s*:\s*([^;}{]+)", re.IGNORECASE)
GOOGLE_FONT_RE = re.compile(r"fonts\.googleapis\.com/css2?\?([^\"'\s>]+)")
GENERIC_FONTS = {
    "serif", "sans-serif", "monospace", "cursive", "fantasy", "system-ui", "ui-sans-serif",
    "ui-serif", "ui-monospace", "inherit", "initial", "unset", "-apple-system",
    "blinkmacsystemfont", "emoji", "math",
}

DEMO_HTML = """<!doctype html><html><head><title>Acme | Calm scheduling for small teams</title>
<meta name="description" content="Acme books meetings without the back-and-forth.">
<meta property="og:image" content="https://acme.example/og.png">
<meta name="theme-color" content="#1F4E79">
<style>:root{--color-primary:#1f4e79;--color-accent:#f2a541;--bg:#fafaf7}
body{font-family:"Source Serif 4",Georgia,serif;color:#222;background:var(--bg)}
h1,h2{font-family:Inter,Arial,sans-serif;color:#1f4e79}.cta{background:#F2A541;color:rgb(34,34,34)}</style>
</head><body><h1>Scheduling that feels considerate</h1><h2>No more back-and-forth</h2></body></html>"""


def to_hex(value):
    value = value.lower()
    if value.startswith("#"):
        digits = value[1:]
        if len(digits) in (3, 4):
            digits = "".join(ch * 2 for ch in digits[:3])
        return "#" + digits[:6]
    match = RGB_RE.fullmatch(value.strip())
    if match:
        r, g, b = (min(255, int(x)) for x in match.groups())
        return f"#{r:02x}{g:02x}{b:02x}"
    return None


def luminance_note(hex_value):
    r, g, b = (int(hex_value[i:i + 2], 16) for i in (1, 3, 5))
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    if lum > 240:
        return "near-white"
    if lum < 25:
        return "near-black"
    if max(r, g, b) - min(r, g, b) < 12:
        return "gray"
    return "chromatic"


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.meta = {}
        self.headings = []
        self.styles = []
        self.links = []
        self._capture = None
        self._buffer = []

    def handle_starttag(self, tag, attrs):
        attr = {k.lower(): (v or "") for k, v in attrs}
        if tag == "meta":
            key = attr.get("property") or attr.get("name")
            if key and key.lower() in {"description", "og:title", "og:description", "og:image",
                                        "theme-color", "twitter:image"}:
                self.meta[key.lower()] = attr.get("content", "")
        elif tag == "link" and attr.get("href"):
            self.links.append(attr["href"])
        if "style" in attr and attr["style"]:
            self.styles.append(attr["style"])
        if tag in {"title", "h1", "h2", "style"}:
            self._capture = tag
            self._buffer = []

    def handle_endtag(self, tag):
        if self._capture == tag:
            text = " ".join("".join(self._buffer).split())
            if tag == "title":
                self.meta["title"] = text
            elif tag == "style":
                self.styles.append("".join(self._buffer))
            elif text:
                self.headings.append({"level": tag, "text": text[:160]})
            self._capture = None

    def handle_data(self, data):
        if self._capture:
            self._buffer.append(data)


def analyze(sources, top):
    css_chunks, meta, headings, links = [], {}, [], []
    for name, text in sources:
        if name.lower().endswith((".css", ".scss")):
            css_chunks.append(text)
            continue
        parser = PageParser()
        parser.feed(text)
        css_chunks.extend(parser.styles)
        for key, value in parser.meta.items():
            meta.setdefault(key, value)
        headings.extend(parser.headings)
        links.extend(parser.links)
    css = "\n".join(css_chunks)

    color_counts = Counter()
    color_vars = defaultdict(set)
    for match in HEX_RE.finditer(css):
        hex_value = to_hex(match.group(0))
        if hex_value:
            color_counts[hex_value] += 1
    for match in RGB_RE.finditer(css):
        hex_value = to_hex(match.group(0))
        if hex_value:
            color_counts[hex_value] += 1
    for name, value in VAR_RE.findall(css):
        value = value.strip()
        hex_value = to_hex(value) if (value.startswith("#") or value.lower().startswith("rgb")) else None
        if hex_value:
            color_vars[hex_value].add(name)
    theme = meta.get("theme-color")
    if theme and to_hex(theme):
        color_counts[to_hex(theme)] += 1

    font_counts = Counter()
    for declaration in FONT_FAMILY_RE.findall(css):
        for family in declaration.split(","):
            family = family.strip().strip("'\"").strip()
            if family and not family.lower().startswith("var(") and family.lower() not in GENERIC_FONTS:
                font_counts[family] += 1
                break
    hosted_fonts = set()
    for href in links + [css]:
        for query in GOOGLE_FONT_RE.findall(href):
            for part in query.split("&"):
                if part.startswith("family="):
                    hosted_fonts.add(part[7:].split(":")[0].replace("+", " "))

    colors = [
        {"hex": hex_value, "count": count, "tone": luminance_note(hex_value),
         "css_vars": sorted(color_vars.get(hex_value, []))}
        for hex_value, count in color_counts.most_common(top)
    ]
    fonts = [{"family": family, "count": count} for family, count in font_counts.most_common(top)]
    return {
        "colors": colors,
        "fonts": fonts,
        "hosted_font_families": sorted(hosted_fonts),
        "meta": meta,
        "headings": headings[:10],
        "note": "Candidates only. Decide roles (primary, accent, background, text) with evidence before writing brand-dna.json.",
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Extract brand DNA candidates from saved HTML/CSS files.")
    parser.add_argument("files", nargs="*", help="saved .html and .css files")
    parser.add_argument("--top", type=int, default=12, help="how many colors and fonts to list")
    parser.add_argument("--demo", action="store_true", help="run on a built-in sample page")
    args = parser.parse_args(argv)

    if args.demo:
        sources = [("demo.html", DEMO_HTML)]
    elif args.files:
        sources = []
        for file_name in args.files:
            path = Path(file_name)
            if not path.is_file():
                print(f"error: not a file: {path}", file=sys.stderr)
                sys.exit(1)
            sources.append((path.name, path.read_text(encoding="utf-8", errors="replace")))
    else:
        parser.print_help()
        sys.exit(2)
    print(json.dumps(analyze(sources, args.top), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
