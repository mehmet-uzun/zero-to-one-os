#!/usr/bin/env python3
"""Rasterize the diagram in a diagram HTML file to a transparent PNG.

Renders the original HTML (fonts already wired) in a headless Chromium through
the Playwright Python package and screenshots only the first ``<svg>`` element.
Editorial wrappers (header, cards, footer) are not part of the image.

    python3 export_png.py diagram.html                    # diagram.png, scale 2
    python3 export_png.py diagram.html out.png --scale 3  # print / retina
    python3 export_png.py diagram.html --width 1200       # exact pixel width
    python3 export_png.py --check-browser                 # dependency probe only

Rules this script enforces (see ../references/export.md):

* ``--scale`` is 1, 2, or 3. ``--width`` derives a fractional scale from the
  SVG viewBox and is accepted only between 1 and 4; outside that range the
  diagram should be redrawn at a different size preset instead.
* A page with more than one ``<svg role="img">`` figure (a gallery) or with no
  ``<svg>`` is refused before any browser starts.
* Motion-enabled pages (``data-motion-root``) are captured at ``?motion=static``
  after ``document.fonts.ready`` and only when the root reports
  ``data-frame="static"``; never after an arbitrary delay.
* Playwright is never installed automatically. When it is missing the script
  prints the install instruction and exits 3.

Exit codes: 0 ok, 2 invalid input, 3 missing optional dependency, 4 render failure.
The script itself makes no network calls; the rendered page may load the web
fonts its HTML references.
"""

from __future__ import annotations

import argparse
import re
import struct
import sys
from pathlib import Path

MISSING_BROWSER_MESSAGE = (
    "PNG export needs the Playwright Python package and a Chromium browser, "
    "provisioned by you or the host environment. This skill never installs "
    "runtime dependencies automatically. If you approve the install, run it "
    "yourself (for example inside a virtual environment: "
    "`python3 -m pip install playwright` then `python3 -m playwright install "
    "chromium`), then ask for the export again. SVG export does not need it."
)

SVG_OPEN_RE = re.compile(r"<svg\b[^>]*>", re.IGNORECASE)
FIGURE_SVG_RE = re.compile(r"<svg\b[^>]*\brole\s*=\s*[\"']img[\"']", re.IGNORECASE)
VIEWBOX_RE = re.compile(
    r"\bviewBox\s*=\s*[\"']\s*([-\d.]+)[\s,]+([-\d.]+)[\s,]+([\d.]+)[\s,]+([\d.]+)\s*[\"']",
    re.IGNORECASE,
)
MOTION_ROOT_RE = re.compile(r"\bdata-motion-root\b", re.IGNORECASE)

MIN_FRACTIONAL_SCALE = 1.0
MAX_FRACTIONAL_SCALE = 4.0


class InputError(ValueError):
    """Raised for input the export must refuse."""


def viewbox_width(html: str) -> float:
    opening = SVG_OPEN_RE.search(html)
    if opening is None:
        raise InputError("no <svg> block found in source; nothing to export")
    match = VIEWBOX_RE.search(opening.group(0))
    if match is None:
        raise InputError("the diagram <svg> has no viewBox; refuse to guess its size")
    width = float(match.group(3))
    if width <= 0:
        raise InputError("the diagram viewBox width must be positive")
    return width


def validate_source(source: Path) -> str:
    if not source.is_file():
        raise InputError(f"source not found: {source}")
    html = source.read_text(encoding="utf-8")
    if SVG_OPEN_RE.search(html) is None:
        raise InputError("no <svg> block found in source; nothing to export")
    if len(FIGURE_SVG_RE.findall(html)) > 1:
        raise InputError(
            "source holds more than one diagram figure (a gallery or "
            "multi-diagram page); pick or split out a specific diagram file"
        )
    return html


def resolve_scale(html: str, scale: int | None, width: int | None) -> float:
    if scale is not None and width is not None:
        raise InputError("use either --scale or --width, not both")
    if width is not None:
        if width <= 0:
            raise InputError("--width must be a positive pixel count")
        factor = width / viewbox_width(html)
        if factor < MIN_FRACTIONAL_SCALE:
            raise InputError(
                f"--width {width} needs scale {factor:.3f} (< 1), which blurs the "
                "type; redraw the diagram at a smaller size preset instead"
            )
        if factor > MAX_FRACTIONAL_SCALE:
            raise InputError(
                f"--width {width} needs scale {factor:.3f} (> 4); redraw the "
                "diagram at a larger size preset instead"
            )
        return factor
    if scale is None:
        return 2.0
    if scale not in (1, 2, 3):
        raise InputError("--scale must be 1, 2, or 3")
    return float(scale)


