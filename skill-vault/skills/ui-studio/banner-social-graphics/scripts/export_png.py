#!/usr/bin/env python3
"""export_png.py — capture a local HTML design at an exact pixel size as PNG.

Backends, in order:
  1. Playwright for Python, if installed (waits for load and web fonts).
  2. A Chrome or Chromium binary in headless mode ($CHROME_BIN, PATH, or the
     standard macOS application path).
If neither is available, the script exits with status 3 and says so; deliver
the HTML and mark the PNG as pending.

Carousel / multi-card pages: capture the whole stack once and slice it into
equal cards with --split-height (needs Pillow).

Examples:
  python3 export_png.py hero.html --size 1200x630 --out exports/hero-1200x630.png
  python3 export_png.py hero.html --size 1200x630 --scale 2 --out exports/hero@2x.png
  python3 export_png.py cards.html --size 1080x7200 --split-height 1440 \\
      --out exports/carousel.png            # -> carousel-01.png ... carousel-05.png

Output: one JSON line on stdout with the files written and their pixel sizes.
Exit codes: 0 ok, 1 capture or size check failed, 2 bad arguments, 3 no backend.
Only file:// pages are captured; the script never opens remote URLs itself
(pages may still load web fonts they link).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

MAC_CHROME_PATHS = (
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
)
CHROME_NAMES = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome")


def parse_size(value: str) -> Tuple[int, int]:
    m = re.fullmatch(r"\s*(\d+)\s*[xX]\s*(\d+)\s*", value)
    if not m or int(m.group(1)) <= 0 or int(m.group(2)) <= 0:
        raise argparse.ArgumentTypeError("size must look like 1200x630")
    return int(m.group(1)), int(m.group(2))


def find_chrome() -> Optional[str]:
    env = os.environ.get("CHROME_BIN")
    if env and Path(env).exists():
        return env
    for name in CHROME_NAMES:
        found = shutil.which(name)
        if found:
            return found
    for path in MAC_CHROME_PATHS:
        if Path(path).exists():
            return path
    return None


def capture_playwright(url: str, size: Tuple[int, int], scale: int, wait_ms: int, out: Path) -> bool:
    try:
        from playwright.sync_api import sync_playwright  # type: ignore[import-not-found]
    except ImportError:
        return False
    width, height = size
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=scale)
            page.goto(url, wait_until="load")
            page.evaluate("document.fonts ? document.fonts.ready.then(() => true) : true")
            page.wait_for_timeout(wait_ms)
            page.screenshot(path=str(out), clip={"x": 0, "y": 0, "width": width, "height": height})
        finally:
            browser.close()
    return True


def capture_chrome(chrome: str, url: str, size: Tuple[int, int], scale: int, wait_ms: int, out: Path,
                   timeout_s: float = 120.0) -> Tuple[bool, str]:
    """Headless Chrome screenshot. Some builds keep running after writing the
    screenshot, so completion is detected from the file (written and stable),
    not from the process exit; the browser is then terminated."""
    width, height = size
    partial = out.with_name(out.stem + ".partial" + out.suffix)
    with tempfile.TemporaryDirectory(prefix="export-png-profile-") as profile, \
            tempfile.TemporaryFile(mode="w+") as errlog:
        cmd = [
            chrome,
            "--headless=new",
            "--disable-gpu",
            "--hide-scrollbars",
            "--no-first-run",
            "--no-default-browser-check",
            f"--user-data-dir={profile}",
            f"--window-size={width},{height}",
            f"--force-device-scale-factor={scale}",
            f"--virtual-time-budget={wait_ms}",
            f"--screenshot={partial}",
            url,
        ]
        try:
            proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=errlog)
        except OSError as exc:
            return False, str(exc)
        deadline = time.monotonic() + timeout_s
        last_size, stable_ticks = -1, 0
        while time.monotonic() < deadline:
            exited = proc.poll() is not None
            if partial.exists():
                current = partial.stat().st_size
                stable_ticks = stable_ticks + 1 if (current > 0 and current == last_size) else 0
                last_size = current
                if stable_ticks >= 2:
                    break
            if exited and not partial.exists():
                break
            time.sleep(0.25)
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
        errlog.seek(0)
        stderr_tail = errlog.read()[-400:]
    if partial.exists() and partial.stat().st_size > 0:
        os.replace(partial, out)
        return True, ""
    if time.monotonic() >= deadline:
        stderr_tail = f"timed out after {int(timeout_s)} s. {stderr_tail}"
    return False, stderr_tail


def image_size(path: Path) -> Optional[Tuple[int, int]]:
    try:
        from PIL import Image
    except ImportError:
        return None
    with Image.open(path) as im:
        return im.size


def split_cards(path: Path, card_height_px: int) -> List[Path]:
    """Slice a vertical stack into equal cards: name.png -> name-01.png, name-02.png ..."""
    from PIL import Image

    outputs: List[Path] = []
    with Image.open(path) as im:
        width, height = im.size
        if card_height_px <= 0 or height % card_height_px != 0:
            raise ValueError(f"image height {height}px is not a multiple of the card height {card_height_px}px")
        count = height // card_height_px
        for i in range(count):
            card = im.crop((0, i * card_height_px, width, (i + 1) * card_height_px))
            target = path.with_name(f"{path.stem}-{i + 1:02d}{path.suffix}")
            card.save(target)
            outputs.append(target)
    return outputs


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Capture a local HTML file as an exact-size PNG.")
    ap.add_argument("html", type=Path, help="local HTML file")
    ap.add_argument("--size", type=parse_size, required=True, help="viewport in design px, e.g. 1200x630")
    ap.add_argument("--out", type=Path, required=True, help="PNG path")
    ap.add_argument("--scale", type=int, default=1, help="device-scale factor (2 = retina export)")
    ap.add_argument("--wait", type=float, default=3.0, help="seconds to let fonts and images load (default 3)")
    ap.add_argument("--split-height", type=int, default=0, help="slice the capture into cards of this design height")
    ap.add_argument("--backend", choices=("auto", "playwright", "chrome"), default="auto")
    args = ap.parse_args(argv)

    if not args.html.is_file():
        print(json.dumps({"status": "error", "error": f"not a file: {args.html}"}))
        return 2
    if args.scale < 1:
        print(json.dumps({"status": "error", "error": "--scale must be >= 1"}))
        return 2
    if args.split_height and args.size[1] % args.split_height:
        print(json.dumps({"status": "error", "error": "--size height must be a multiple of --split-height"}))
        return 2

    url = args.html.resolve().as_uri()
    out = args.out.resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    wait_ms = int(args.wait * 1000)

    backend = None
    detail = ""
    if args.backend in ("auto", "playwright"):
        try:
            if capture_playwright(url, args.size, args.scale, wait_ms, out):
                backend = "playwright"
        except Exception as exc:  # browser not installed for playwright, launch failure
            detail = f"playwright failed: {exc}"
    if backend is None and args.backend in ("auto", "chrome"):
        chrome = find_chrome()
        if chrome:
            ok, err = capture_chrome(chrome, url, args.size, args.scale, wait_ms, out)
            if ok:
                backend = "chrome"
            else:
                detail = (detail + " | " if detail else "") + f"chrome failed: {err}"
    if backend is None:
        status = 3 if not detail else 1
        print(json.dumps({"status": "pending", "error": detail or "no capture backend (install Playwright or Chrome/Chromium)",
                          "deliver": str(args.html)}))
        return status

    expected = (args.size[0] * args.scale, args.size[1] * args.scale)
    actual = image_size(out)
    result = {"status": "ok", "backend": backend, "files": [{"file": str(out), "size": list(actual) if actual else None}]}
    if actual is not None and actual != expected:
        result.update(status="size_mismatch", expected=list(expected))
        print(json.dumps(result))
        return 1
    if args.split_height:
        try:
            cards = split_cards(out, args.split_height * args.scale)
        except (ImportError, ValueError) as exc:
            result.update(status="split_failed", error=str(exc))
            print(json.dumps(result))
            return 1
        result["cards"] = [{"file": str(c), "size": list(image_size(c) or ())} for c in cards]
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
