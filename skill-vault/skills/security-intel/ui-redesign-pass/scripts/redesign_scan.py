#!/usr/bin/env python3
"""Static scan of an existing site or app for generic-looking and unfinished patterns.

Standard library only. Reads source files (HTML, CSS and preprocessors, JS/TS/JSX/TSX,
Vue, Svelte, Astro, PHP and common template engines) and reports each finding with
file, line, rule, level and audit category. The text report is grouped in fix-priority
order (typography, color, layout, states, components, content, code, omissions).

It complements, and does not replace, a rendered review: it cannot see rhythm,
composition, optical alignment or real contrast. Treat WARN and INFO as candidates to
confirm on screen; FAIL is shipped placeholder content.

Rules:
  typography  default-font, weights-400-700-only, title-case-heading
  color       pure-black-bg, ai-gradient
  layout      equal-three-columns, vh-unit
  states      dead-link, window-alert, animated-layout-property
  content     lorem-ipsum (FAIL), placeholder-name, ai-cliche-copy, oops-copy
  code        z-index-extreme
  omissions   missing-meta-description, missing-og-image, missing-favicon, missing-skip-link
              (only for files that contain a <head>)

Usage:
  python3 redesign_scan.py <dir-or-file> [...] [--json] [--fail-on fail|warn|info|none]

Exit codes: 0 no finding at or above --fail-on (default fail), 1 otherwise, 2 usage error.
"""
import argparse
import colorsys
import json
import os
import re
import sys

PRIORITY = ["typography", "color", "layout", "states", "components", "content", "code", "omissions"]
LEVELS = {"INFO": 0, "WARN": 1, "FAIL": 2}
EXTS = {".html", ".htm", ".css", ".scss", ".sass", ".less", ".js", ".jsx", ".mjs", ".ts", ".tsx",
        ".vue", ".svelte", ".astro", ".php", ".twig", ".liquid", ".njk", ".hbs", ".erb"}
SKIP_DIRS = {"node_modules", ".git", "dist", "build", "vendor", ".next", ".nuxt", "out", "coverage",
             ".cache", "__pycache__", ".svelte-kit", ".astro"}
DEFAULT_FAMILIES = {"inter", "roboto", "arial", "helvetica", "helvetica neue", "system-ui", "-apple-system",
                    "blinkmacsystemfont", "sans-serif", "segoe ui", "open sans", "ui-sans-serif"}
TW_WEIGHTS = {"thin": 100, "extralight": 200, "light": 300, "normal": 400, "medium": 500,
              "semibold": 600, "bold": 700, "extrabold": 800, "black": 900}