def playwright_available() -> bool:
    try:
        import playwright.sync_api  # noqa: F401
    except ImportError:
        return False
    return True


def png_size(path: Path) -> tuple[int, int]:
    with path.open("rb") as handle:
        header = handle.read(24)
    if len(header) < 24 or header[:8] != b"\x89PNG\r\n\x1a\n":
        return (0, 0)
    width, height = struct.unpack(">II", header[16:24])
    return width, height


RELEASE_OVERFLOW_JS = (
    "el => { for (let a = el.parentElement; a; a = a.parentElement) "
    "a.style.setProperty('overflow', 'visible', 'important'); }"
)
STATIC_FRAME_JS = (
    "() => { const r = document.querySelector('[data-motion-root]'); "
    "return r ? r.getAttribute('data-frame') : null; }"
)


def render(source: Path, output: Path, scale: float, motion: bool) -> None:
    from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
    from playwright.sync_api import sync_playwright

    url = source.resolve().as_uri() + ("?motion=static" if motion else "")
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            page = browser.new_page(device_scale_factor=scale)
            page.goto(url, wait_until="domcontentloaded")
            try:
                page.wait_for_load_state("networkidle", timeout=15000)
            except PlaywrightTimeoutError:
                # A proxied network can stall webfont subrequests indefinitely:
                # cancel the outstanding load and capture with fallback fonts.
                page.evaluate("window.stop()")
                page.wait_for_timeout(4000)
                print(
                    "warning: webfont request stalled; captured with fallback "
                    "typography, the PNG may not match the intended fonts",
                    file=sys.stderr,
                )
            page.evaluate("() => document.fonts.ready.then(() => true)")
            if motion:
                frame = page.evaluate(STATIC_FRAME_JS)
                if frame != "static":
                    raise RuntimeError(
                        "motion root did not report data-frame=\"static\" at "
                        f"?motion=static (got {frame!r}); fix the source controller"
                    )
            svg = page.locator("svg").first
            # Release clipping ancestors (local scroller, overflow:hidden chrome)
            # so an SVG wider than its frame is captured whole.
            svg.evaluate(RELEASE_OVERFLOW_JS)
            svg.screenshot(path=str(output), omit_background=True)
        finally:
            browser.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Rasterize a diagram HTML file to PNG.")
    parser.add_argument("source", type=Path, nargs="?", help="source .html diagram file")
    parser.add_argument(
        "output",
        type=Path,
        nargs="?",
        help="output .png path (default: <source-stem>.png next to the source)",
    )
    parser.add_argument("--scale", type=int, help="device scale factor: 1, 2 (default), or 3")
    parser.add_argument(
        "--width",
        type=int,
        help="exact output width in pixels; derives a scale between 1 and 4",
    )
    parser.add_argument(
        "--check-browser",
        action="store_true",
        help="only report whether the optional browser dependency is importable",
    )
    args = parser.parse_args(argv)

    if args.check_browser:
        if playwright_available():
            print("playwright: available")
            return 0
        print(MISSING_BROWSER_MESSAGE, file=sys.stderr)
        return 3
    if args.source is None:
        print("error: a source .html file is required", file=sys.stderr)
        return 2

    try:
        html = validate_source(args.source)
        scale = resolve_scale(html, args.scale, args.width)
    except (InputError, UnicodeDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if not playwright_available():
        print(MISSING_BROWSER_MESSAGE, file=sys.stderr)
        return 3

    output = args.output if args.output is not None else args.source.with_suffix(".png")
    try:
        render(args.source, output, scale, bool(MOTION_ROOT_RE.search(html)))
    except Exception as exc:  # browser launch, navigation, or capture failure
        print(f"error: render failed: {exc}", file=sys.stderr)
        return 4
    width, height = png_size(output)
    print(f"{output} ({width}x{height} px, scale {scale:g}, {output.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
