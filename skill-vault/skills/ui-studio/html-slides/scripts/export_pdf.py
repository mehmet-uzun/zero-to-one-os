#!/usr/bin/env python3
"""Export an HTML deck built on assets/deck-template.html to PDF, one 1920x1080 page per slide.

Uses a local headless Chromium-family browser and the template's @media print rules; no npm
packages and no network. Animations and the presenter UI are not part of the PDF.
Exit codes: 0 ok, 1 file missing, 2 no browser, 3 conversion failed, 4 page count differs from slide count.
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile

BROWSERS = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Chromium.app/Contents/MacOS/Chromium",
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
            "google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome", "msedge"]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("deck", help="Deck .html")
    ap.add_argument("output", nargs="?", help="Output PDF (default: deck name with .pdf)")
    ap.add_argument("--timeout", type=int, default=45)
    args = ap.parse_args()
    if not os.path.isfile(args.deck):
        print(f"Error: file not found: {args.deck}", file=sys.stderr)
        return 1
    env = os.environ.get("PDF_BROWSER")
    browser = next((c for c in ([env] if env else []) + BROWSERS if c and (os.path.isfile(c) or shutil.which(c))), None)
    if not browser:
        print("Error: no Chromium-family browser found (set PDF_BROWSER)", file=sys.stderr)
        return 2
    out = os.path.abspath(args.output or os.path.splitext(args.deck)[0] + ".pdf")
    with tempfile.TemporaryDirectory() as prof:
        cmd = [browser, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
               f"--user-data-dir={prof}", "--virtual-time-budget=4000", f"--print-to-pdf={out}",
               "file://" + os.path.abspath(args.deck)]
        if os.environ.get("PDF_NO_SANDBOX") == "1":  # root containers only, trusted decks only
            cmd.insert(3, "--no-sandbox")
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=args.timeout)
        except subprocess.TimeoutExpired:
            proc = subprocess.CompletedProcess(cmd, 0, "", "timed out")  # some builds linger after printing
    if not os.path.isfile(out) or os.path.getsize(out) < 200:
        print(f"Error: browser produced no PDF: {proc.stderr.strip()[:300]}", file=sys.stderr)
        return 3
    with open(args.deck, encoding="utf-8") as fh:
        slides = len(re.findall(r'<section\b[^>]*class="[^"]*\bslide\b', fh.read()))
    try:
        from pypdf import PdfReader
        pages = len(PdfReader(out).pages)
        if pages != slides:
            print(f"Error: PDF has {pages} pages for {slides} slides", file=sys.stderr)
            return 4
    except ImportError:
        print("note: pypdf not installed, page count not verified", file=sys.stderr)
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
