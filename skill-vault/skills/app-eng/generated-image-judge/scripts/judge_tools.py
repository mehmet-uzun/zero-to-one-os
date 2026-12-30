#!/usr/bin/env python3
"""judge_tools.py - read-only helpers for judging generated images.

Inputs are never modified; every output is a new file (existing outputs are
refused unless --force). Requires Pillow (python3 -m pip install pillow).

Subcommands:
  info        JSON facts: size, ratio, format, mode, alpha, transparent share, bytes
  compare     labeled side-by-side composite of 2-4 images at equal height
              (for image readers that accept one image per call)
  preview     downscaled copies at display sizes (feed thumbnail, 32x32 mark test)
  mask        cover text boxes with a neutral fill for the copy-off test
  silhouette  black-on-white silhouette against the sampled background color
  cvd         approximate color-vision-deficiency or grayscale simulation

Examples:
  python3 judge_tools.py info --image render.png
  python3 judge_tools.py compare --image concept.png:CONCEPT --image round-3.png:RENDER --out /tmp/j/compare-3.png
  python3 judge_tools.py preview --image thumb.png --size 320x180 --size 32x32 --out-dir /tmp/j
  python3 judge_tools.py mask --image thumb.png --box 'headline:60,40,700,220' --out /tmp/j/copy-off.png
  python3 judge_tools.py silhouette --image mark.png --out /tmp/j/mark-silhouette.png
  python3 judge_tools.py cvd --image chart.png --type deuteranopia --out /tmp/j/chart-deutan.png
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path
from statistics import median
from typing import List, Optional, Sequence, Tuple

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:  # pragma: no cover
    print("FAIL Pillow is required: python3 -m pip install pillow", file=sys.stderr)
    sys.exit(2)

FORMATS = ["PNG", "JPEG", "WEBP", "GIF"]

# Machado, Oliveira & Fernandes (2009), severity 1.0, applied in linear RGB.
CVD = {
    "protanopia": ((0.152286, 1.052583, -0.204868),
                   (0.114503, 0.786281, 0.099216),
                   (-0.003882, -0.048116, 1.051998)),
    "deuteranopia": ((0.367322, 0.860646, -0.227968),
                     (0.280085, 0.672501, 0.047413),
                     (-0.011820, 0.042940, 0.968881)),
    "tritanopia": ((1.255528, -0.076749, -0.178779),
                   (-0.078411, 0.930809, 0.147602),
                   (0.004733, 0.691367, 0.303900)),
}


def fail(msg: str, code: int = 1) -> int:
    print(f"FAIL {msg}")
    return code


def load(path: Path) -> Image.Image:
    if not path.is_file():
        raise ValueError(f"image not found: {path}")
    try:
        with Image.open(path, formats=FORMATS) as im:
            im.load()
            out = im.copy()
            out.format = im.format
            return out
    except (OSError, Image.DecompressionBombError) as exc:
        raise ValueError(f"cannot read {path}: {exc}") from exc


def check_out(out: Path, inputs: Sequence[Path], force: bool) -> Optional[str]:
    if any(out.resolve() == p.resolve() for p in inputs):
        return "output must not overwrite an input image"
    if out.exists() and not force:
        return f"output exists: {out} (use --force)"
    out.parent.mkdir(parents=True, exist_ok=True)
    return None


def font(size: int = 18):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:  # older Pillow
        return ImageFont.load_default()


def flatten(im: Image.Image, bg=(255, 255, 255)) -> Image.Image:
    if "A" in im.getbands():
        base = Image.new("RGB", im.size, bg)
        base.paste(im.convert("RGBA"), mask=im.convert("RGBA").getchannel("A"))
        return base
    return im.convert("RGB")


def border_color(im: Image.Image) -> Tuple[int, int, int]:
    rgb = im.convert("RGB")
    w, h = rgb.size
    px = rgb.load()
    step = max(1, min(w, h) // 200)
    samples = [px[x, 0] for x in range(0, w, step)] + [px[x, h - 1] for x in range(0, w, step)]
    samples += [px[0, y] for y in range(0, h, step)] + [px[w - 1, y] for y in range(0, h, step)]
    return tuple(int(median(s[i] for s in samples)) for i in range(3))


def parse_box(value: str):
    m = re.fullmatch(r"(.+):(-?\d+),(-?\d+),(-?\d+),(-?\d+)", value.strip())
    if not m:
        raise argparse.ArgumentTypeError("box must be label:x1,y1,x2,y2")
    return m.group(1), tuple(int(m.group(i)) for i in range(2, 6))


def parse_size(value: str) -> Tuple[int, int]:
    m = re.fullmatch(r"(\d+)x(\d+)", value.strip())
    if not m or int(m.group(1)) < 1 or int(m.group(2)) < 1:
        raise argparse.ArgumentTypeError("size must look like 320x180")
    return int(m.group(1)), int(m.group(2))


# ---------------------------------------------------------------- commands

def cmd_info(args) -> int:
    im = load(args.image)
    w, h = im.size
    g = math.gcd(w, h)
    info = {"path": args.image.name, "width": w, "height": h, "ratio": f"{w // g}:{h // g}",
            "format": im.format, "mode": im.mode, "bytes": args.image.stat().st_size,
            "has_alpha": "A" in im.getbands()}
    if info["has_alpha"]:
        hist = im.convert("RGBA").getchannel("A").histogram()
        info["transparent_fraction"] = round(hist[0] / (w * h), 6)
    print(json.dumps(info, sort_keys=True))
    return 0


def cmd_compare(args) -> int:
    specs = []
    for raw in args.image:
        path_str, sep, label = raw.rpartition(":")
        if not sep or not path_str or "/" in label or "\\" in label:
            path_str, label = raw, Path(raw).stem.upper()
        specs.append((Path(path_str), label))
    if not 2 <= len(specs) <= 4:
        return fail("give 2 to 4 --image entries")
    err = check_out(args.out, [p for p, _ in specs], args.force)
    if err:
        return fail(err)
    imgs = [flatten(load(p)) for p, _ in specs]
    target_h = args.height or min(i.height for i in imgs)
    scaled = [i.resize((max(1, round(i.width * target_h / i.height)), target_h), Image.LANCZOS) for i in imgs]
    strip, gap = 34, 12
    total_w = sum(i.width for i in scaled) + gap * (len(scaled) - 1)
    sheet = Image.new("RGB", (total_w, target_h + strip), (255, 255, 255))
    draw = ImageDraw.Draw(sheet)
    x = 0
    f = font(20)
    for im, (_, label) in zip(scaled, specs):
        sheet.paste(im, (x, strip))
        draw.text((x + 8, 7), label, fill=(0, 0, 0), font=f)
        x += im.width + gap
    sheet.save(args.out)
    print(json.dumps({"out": str(args.out), "width": sheet.width, "height": sheet.height}))
    return 0


def cmd_preview(args) -> int:
    im = load(args.image)
    outs = []
    for w, h in args.size:
        out = args.out_dir / f"{args.image.stem}-{w}x{h}.png"
        err = check_out(out, [args.image], args.force)
        if err:
            return fail(err)
        copy = flatten(im) if args.flatten else im.convert("RGBA")
        copy.thumbnail((w, h), Image.LANCZOS)
        copy.save(out)
        outs.append({"out": str(out), "width": copy.width, "height": copy.height})
    print(json.dumps(outs))
    return 0


def cmd_mask(args) -> int:
    err = check_out(args.out, [args.image], args.force)
    if err:
        return fail(err)
    im = flatten(load(args.image))
    w, h = im.size
    draw = ImageDraw.Draw(im)
    px = im.load()
    for label, (x1, y1, x2, y2) in args.box:
        if not (0 <= x1 <= x2 < w and 0 <= y1 <= y2 < h):
            return fail(f"box {label} leaves the {w}x{h} canvas")
        if args.fill:
            m = re.fullmatch(r"#?([0-9a-fA-F]{6})", args.fill)
            if not m:
                return fail("--fill must be hex like #808080")
            color = tuple(int(m.group(1)[i:i + 2], 16) for i in (0, 2, 4))
        else:
            ring = [px[x, y1] for x in range(x1, x2 + 1)] + [px[x, y2] for x in range(x1, x2 + 1)]
            ring += [px[x1, y] for y in range(y1, y2 + 1)] + [px[x2, y] for y in range(y1, y2 + 1)]
            color = tuple(int(median(c[i] for c in ring)) for i in range(3))
        draw.rectangle((x1, y1, x2, y2), fill=color)
    im.save(args.out)
    print(json.dumps({"out": str(args.out), "masked": [b[0] for b in args.box]}))
    return 0


def cmd_silhouette(args) -> int:
    err = check_out(args.out, [args.image], args.force)
    if err:
        return fail(err)
    src = load(args.image)
    rgba = src.convert("RGBA")
    has_alpha = "A" in src.getbands() and rgba.getchannel("A").getextrema()[0] < 255
    bg = border_color(src)
    out = Image.new("L", rgba.size, 255)
    opx, ipx = out.load(), rgba.load()
    w, h = rgba.size
    subject = 0
    for y in range(h):
        for x in range(w):
            r, g, b, a = ipx[x, y]
            if has_alpha:
                is_subject = a >= 128
            else:
                is_subject = max(abs(r - bg[0]), abs(g - bg[1]), abs(b - bg[2])) > args.threshold
            if is_subject:
                opx[x, y] = 0
                subject += 1
    out.save(args.out)
    print(json.dumps({"out": str(args.out), "background": "#%02x%02x%02x" % bg,
                      "subject_fraction": round(subject / (w * h), 4), "used_alpha": has_alpha}))
    return 0


def _lin(c: float) -> float:
    c /= 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _enc(c: float) -> int:
    c = min(1.0, max(0.0, c))
    v = 12.92 * c if c <= 0.0031308 else 1.055 * (c ** (1 / 2.4)) - 0.055
    return int(round(v * 255))


def cmd_cvd(args) -> int:
    err = check_out(args.out, [args.image], args.force)
    if err:
        return fail(err)
    im = flatten(load(args.image))
    if max(im.size) > args.max_side:
        im.thumbnail((args.max_side, args.max_side), Image.LANCZOS)
    if args.type == "grayscale":
        im.convert("L").save(args.out)
    else:
        m = CVD[args.type]
        lut = [_lin(v) for v in range(256)]
        out = Image.new("RGB", im.size)
        data = []
        pixels = im.get_flattened_data() if hasattr(im, "get_flattened_data") else im.getdata()
        for r, g, b in pixels:
            lr, lg, lb = lut[r], lut[g], lut[b]
            data.append(tuple(_enc(row[0] * lr + row[1] * lg + row[2] * lb) for row in m))
        out.putdata(data)
        out.save(args.out)
    print(json.dumps({"out": str(args.out), "type": args.type, "approximate": True}))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Read-only helpers for judging generated images.")
    sub = p.add_subparsers(dest="command", required=True)

    s = sub.add_parser("info")
    s.add_argument("--image", type=Path, required=True)

    s = sub.add_parser("compare")
    s.add_argument("--image", action="append", required=True, help="path[:LABEL], 2-4 times")
    s.add_argument("--height", type=int, help="common height (default: smallest input)")
    s.add_argument("--out", type=Path, required=True)
    s.add_argument("--force", action="store_true")

    s = sub.add_parser("preview")
    s.add_argument("--image", type=Path, required=True)
    s.add_argument("--size", type=parse_size, action="append", required=True)
    s.add_argument("--out-dir", type=Path, required=True)
    s.add_argument("--flatten", action="store_true", help="flatten alpha onto white")
    s.add_argument("--force", action="store_true")

    s = sub.add_parser("mask")
    s.add_argument("--image", type=Path, required=True)
    s.add_argument("--box", type=parse_box, action="append", required=True)
    s.add_argument("--fill", help="hex fill; default is the median color of the box border")
    s.add_argument("--out", type=Path, required=True)
    s.add_argument("--force", action="store_true")

    s = sub.add_parser("silhouette")
    s.add_argument("--image", type=Path, required=True)
    s.add_argument("--threshold", type=int, default=40, help="channel distance from background")
    s.add_argument("--out", type=Path, required=True)
    s.add_argument("--force", action="store_true")

    s = sub.add_parser("cvd")
    s.add_argument("--image", type=Path, required=True)
    s.add_argument("--type", choices=sorted(CVD) + ["grayscale"], required=True)
    s.add_argument("--max-side", type=int, default=1024, help="downscale first for speed")
    s.add_argument("--out", type=Path, required=True)
    s.add_argument("--force", action="store_true")
    return p


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    handler = {"info": cmd_info, "compare": cmd_compare, "preview": cmd_preview, "mask": cmd_mask,
               "silhouette": cmd_silhouette, "cvd": cmd_cvd}[args.command]
    try:
        return handler(args)
    except ValueError as exc:
        return fail(str(exc))


if __name__ == "__main__":
    sys.exit(main())
