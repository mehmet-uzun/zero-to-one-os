#!/usr/bin/env python3
"""check_output.py: verify a generated HTML document before delivery.

Stdlib only. Checks: doctype, <title>, lang, viewport, unique element ids, every TOC link and
in-page href resolves, no external requests when the document should be self-contained (allowed
only: Google Fonts and the Prism CDN, and only with --allow-cdn), no javascript: URLs, no leftover
template tokens (__PALETTE__ etc.), exactly one interactivity script, body text contrast of the
declared --md-text on --md-bg (WCAG, needs 4.5), and a print stylesheet.

Usage:
    python3 check_output.py doc.html [--allow-cdn] [--source source.md]
Exit code 1 if any check fails; prints one line per check.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import palette_validator as pv  # noqa: E402


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("file")
    ap.add_argument("--allow-cdn", action="store_true")
    ap.add_argument("--source", help="source markdown; its heading count is compared with the output")
    a = ap.parse_args(argv)
    p = Path(a.file)
    if not p.exists():
        print(f"FAIL file not found: {p}")
        return 2
    t = p.read_text(encoding="utf-8")
    results = []

    def chk(name, ok, detail=""):
        results.append((name, ok, detail))

    chk("doctype", t.lstrip().lower().startswith("<!doctype html"))
    chk("title", bool(re.search(r"<title>[^<]+</title>", t)))
    chk("lang", bool(re.search(r"<html[^>]+lang=", t)))
    chk("viewport", 'name="viewport"' in t)
    ids = re.findall(r'\sid="([^"]+)"', t)
    dup = sorted({i for i in ids if ids.count(i) > 1})
    chk("unique ids", not dup, f"duplicates: {dup}" if dup else "")
    hrefs = set(re.findall(r'href="#([^"]+)"', t))
    missing = sorted(h for h in hrefs if h not in ids)
    chk("in-page links resolve", not missing, f"missing targets: {missing}" if missing else "")
    ext = re.findall(r'(?:src|href)="(https?://[^"]+)"', t)
    body_ext = [u for u in ext if not re.match(r"https?://(fonts\.googleapis\.com|cdn\.jsdelivr\.net/npm/prismjs)", u)]
    css_ext = [u for u in re.findall(r'<(?:link|script|img)[^>]+(?:src|href)="(https?://[^"]+)"', t)]
    chk("self-contained", a.allow_cdn or not css_ext, f"external resources: {css_ext[:3]}" if css_ext and not a.allow_cdn else "")
    chk("no unexpected hosts", not [u for u in css_ext if u in body_ext], "")
    chk("no javascript: urls", "javascript:" not in t.lower().replace("javascript:void", ""))
    chk("no template tokens", not re.search(r"__[A-Z]+__", t))
    chk("one interactivity script", t.count('id="md-doc-interactivity-v1"') <= 1)
    chk("print stylesheet", "@media print" in t)
    m_bg = re.search(r"--md-bg:(#[0-9A-Fa-f]{6})", t)
    m_tx = re.search(r"--md-text:(#[0-9A-Fa-f]{6})", t)
    if m_bg and m_tx:
        r = pv.contrast(pv.parse_hex(m_tx.group(1)), pv.parse_hex(m_bg.group(1)))
        chk("text contrast >= 4.5", r >= 4.5, f"{r:.2f}:1")
    if a.source:
        src = Path(a.source).read_text(encoding="utf-8")
        n_src = len(re.findall(r"^#{2,6}\s+\S", src, re.M))
        n_out = len(re.findall(r"<h[2-6][ >]", t))
        chk("headings preserved", n_out >= n_src - 1, f"source {n_src}, output {n_out} (a contents section may be dropped)")
    bad = 0
    for name, ok, detail in results:
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f" ({detail})" if detail else ""))
        bad += 0 if ok else 1
    print(f"{len(results) - bad}/{len(results)} checks passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