RE_FONT_FAMILY = re.compile(r"font-family\s*:\s*([^;}\n]+)", re.I)
RE_WEIGHT = re.compile(r"font-weight\s*:\s*(\d{3}|normal|bold)\b", re.I)
RE_TW_WEIGHT = re.compile(r"(?<![\w-])font-(thin|extralight|light|normal|medium|semibold|bold|extrabold|black)(?![\w-])")
RE_HEADING = re.compile(r"<h([1-3])\b[^>]*>(.*?)</h\1>", re.I | re.S)
RE_BLACK_BG = re.compile(r"background(?:-color)?\s*:\s*(?:#000(?:000)?(?![0-9a-fA-F])|black\b|rgb\(\s*0\s*,\s*0\s*,\s*0\s*\))", re.I)
RE_TW_BLACK = re.compile(r"(?<![\w-])bg-black(?![\w/-])")
RE_GRADIENT = re.compile(r"(?:linear|radial|conic)-gradient\(([^;}]*)", re.I)
RE_HEX = re.compile(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})(?![0-9a-fA-F])")
RE_TW_PURPLE = re.compile(r"(?<![\w-])(?:from|via|to)-(?:purple|violet|indigo|fuchsia)-\d{2,3}\b")
RE_DEAD_LINK = re.compile(r"href\s*=\s*[\"']#[\"']", re.I)
RE_ALERT = re.compile(r"(?:\bwindow\.|(?<![\w.$]))alert\s*\(")
RE_TRANSITION = re.compile(r"transition(?:-property)?\s*:\s*([^;}\n]*)", re.I)
RE_LAYOUT_PROP = re.compile(r"(?<![\w-])(top|left|right|bottom|width|height|margin(?:-[a-z]+)?)(?![\w-])", re.I)
RE_KEYFRAMES = re.compile(r"@keyframes\s+[\w-]+\s*\{((?:[^{}]*\{[^{}]*\})*[^{}]*)\}", re.I)
RE_KF_PROP = re.compile(r"(?<![\w-])(top|left|width|height|margin)\s*:", re.I)
RE_TW_TRANSITION = re.compile(r"(?<![\w-])transition-\[(?:width|height|left|top|right|bottom|margin)")
RE_THREE_COLS = re.compile(r"repeat\(\s*3\s*,\s*(?:1fr|minmax\([^)]*1fr\))\s*\)|(?<![\w-])grid-cols-3(?![\w-])", re.I)
RE_VH = re.compile(r"(?<![\w.])100vh\b|(?<![\w-])(?:min-)?h-screen(?![\w-])")
RE_LOREM = re.compile(r"lorem ipsum", re.I)
RE_PLACEHOLDER = re.compile(r"\b(?:John|Jane) (?:Doe|Smith)\b|\bAcme (?:Corp|Inc|Co)\b")
RE_CLICHE = re.compile(r"\b(?:elevate[sd]?|seamless(?:ly)?|unleash(?:es|ed)?|next-gen|game[- ]changer|delve|tapestry|"
                       r"supercharge[sd]?|revolutioni[sz]e[sd]?|cutting-edge|in the world of)\b", re.I)
RE_OOPS = re.compile(r"\boops\b", re.I)
RE_ZINDEX = re.compile(r"z-index\s*:\s*(\d+)|(?<![\w-])z-\[(\d+)\]", re.I)
RE_TEXT_NODE = re.compile(r">([^<>]+)<")
RE_STRING = re.compile(r"\"([^\"\n]*\s[^\"\n]*)\"|'([^'\n]*\s[^'\n]*)'")
RE_HEAD = re.compile(r"<head[\s>]", re.I)
RE_META_DESC = re.compile(r"<meta[^>]+name\s*=\s*[\"']description[\"']", re.I)
RE_OG_IMAGE = re.compile(r"og:image", re.I)
RE_FAVICON = re.compile(r"<link[^>]+rel\s*=\s*[\"'][^\"']*icon[^\"']*[\"']", re.I)
RE_SKIP = re.compile(r"href\s*=\s*[\"']#(?:main|content|main-content|primary)[\"']|class\s*=\s*[\"'][^\"']*skip", re.I)

RULES = {
    "default-font": ("WARN", "typography"),
    "weights-400-700-only": ("INFO", "typography"),
    "title-case-heading": ("INFO", "typography"),
    "pure-black-bg": ("WARN", "color"),
    "ai-gradient": ("WARN", "color"),
    "dead-link": ("WARN", "states"),
    "window-alert": ("WARN", "states"),
    "animated-layout-property": ("WARN", "states"),
    "equal-three-columns": ("INFO", "layout"),
    "vh-unit": ("INFO", "layout"),
    "lorem-ipsum": ("FAIL", "content"),
    "placeholder-name": ("WARN", "content"),
    "ai-cliche-copy": ("WARN", "content"),
    "oops-copy": ("WARN", "content"),
    "z-index-extreme": ("WARN", "code"),
    "missing-meta-description": ("WARN", "omissions"),
    "missing-og-image": ("INFO", "omissions"),
    "missing-favicon": ("WARN", "omissions"),
    "missing-skip-link": ("WARN", "omissions"),
}


def iter_files(paths):
    for path in paths:
        if os.path.isfile(path):
            yield path
            continue
        for root, dirs, files in os.walk(path):
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
            for name in sorted(files):
                if os.path.splitext(name)[1].lower() in EXTS:
                    yield os.path.join(root, name)


def line_of(text, index):
    return text.count("\n", 0, index) + 1


