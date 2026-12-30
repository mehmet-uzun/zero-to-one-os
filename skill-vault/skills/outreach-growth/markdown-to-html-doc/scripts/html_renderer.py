#!/usr/bin/env python3
"""html_renderer.py: render the block tree from markdown_parser.py to one self-contained HTML file.

Stdlib only. Output has inline CSS, a sticky TOC, H2 sections (for search and scrollspy),
print CSS, and light/dark tokens. By default there are NO external requests (system fonts,
no syntax highlighter). Pass cdn=True / --cdn to add Google Fonts and Prism.js.

Config (optional JSON), precedence: --config > project md-html/config.json > user-level config > defaults.
Keys: brand{primary,accent,bg,text}, style (technical|editorial|minimal|playful|paper), toc_behavior
(sticky-sidebar|collapsible-top|none), toc_max_depth, heading_font, body_font, lang, footer_text, cdn,
color_scheme (auto|light). MD_HTML_NO_CONFIG=1 ignores config files.

Usage:
    python3 html_renderer.py --sections sections.json --output doc.html [--style paper] [--cdn]
    python3 html_renderer.py --sample
"""
from __future__ import annotations

import argparse
import html
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import markdown_parser as mp  # noqa: E402
import palette_validator as pv  # noqa: E402

DEFAULTS = {
    "brand": {"primary": "#2B5CA8", "accent": "#2B5CA8", "bg": "#FFFFFF", "text": "#1A2230"},
    "style": "technical", "toc_behavior": "sticky-sidebar", "toc_max_depth": 3,
    "heading_font": "Inter", "body_font": "Inter", "lang": "en", "footer_text": "",
    "cdn": False, "color_scheme": "auto",
}

# Print-first "paper" preset: warm canvas, one ink accent (kept to a few percent of the surface),
# serif body, tabular numerals, solid hex fills (alpha fills are double-painted by print engines).
PAPER_PALETTE = {
    "--md-bg": "#F5F4ED", "--md-surface": "#EFEDE3", "--md-border": "#D9D6C8", "--md-text": "#2B2A27",
    "--md-text-muted": "#5C5A52", "--md-accent": "#1B365D", "--md-accent-soft": "#E4ECF5",
    "--md-code-bg": "#EAE8DC", "--md-link": "#1B365D", "--md-link-hover": "#0F2240",
    "--md-success": "#2F6B3F", "--md-warn": "#8A5A12",
}

STYLE_CSS = {
    "technical": "body.style-technical{max-width:960px}body.style-technical pre{font-size:.875rem}",
    "editorial": "body.style-editorial{max-width:760px;line-height:1.75}body.style-editorial p{font-size:1.0625rem}"
                 "body.style-editorial main h2{margin-top:3.5rem}",
    "minimal": "body.style-minimal{max-width:700px}body.style-minimal main h2{font-weight:400;border-bottom:0}"
               "body.style-minimal .callout{background:transparent;border-left-width:2px}",
    "playful": "body.style-playful .callout{border-radius:1rem;box-shadow:0 4px 16px rgba(0,0,0,.05)}"
               "body.style-playful{line-height:1.7}",
    "paper": "body.style-paper{max-width:760px;font-family:var(--md-font-serif);line-height:1.65}"
             "body.style-paper main h1,body.style-paper main h2,body.style-paper main h3{font-weight:500}"
             "body.style-paper td,body.style-paper th{font-variant-numeric:tabular-nums}"
             "body.style-paper em{font-style:normal;color:var(--md-accent)}"
             "body.style-paper .callout{border-radius:0}",
}

