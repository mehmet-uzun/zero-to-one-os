"""Verify pixel art outputs: color count, palette membership, block grid, video validity.

    python3 verify_pixel_art.py out.png --block 8 --palette NES
    python3 verify_pixel_art.py out.png --block 4 --max-colors 32
    python3 verify_pixel_art.py out.png --video out.mp4 --frames 90
    python3 verify_pixel_art.py --video out.mp4

Prints a JSON report; exit code 0 = all checks passed, 1 = a check failed, 2 = usage or read error.
Image checks need Pillow; video checks need ffprobe on PATH.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys

try:
    from .palettes import PALETTES
except ImportError:
    from palettes import PALETTES


def check_image(path, block=None, palette=None, max_colors=None):
    from PIL import Image, ImageChops

    nearest = getattr(Image, "Resampling", Image).NEAREST
    img = Image.open(path).convert("RGB")
    w, h = img.size
    colors = {c for _, c in img.getcolors(maxcolors=w * h)}
    report = {"image": path, "size": [w, h], "colors": len(colors), "checks": {}}
    checks = report["checks"]

    if palette:
        allowed = set(PALETTES[palette])
        outside = sorted(colors - allowed)
        checks["palette_subset"] = {"ok": not outside, "palette": palette, "outside": [list(c) for c in outside[:8]]}
        checks["color_count"] = {"ok": len(colors) <= len(allowed), "limit": len(allowed)}
    if max_colors:
        checks["max_colors"] = {"ok": len(colors) <= max_colors, "limit": max_colors}
    if block:
        divisible = w % block == 0 and h % block == 0
        uniform = False
        if divisible:
            small = img.resize((w // block, h // block), nearest)
            uniform = ImageChops.difference(small.resize((w, h), nearest), img).getbbox() is None
        checks["block_grid"] = {"ok": divisible and uniform, "block": block, "divisible": divisible, "uniform_blocks": uniform}
    return report


def check_video(path, frames=None):
    report = {"video": path, "checks": {}}
    if not os.path.isfile(path) or os.path.getsize(path) == 0:
        report["checks"]["exists"] = {"ok": False}
        return report
    report["checks"]["exists"] = {"ok": True, "bytes": os.path.getsize(path)}
    if shutil.which("ffprobe") is None:
        report["checks"]["ffprobe"] = {"ok": False, "error": "ffprobe not on PATH (unverified)"}
        return report
    proc = subprocess.run(
        ["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0",
         "-show_entries", "stream=codec_name,width,height,nb_read_frames", "-of", "json", path],
        capture_output=True, text=True)
    if proc.returncode != 0:
        report["checks"]["ffprobe"] = {"ok": False, "error": proc.stderr.strip()[:300]}
        return report
    streams = json.loads(proc.stdout or "{}").get("streams", [])
    if not streams:
        report["checks"]["ffprobe"] = {"ok": False, "error": "no video stream"}
        return report
    s = streams[0]
    n = int(s.get("nb_read_frames", 0) or 0)
    report.update({"codec": s.get("codec_name"), "size": [s.get("width"), s.get("height")], "frames": n})
    report["checks"]["ffprobe"] = {"ok": n > 0}
    if frames:
        report["checks"]["frame_count"] = {"ok": n == frames, "expected": frames}
    return report


def _all_ok(report):
    return all(c.get("ok") for c in report["checks"].values())


def main(argv=None):
    p = argparse.ArgumentParser(description="Verify pixel art PNG and/or MP4/GIF outputs.")
    p.add_argument("image", nargs="?")
    p.add_argument("--block", type=int)
    p.add_argument("--palette", help=f"named palette (case-sensitive): {', '.join(sorted(PALETTES))}")
    p.add_argument("--max-colors", type=int)
    p.add_argument("--video")
    p.add_argument("--frames", type=int, help="expected video frame count (fps * duration)")
    args = p.parse_args(argv)
    if not args.image and not args.video:
        p.error("give an image, --video, or both")
    if args.palette and args.palette not in PALETTES:
        p.error(f"unknown palette {args.palette!r}")

    reports = []
    try:
        if args.image:
            reports.append(check_image(args.image, args.block, args.palette, args.max_colors))
        if args.video:
            reports.append(check_video(args.video, args.frames))
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    ok = all(_all_ok(r) for r in reports)
    print(json.dumps({"ok": ok, "reports": reports}, indent=1))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