def hue_is_purple(hexval):
    if len(hexval) == 3:
        hexval = "".join(c * 2 for c in hexval)
    r, g, b = (int(hexval[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    return 0.67 <= h <= 0.84 and s >= 0.35 and v >= 0.25


def prose_segments(text):
    """Yield (offset, segment) for text nodes and spaced string literals."""
    for m in RE_TEXT_NODE.finditer(text):
        seg = m.group(1)
        if seg.strip() and len(seg.split()) >= 2:
            yield m.start(1), seg
    for m in RE_STRING.finditer(text):
        g = 1 if m.group(1) is not None else 2
        yield m.start(g), m.group(g)


def scan(paths):
    findings = []
    families = []  # (first family, file, line)
    weights = []   # (weight, file, line)

    def add(rule, path, line, message):
        level, category = RULES[rule]
        findings.append({"rule": rule, "level": level, "category": category,
                         "file": path, "line": line, "message": message})

    for path in iter_files(paths):
        try:
            with open(path, encoding="utf-8", errors="replace") as fh:
                text = fh.read()
        except OSError:
            continue

        for m in RE_FONT_FAMILY.finditer(text):
            first = m.group(1).split(",")[0].strip().strip("\"'").lower()
            if first and first not in ("inherit", "initial", "unset") and not first.startswith("var("):
                families.append((first, path, line_of(text, m.start())))
        for m in RE_WEIGHT.finditer(text):
            val = m.group(1).lower()
            weights.append(({"normal": 400, "bold": 700}.get(val) or int(val), path, line_of(text, m.start())))
        for m in RE_TW_WEIGHT.finditer(text):
            weights.append((TW_WEIGHTS[m.group(1)], path, line_of(text, m.start())))

        for m in RE_HEADING.finditer(text):
            inner = " ".join(re.sub(r"<[^>]+>", " ", m.group(2)).split())
            long_words = [w for w in re.findall(r"[A-Za-z][A-Za-z'-]*", inner) if len(w) > 3]
            if len(long_words) >= 3 and all(w[0].isupper() for w in long_words) and not inner.isupper():
                add("title-case-heading", path, line_of(text, m.start()),
                    f"Title Case heading '{inner[:60]}'; sentence case reads calmer")

        for m in RE_BLACK_BG.finditer(text):
            add("pure-black-bg", path, line_of(text, m.start()), "pure black background; use an off-black or tinted dark")
        for m in RE_TW_BLACK.finditer(text):
            add("pure-black-bg", path, line_of(text, m.start()), "bg-black; use an off-black or tinted dark token")

        gradient_lines = set()
        for m in RE_GRADIENT.finditer(text):
            body = m.group(1)
            if any(hue_is_purple(h) for h in RE_HEX.findall(body)) or re.search(r"\b(purple|violet|indigo|magenta)\b", body, re.I):
                gradient_lines.add(line_of(text, m.start()))
        for m in RE_TW_PURPLE.finditer(text):
            gradient_lines.add(line_of(text, m.start()))
        for ln in sorted(gradient_lines):
            add("ai-gradient", path, ln, "purple/indigo gradient, the most common generated-UI look; use a neutral base and one accent")

        for m in RE_DEAD_LINK.finditer(text):
            add("dead-link", path, line_of(text, m.start()), "href=\"#\"; link a real destination or render a disabled control")
        for m in RE_ALERT.finditer(text):
            add("window-alert", path, line_of(text, m.start()), "alert(); show an inline message instead")

        for m in RE_TRANSITION.finditer(text):
            props = RE_LAYOUT_PROP.findall(m.group(1))
            if props:
                add("animated-layout-property", path, line_of(text, m.start()),
                    f"transition on {', '.join(sorted(set(p.lower() for p in props)))}; animate transform and opacity")
        for m in RE_KEYFRAMES.finditer(text):
            props = RE_KF_PROP.findall(m.group(1))
            if props:
                add("animated-layout-property", path, line_of(text, m.start()),
                    f"@keyframes animate {', '.join(sorted(set(p.lower() for p in props)))}; animate transform and opacity")
        for m in RE_TW_TRANSITION.finditer(text):
            add("animated-layout-property", path, line_of(text, m.start()), "layout property transition; animate transform and opacity")

        for m in RE_THREE_COLS.finditer(text):
            add("equal-three-columns", path, line_of(text, m.start()),
                "three equal columns; confirm the content really is three peers, otherwise vary the grid")
        for m in RE_VH.finditer(text):
            add("vh-unit", path, line_of(text, m.start()), "100vh / h-screen jumps on mobile browsers; prefer 100dvh / min-h-dvh")

        for m in RE_LOREM.finditer(text):
            add("lorem-ipsum", path, line_of(text, m.start()), "placeholder Latin text; write real draft copy")
        for m in RE_PLACEHOLDER.finditer(text):
            add("placeholder-name", path, line_of(text, m.start()), f"placeholder name '{m.group(0)}'")
        cliche_lines, oops_lines = {}, set()
        for offset, seg in prose_segments(text):
            for m in RE_CLICHE.finditer(seg):
                cliche_lines.setdefault(line_of(text, offset + m.start()), set()).add(m.group(0).lower())
            for m in RE_OOPS.finditer(seg):
                oops_lines.add(line_of(text, offset + m.start()))
        for ln, words in sorted(cliche_lines.items()):
            add("ai-cliche-copy", path, ln, f"generic marketing words: {', '.join(sorted(words))}; say the specific thing")
        for ln in sorted(oops_lines):
            add("oops-copy", path, ln, "'Oops' error copy; state what failed and what to do")

        for m in RE_ZINDEX.finditer(text):
            value = int(m.group(1) or m.group(2))
            if value >= 999:
                add("z-index-extreme", path, line_of(text, m.start()), f"z-index {value}; use a named z-index scale")

        head = RE_HEAD.search(text)
        if head:
            ln = line_of(text, head.start())
            if not RE_META_DESC.search(text):
                add("missing-meta-description", path, ln, "no <meta name=\"description\">")
            if not RE_OG_IMAGE.search(text):
                add("missing-og-image", path, ln, "no og:image for link previews")
            if not RE_FAVICON.search(text):
                add("missing-favicon", path, ln, "no <link rel=\"icon\">")
            if re.search(r"<body[\s>]", text, re.I) and not RE_SKIP.search(text):
                add("missing-skip-link", path, ln, "no skip-to-content link for keyboard users")

    if families and all(f[0] in DEFAULT_FAMILIES for f in families):
        names = ", ".join(sorted({f[0] for f in families}))
        add("default-font", families[0][1], families[0][2], f"only default families in use ({names}); pick a family with character")
    used = {w[0] for w in weights}
    if len(weights) >= 2 and 700 in used and used <= {400, 700}:
        add("weights-400-700-only", weights[0][1], weights[0][2],
            "only 400 and 700 weights; a 500 or 600 step gives quieter hierarchy")

    order = {c: i for i, c in enumerate(PRIORITY)}
    findings.sort(key=lambda f: (order[f["category"]], f["file"], f["line"], f["rule"]))
    return findings


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="+", help="project directories or files")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    ap.add_argument("--fail-on", choices=["fail", "warn", "info", "none"], default="fail",
                    help="lowest level that makes the exit code 1 (default fail)")
    args = ap.parse_args(argv)
    for p in args.paths:
        if not os.path.exists(p):
            print(f"error: no such path: {p}", file=sys.stderr)
            return 2
    findings = scan(args.paths)
    counts = {lvl: sum(f["level"] == lvl for f in findings) for lvl in ("FAIL", "WARN", "INFO")}
    if args.json:
        print(json.dumps({"counts": counts, "findings": findings}, indent=2, ensure_ascii=False))
    else:
        for rank, category in enumerate(PRIORITY, 1):
            group = [f for f in findings if f["category"] == category]
            if not group:
                continue
            print(f"== {rank}. {category}")
            for f in group:
                print(f"  [{f['level']}] {f['rule']} {f['file']}:{f['line']}  {f['message']}")
        print(f"FAIL {counts['FAIL']}  WARN {counts['WARN']}  INFO {counts['INFO']}")
    if args.fail_on == "none":
        return 0
    floor = LEVELS[args.fail_on.upper()]
    return 1 if any(LEVELS[f["level"]] >= floor for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