BASE_CSS = """
:root{__PALETTE__--md-scale:1.25;--md-font-heading:__HFONT__;--md-font-body:__BFONT__;
--md-font-serif:Charter,Georgia,Palatino,'Times New Roman',serif}
__DARK__
*{box-sizing:border-box}html{scroll-behavior:smooth;-webkit-text-size-adjust:100%}
body{margin:0 auto;padding:2rem 1.25rem 4rem;background:var(--md-bg);color:var(--md-text);
font-family:var(--md-font-body);font-size:16px;line-height:1.6;max-width:960px}
.skip{position:absolute;left:-999px}.skip:focus{left:1rem;top:1rem;background:var(--md-bg);padding:.5rem;z-index:20}
main h1,main h2,main h3,main h4,main h5,main h6{font-family:var(--md-font-heading);line-height:1.25;margin:1.5em 0 .5em;
font-weight:600;scroll-margin-top:1rem}
main h1{font-size:calc(1rem*var(--md-scale)*var(--md-scale)*var(--md-scale)*var(--md-scale));margin-top:0}
main h2{font-size:calc(1rem*var(--md-scale)*var(--md-scale)*var(--md-scale));border-bottom:1px solid var(--md-border);padding-bottom:.3em}
main h3{font-size:calc(1rem*var(--md-scale)*var(--md-scale))}main h4{font-size:calc(1rem*var(--md-scale))}
main h5,main h6{font-size:1rem;color:var(--md-text-muted)}
p{margin:.5em 0 1em}a{color:var(--md-link);text-underline-offset:2px}a:hover{color:var(--md-link-hover)}
code{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;background:var(--md-code-bg);padding:.15em .35em;border-radius:4px;font-size:.9em}
pre{background:var(--md-code-bg);border:1px solid var(--md-border);border-radius:8px;padding:1rem 1.25rem;overflow-x:auto;
font-size:.875rem;line-height:1.55;margin:1.5em 0;position:relative}pre code{background:transparent;padding:0;font-size:1em}
table{width:100%;border-collapse:collapse;margin:1.5em 0;font-size:.9375rem;display:block;overflow-x:auto}
th,td{border:1px solid var(--md-border);padding:.5em .75em;text-align:left}th{background:var(--md-surface);font-weight:600}
.align-center{text-align:center}.align-right{text-align:right}
blockquote{border-left:3px solid var(--md-border);margin:1.5em 0;padding:.25em 0 .25em 1.25em;color:var(--md-text-muted)}
ul,ol{padding-left:1.5em;margin:.5em 0 1em}li{margin:.25em 0}li.task{list-style:none;margin-left:-1.25em}
li.task input{margin-right:.5em}hr{border:0;border-top:1px solid var(--md-border);margin:3em 0}img{max-width:100%;height:auto}
.callout{border-left:4px solid var(--md-accent);background:var(--md-accent-soft);padding:.75rem 1rem .75rem 1.25rem;margin:1.5em 0;border-radius:0 8px 8px 0}
.callout-label{font-family:var(--md-font-heading);font-weight:600;font-size:.8125rem;text-transform:uppercase;letter-spacing:.05em;color:var(--md-accent);margin-bottom:.25em}
.callout-note{border-left-color:var(--md-link)}.callout-tip{border-left-color:var(--md-success)}.callout-tip .callout-label{color:var(--md-success)}
.callout-warning,.callout-caution{border-left-color:var(--md-warn)}.callout-warning .callout-label,.callout-caution .callout-label{color:var(--md-warn)}
.callout p:first-of-type{margin-top:0}.callout p:last-child{margin-bottom:0}
nav.toc{font-size:.9375rem;line-height:1.5}nav.toc ol{padding-left:1.1em;list-style:none}nav.toc>ol{padding-left:0}
nav.toc a{color:var(--md-text-muted);text-decoration:none;display:block;padding:.15em .25em;border-radius:3px}
nav.toc a:hover{color:var(--md-link);background:var(--md-accent-soft)}
nav.toc a[aria-current="location"]{color:var(--md-accent);font-weight:600;background:var(--md-accent-soft)}
body.toc-sticky-sidebar{display:grid;grid-template-columns:230px minmax(0,1fr);gap:2.5rem;max-width:1200px}
body.toc-sticky-sidebar nav.toc{position:sticky;top:1.5rem;align-self:start;max-height:calc(100vh - 3rem);overflow-y:auto;border-right:1px solid var(--md-border);padding-right:1rem}
@media(max-width:800px){body.toc-sticky-sidebar{display:block}body.toc-sticky-sidebar nav.toc{position:static;border-right:0;max-height:none;margin-bottom:2rem}}
body.toc-collapsible-top nav.toc{background:var(--md-surface);border:1px solid var(--md-border);border-radius:8px;padding:1rem 1.25rem;margin-bottom:2rem}
body.toc-collapsible-top nav.toc summary{cursor:pointer;font-weight:600}
.md-search{position:sticky;top:0;background:var(--md-bg);padding:.5rem 0 .75rem;z-index:10;border-bottom:1px solid var(--md-border);margin-bottom:1rem}
.md-search input{width:100%;padding:.5rem .75rem;border:1px solid var(--md-border);border-radius:6px;font:inherit;background:var(--md-surface);color:var(--md-text)}
.md-search input:focus{outline:2px solid var(--md-accent);outline-offset:2px}.md-search .count{font-size:.8125rem;color:var(--md-text-muted)}
main section[hidden]{display:none}
.code-copy{position:absolute;top:.5rem;right:.5rem;background:var(--md-surface);color:var(--md-text-muted);border:1px solid var(--md-border);border-radius:5px;padding:.2em .5em;font:inherit;font-size:.75rem;cursor:pointer;opacity:0}
pre:hover .code-copy,.code-copy:focus{opacity:1}.code-copy.copied{color:var(--md-success)}
footer.md-footer{margin-top:4rem;padding-top:1.5rem;border-top:1px solid var(--md-border);color:var(--md-text-muted);font-size:.875rem}
@media(prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}html{scroll-behavior:auto}}
@media print{body,body.toc-sticky-sidebar{display:block;max-width:none;background:#fff;color:#000;padding:0}
nav.toc,.md-search,.code-copy,.skip{display:none!important}main section[hidden]{display:block!important}
.callout{background:var(--md-surface);break-inside:avoid}pre,table,blockquote,img{break-inside:avoid}h2,h3{break-after:avoid}
a{color:#000;text-decoration:underline}pre{white-space:pre-wrap;overflow:visible}table{display:table}}
"""


def load_config(path: str | None) -> dict:
    cfg = json.loads(json.dumps(DEFAULTS))
    if os.environ.get("MD_HTML_NO_CONFIG") == "1":
        return cfg
    if path:
        candidates = [Path(path)]
    else:  # later entries override earlier ones: user-level, then project
        candidates = [Path.home() / ".config" / "md-html" / "config.json", Path.cwd() / "md-html" / "config.json"]
    for p in candidates:
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for k, v in data.items():
            if isinstance(v, dict) and isinstance(cfg.get(k), dict):
                cfg[k].update(v)
            else:
                cfg[k] = v
    return cfg


def _css_vars(pal: dict) -> str:
    return "".join(f"{k}:{v};" for k, v in pal.items())


def _palette(cfg: dict) -> tuple[dict, str]:
    if cfg["style"] == "paper":
        return PAPER_PALETTE, ""
    b = cfg["brand"]

    def P(k):
        return pv.parse_hex(b[k]) if b.get(k) else None

    light = pv.derive_palette(P("primary") or pv.parse_hex("#2B5CA8"), P("accent"), P("bg"), P("text"))
    dark_css = ""
    if cfg.get("color_scheme") == "auto":
        acc = P("accent") or P("primary") or pv.parse_hex("#2B5CA8")
        dark = pv.derive_palette(acc, acc, pv.parse_hex("#14181F"), pv.parse_hex("#E8ECF2"))
        dark_css = "@media(prefers-color-scheme:dark){:root:not([data-theme=light]){" + _css_vars(dark) + "}}"
    return light, dark_css


def _inline(t: str) -> str:
    return mp.render_inline_html(t)


def _list_html(node: dict) -> str:
    tag = "ol" if node.get("ordered") else "ul"
    out = []
    for it in node["items"]:
        box, cls = "", ""
        if it.get("checked") is not None:
            cls = ' class="task"'
            box = f'<input type="checkbox" disabled{" checked" if it["checked"] else ""}> '
        kids = _list_html(it["children"]) if it.get("children") else ""
        out.append(f"<li{cls}>{box}{_inline(it['text'])}{kids}</li>")
    return f"<{tag}>{''.join(out)}</{tag}>"


def render_block(b: dict) -> str:
    t = b["type"]
    if t == "heading":
        return f'<h{b["level"]} id="{b["anchor"]}">{_inline(b["text"])}</h{b["level"]}>'
    if t == "paragraph":
        return f"<p>{_inline(b['text'])}</p>"
    if t == "hr":
        return "<hr>"
    if t == "code":
        lang = b.get("language") or "text"
        return ('<pre><button class="code-copy" type="button" aria-label="Copy code">Copy</button>'
                f'<code class="language-{html.escape(lang)}">{html.escape(b["body"])}</code></pre>')
    if t == "list":
        return _list_html(b)
    if t == "table":
        al = b.get("aligns") or []
        head = "".join(f'<th class="align-{al[i] if i < len(al) else "left"}">{_inline(h)}</th>'
                       for i, h in enumerate(b["headers"]))
        body = "".join("<tr>" + "".join(f'<td class="align-{al[i] if i < len(al) else "left"}">{_inline(c)}</td>'
                                         for i, c in enumerate(r)) + "</tr>" for r in b["rows"])
        return f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"
    if t == "callout":
        kind = b.get("kind", "NOTE")
        paras = "".join(f"<p>{_inline(p)}</p>" for p in b["paragraphs"])
        return (f'<aside class="callout callout-{kind.lower()}" role="note"><div class="callout-label">'
                f'{html.escape(kind.title())}</div>{paras}</aside>')
    if t == "blockquote":
        return "<blockquote>" + "".join(f"<p>{_inline(p)}</p>" for p in b["paragraphs"]) + "</blockquote>"
    return ""


def render_toc(blocks, max_depth: int, behavior: str) -> str:
    if behavior == "none":
        return ""
    items = [b for b in blocks if b["type"] == "heading" and 2 <= b["level"] <= max_depth + 1]
    if not items:
        return ""
    out = ['<nav class="toc" aria-label="Table of contents">']
    if behavior == "collapsible-top":
        out.append("<details open><summary>Contents</summary>")
    out.append("<ol>")
    last = 2
    for h in items:
        lvl = h["level"]
        if lvl > last:
            out.append("<ol>" * (lvl - last))
        elif lvl < last:
            out.append("</ol>" * (last - lvl))
        last = lvl
        out.append(f'<li><a href="#{h["anchor"]}">{html.escape(h["text"])}</a></li>')
    out.append("</ol>" * (last - 1))
    if behavior == "collapsible-top":
        out.append("</details>")
    out.append("</nav>")
    return "\n".join(out)


def render_body(blocks: list[dict]) -> str:
    """H1 and intro blocks first, then one <section> per H2 (used by search and scrollspy)."""
    parts, in_sec = [], False
    for b in blocks:
        if b["type"] == "heading" and b["level"] == 2:
            if in_sec:
                parts.append("</section>")
            parts.append(f'<section data-section="{b["anchor"]}">')
            in_sec = True
        parts.append(render_block(b))
    if in_sec:
        parts.append("</section>")
    return "\n".join(parts)


def _font_stack(name: str) -> str:
    return f"'{name}', system-ui, -apple-system, 'Segoe UI', sans-serif"


def render(sections: dict, cfg: dict | None = None) -> str:
    cfg = cfg or json.loads(json.dumps(DEFAULTS))
    meta, blocks = sections.get("meta", {}), sections.get("blocks", [])
    title = meta.get("title") or "Document"
    pal, dark_css = _palette(cfg)
    style = cfg["style"] if cfg["style"] in STYLE_CSS else "technical"
    cdn = bool(cfg.get("cdn"))
    css = (BASE_CSS.replace("__PALETTE__", _css_vars(pal)).replace("__DARK__", dark_css)
           .replace("__HFONT__", _font_stack(cfg["heading_font"])).replace("__BFONT__", _font_stack(cfg["body_font"]))
           + STYLE_CSS[style])
    head_ext = tail_ext = ""
    if cdn:
        fams = "&".join(f"family={f.replace(' ', '+')}:wght@400;600"
                        for f in sorted({cfg["heading_font"], cfg["body_font"]}))
        head_ext = ('<link rel="preconnect" href="https://fonts.googleapis.com" crossorigin>\n'
                    f'<link rel="stylesheet" href="https://fonts.googleapis.com/css2?{fams}&display=swap">\n'
                    '<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/prismjs@1.29.0/themes/prism.min.css">')
        tail_ext = ('<script defer src="https://cdn.jsdelivr.net/npm/prismjs@1.29.0/components/prism-core.min.js"></script>\n'
                    '<script defer src="https://cdn.jsdelivr.net/npm/prismjs@1.29.0/plugins/autoloader/prism-autoloader.min.js"></script>')
    toc = render_toc(blocks, int(cfg["toc_max_depth"]), cfg["toc_behavior"])
    footer = f'<footer class="md-footer">{html.escape(cfg["footer_text"])}</footer>' if cfg.get("footer_text") else ""
    search = ('<div class="md-search" role="search"><input type="search" id="md-search-input" '
              'placeholder="Filter sections (Esc clears)" aria-label="Filter document sections">'
              '<span class="count" id="md-search-count" aria-live="polite"></span></div>')
    toc_cls = "toc-" + (cfg["toc_behavior"] if toc else "none")
    return f"""<!DOCTYPE html>
<html lang="{html.escape(cfg['lang'])}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
{head_ext}
<style>{css}</style>
</head>
<body class="style-{style} {toc_cls}">
<a class="skip" href="#main">Skip to content</a>
{toc}
<main id="main">
{search}
{render_body(blocks)}
{footer}
</main>
{tail_ext}
</body>
</html>"""


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--sections"); ap.add_argument("--output"); ap.add_argument("--config")
    ap.add_argument("--style", choices=sorted(STYLE_CSS)); ap.add_argument("--cdn", action="store_true")
    ap.add_argument("--lang"); ap.add_argument("--sample", action="store_true")
    a = ap.parse_args(argv)
    if a.sample:
        sections = mp.parse_markdown(mp.SAMPLE_MARKDOWN)
    elif a.sections:
        raw = sys.stdin.read() if a.sections == "-" else Path(a.sections).read_text(encoding="utf-8")
        sections = json.loads(raw)
    else:
        ap.print_help(); return 0
    cfg = load_config(a.config)
    if a.style:
        cfg["style"] = a.style
    if a.cdn:
        cfg["cdn"] = True
    if a.lang:
        cfg["lang"] = a.lang
    out = render(sections, cfg)
    if a.output and a.output != "-":
        Path(a.output).write_text(out, encoding="utf-8")
        print(f"wrote {a.output}: {len(out):,} bytes")
    else:
        print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
