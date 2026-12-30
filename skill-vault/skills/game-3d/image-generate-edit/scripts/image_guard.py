#!/usr/bin/env python3
"""image_guard.py - deterministic checks for generated and edited images.

Subcommands:
  edit    reject an edit that changed pixels outside the allowed box(es)
  paste   copy only the allowed box(es) from an edit onto the accepted version
  final   exact size or aspect ratio, format, byte budget, numeric safe margins
          for critical boxes, reserved regions that must stay clear, alpha
  alpha   transparency sanity check after background removal (alpha present,
          enough transparent pixels, little key-color spill left on the subject)

Boxes use inclusive pixel coordinates: 'label:x1,y1,x2,y2'.
Exit code 0 = PASS, 1 = FAIL, 2 = usage error. Each failure prints one 'FAIL ...'
line; --json prints one JSON object instead.

Requires Pillow (python3 -m pip install pillow).

Examples:
  python3 image_guard.py edit --before hero-v001.png --after hero-v002.png \
      --allowed-box 'sky:0,0,1535,420'
  python3 image_guard.py paste --base hero-v001.png --patch hero-v002.png \
      --allowed-box 'sky:0,0,1535,420' --feather 4 --out hero-v003.png
  python3 image_guard.py final --image og.png --expected-width 1200 --expected-height 630 \
      --safe-box 'headline:96,80,1104,300' --min-margin-x 48 --min-margin-y 40
  python3 image_guard.py alpha --image sprite.png --key-color '#00ff00'

Generalized from the thumbnail edit/final guards in ericosiu/ai-marketing-skills (MIT).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

try:
    from PIL import Image, ImageChops, ImageDraw, ImageFilter
except ImportError:  # pragma: no cover - environment dependent
    print("FAIL Pillow is required: python3 -m pip install pillow", file=sys.stderr)
    sys.exit(2)

DEFAULT_FORMATS = ("PNG", "JPEG", "WEBP")


@dataclass(frozen=True)
class Box:
    label: str
    x1: int
    y1: int
    x2: int
    y2: int

    @property
    def width(self) -> int:
        return self.x2 - self.x1 + 1

    @property
    def height(self) -> int:
        return self.y2 - self.y1 + 1

    def intersects(self, other: "Box") -> bool:
        return not (
            self.x2 < other.x1 or self.x1 > other.x2 or self.y2 < other.y1 or self.y1 > other.y2
        )

    def __str__(self) -> str:
        return f"{self.label}:{self.x1},{self.y1},{self.x2},{self.y2}"


def parse_box(value: str) -> Box:
    try:
        label, coords = value.rsplit(":", 1)
        x1, y1, x2, y2 = (int(p) for p in coords.split(","))
    except (ValueError, TypeError) as exc:
        raise argparse.ArgumentTypeError("box must be label:x1,y1,x2,y2") from exc
    if not label:
        raise argparse.ArgumentTypeError("box label must not be empty")
    return Box(label, x1, y1, x2, y2)


def parse_color(value: str) -> Tuple[int, int, int]:
    m = re.fullmatch(r"#?([0-9a-fA-F]{6})", value.strip())
    if not m:
        raise argparse.ArgumentTypeError("color must be hex RGB like #00ff00")
    h = m.group(1)
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def parse_ratio(value: str) -> float:
    m = re.fullmatch(r"(\d+(?:\.\d+)?)[:x/](\d+(?:\.\d+)?)", value.strip())
    if not m or float(m.group(2)) == 0:
        raise argparse.ArgumentTypeError("ratio must look like 16:9")
    return float(m.group(1)) / float(m.group(2))


def box_errors(box: Box, width: int, height: int) -> List[str]:
    errors = []
    if box.x2 < box.x1 or box.y2 < box.y1:
        errors.append(f"{box.label} box has inverted coordinates: {box}")
    if box.x1 < 0 or box.y1 < 0 or box.x2 >= width or box.y2 >= height:
        errors.append(f"{box.label} box leaves the {width}x{height} canvas: {box}")
    return errors


def open_image(path: Path, formats: Sequence[str] = DEFAULT_FORMATS):
    """Return (PIL image loaded into memory, format) or raise ValueError."""
    if not path.is_file():
        raise ValueError(f"image does not exist: {path}")
    try:
        with Image.open(path, formats=list(formats)) as im:
            fmt = im.format
            im.load()
            return im.copy(), fmt
    except (OSError, Image.DecompressionBombError) as exc:
        raise ValueError(
            f"unsupported or invalid image {path}: {exc}. Allowed formats: {', '.join(formats)}"
        ) from exc


def allowed_mask(size: Tuple[int, int], boxes: Sequence[Box]):
    mask = Image.new("L", size, 0)
    draw = ImageDraw.Draw(mask)
    for b in boxes:
        draw.rectangle((b.x1, b.y1, b.x2, b.y2), fill=255)
    return mask


# --------------------------------------------------------------------- edit

def check_edit(
    before_path: Path,
    after_path: Path,
    boxes: Sequence[Box],
    pixel_threshold: int = 8,
    max_outside_change: float = 0.001,
) -> Tuple[List[str], dict]:
    info: dict = {}
    if not 0 <= pixel_threshold <= 255:
        return ["pixel threshold must be between 0 and 255"], info
    if not 0 <= max_outside_change <= 1:
        return ["maximum outside change must be between 0 and 1"], info
    if not boxes:
        return ["at least one --allowed-box is required"], info
    try:
        before, _ = open_image(before_path)
        after, _ = open_image(after_path)
    except ValueError as exc:
        return [str(exc)], info
    before, after = before.convert("RGBA"), after.convert("RGBA")
    if before.size != after.size:
        return [f"edit changed canvas size: {before.size} -> {after.size}"], info
    width, height = before.size
    errors: List[str] = []
    for b in boxes:
        errors.extend(box_errors(b, width, height))
    if errors:
        return errors, info

    diff = ImageChops.difference(before, after)
    changed = None
    for channel in diff.split():
        m = channel.point(lambda v: 255 if v > pixel_threshold else 0)
        changed = m if changed is None else ImageChops.lighter(changed, m)
    allowed = allowed_mask(before.size, boxes)
    outside_changed = ImageChops.subtract(changed, allowed)
    changed_pixels = outside_changed.histogram()[255]
    outside_area = width * height - allowed.histogram()[255]
    fraction = changed_pixels / max(1, outside_area)
    info = {
        "changed_outside_pixels": changed_pixels,
        "outside_area": outside_area,
        "changed_outside_fraction": round(fraction, 8),
        "max_outside_change": max_outside_change,
    }
    if fraction > max_outside_change:
        bbox = outside_changed.getbbox()
        where = f"; drift bbox {bbox}" if bbox else ""
        errors.append(
            f"edit changed {changed_pixels} pixels outside the allowed box(es) "
            f"({fraction:.4%}); maximum is {max_outside_change:.4%}{where}"
        )
    return errors, info


# -------------------------------------------------------------------- paste

def paste_allowed(
    base_path: Path, patch_path: Path, boxes: Sequence[Box], out: Path, feather: float, force: bool
) -> List[str]:
    if out.exists() and not force:
        return [f"output exists: {out} (use --force to overwrite)"]
    if out.resolve() in (base_path.resolve(), patch_path.resolve()):
        return ["output must be a new file, not one of the inputs"]
    try:
        base, _ = open_image(base_path)
        patch, _ = open_image(patch_path)
    except ValueError as exc:
        return [str(exc)]
    if base.size != patch.size:
        return [f"canvas sizes differ: {base.size} vs {patch.size}"]
    errors = []
    for b in boxes:
        errors.extend(box_errors(b, *base.size))
    if errors:
        return errors
    mode = "RGBA" if "A" in base.getbands() or "A" in patch.getbands() else "RGB"
    base, patch = base.convert(mode), patch.convert(mode)
    mask = allowed_mask(base.size, boxes)
    if feather > 0:
        mask = mask.filter(ImageFilter.GaussianBlur(feather))
        # keep everything outside the boxes byte-identical to the base
        mask = ImageChops.multiply(mask, allowed_mask(base.size, boxes))
    result = Image.composite(patch, base, mask)
    out.parent.mkdir(parents=True, exist_ok=True)
    result.save(out)
    return []


# -------------------------------------------------------------------- final

def check_final(
    image_path: Path,
    expected_size: Optional[Tuple[int, int]],
    expected_ratio: Optional[float],
    ratio_tolerance: float,
    safe_boxes: Sequence[Box],
    min_margin_x: int,
    min_margin_y: int,
    reserved: Sequence[Box],
    require_alpha: bool,
    max_bytes: Optional[int],
    formats: Sequence[str],
) -> Tuple[List[str], dict]:
    info: dict = {}
    try:
        image, fmt = open_image(image_path, formats)
    except ValueError as exc:
        return [str(exc)], info
    width, height = image.size
    info = {"width": width, "height": height, "format": fmt, "mode": image.mode,
            "bytes": image_path.stat().st_size}
    errors: List[str] = []
    if expected_size and (width, height) != expected_size:
        errors.append(f"unexpected dimensions {width}x{height}; expected {expected_size[0]}x{expected_size[1]}")
    if expected_ratio:
        actual = width / height
        if abs(actual - expected_ratio) / expected_ratio > ratio_tolerance:
            errors.append(f"aspect ratio {actual:.4f} differs from expected {expected_ratio:.4f}")
    if max_bytes is not None and info["bytes"] > max_bytes:
        errors.append(f"file is {info['bytes']} bytes; budget is {max_bytes}")
    if min_margin_x < 0 or min_margin_y < 0:
        errors.append("safe margins must be non-negative")
    if require_alpha:
        if "A" not in image.getbands():
            errors.append(f"image has no alpha channel (mode {image.mode})")
        elif image.getchannel("A").getextrema()[0] == 255:
            errors.append("alpha channel is fully opaque; nothing is transparent")
    for r in reserved:
        errors.extend(box_errors(r, width, height))
    for b in safe_boxes:
        be = box_errors(b, width, height)
        errors.extend(be)
        if be:
            continue
        mx = min(b.x1, width - 1 - b.x2)
        my = min(b.y1, height - 1 - b.y2)
        if mx < min_margin_x:
            errors.append(f"{b.label} horizontal margin is {mx}px; requires {min_margin_x}px")
        if my < min_margin_y:
            errors.append(f"{b.label} vertical margin is {my}px; requires {min_margin_y}px")
        for r in reserved:
            if b.intersects(r):
                errors.append(f"{b.label} intersects reserved region {r.label}")
    return errors, info


# -------------------------------------------------------------------- alpha

def check_alpha(
    image_path: Path, key: Optional[Tuple[int, int, int]], min_transparent: float, max_spill: float
) -> Tuple[List[str], dict]:
    info: dict = {}
    try:
        image, fmt = open_image(image_path, ("PNG", "WEBP"))
    except ValueError as exc:
        return [str(exc) + " (alpha output must be PNG or WebP)"], info
    if "A" not in image.getbands():
        return [f"image has no alpha channel (mode {image.mode})"], {"format": fmt}
    rgba = image.convert("RGBA")
    width, height = rgba.size
    total = width * height
    alpha_hist = rgba.getchannel("A").histogram()
    transparent = alpha_hist[0]
    partial = total - transparent - alpha_hist[255]
    info = {
        "format": fmt,
        "transparent_fraction": round(transparent / total, 6),
        "partial_fraction": round(partial / total, 6),
    }
    errors: List[str] = []
    if transparent / total < min_transparent:
        errors.append(
            f"only {transparent / total:.2%} of pixels are transparent; expected at least {min_transparent:.2%}"
        )
    corners = [(0, 0), (width - 1, 0), (0, height - 1), (width - 1, height - 1)]
    opaque_corners = sum(1 for c in corners if rgba.getpixel(c)[3] == 255)
    info["opaque_corners"] = opaque_corners
    if opaque_corners == 4:
        errors.append("all four corners are opaque; background was probably not removed")
    if key is not None:
        dominant = [i for i, v in enumerate(key) if v >= max(key) - 16 and v >= 128]
        others = [i for i in range(3) if i not in dominant]
        bands = rgba.split()
        visible_mask = bands[3].point(lambda v: 255 if v > 0 else 0)
        visible = visible_mask.histogram()[255]
        spill = 0
        if dominant and others:
            key_strength = bands[dominant[0]]
            for i in dominant[1:]:
                key_strength = ImageChops.darker(key_strength, bands[i])
            other_max = bands[others[0]]
            for i in others[1:]:
                other_max = ImageChops.lighter(other_max, bands[i])
            dominance = ImageChops.subtract(key_strength, other_max)
            spill_mask = ImageChops.multiply(dominance.point(lambda v: 255 if v >= 48 else 0), visible_mask)
            spill = spill_mask.histogram()[255]
        frac = spill / max(1, visible)
        info["key_spill_fraction"] = round(frac, 6)
        if frac > max_spill:
            errors.append(
                f"{frac:.2%} of visible pixels are still key-colored; maximum is {max_spill:.2%} "
                "(re-run removal with --despill/--edge-contract or regenerate with a different key)"
            )
    return errors, info


# ---------------------------------------------------------------------- cli

def report(errors: List[str], info: dict, as_json: bool) -> int:
    if as_json:
        print(json.dumps({"pass": not errors, "errors": errors, "info": info}, sort_keys=True))
    elif errors:
        for e in errors:
            print(f"FAIL {e}")
    else:
        extra = " ".join(f"{k}={v}" for k, v in sorted(info.items()))
        print(f"PASS {extra}".rstrip())
    return 1 if errors else 0


def parse_size(value: str) -> Tuple[int, int]:
    m = re.fullmatch(r"(\d+)x(\d+)", value.strip())
    if not m:
        raise argparse.ArgumentTypeError("size must look like 1200x630")
    return int(m.group(1)), int(m.group(2))


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Deterministic checks for generated and edited images.")
    sub = p.add_subparsers(dest="command", required=True)

    e = sub.add_parser("edit", help="reject drift outside the allowed edit box(es)")
    e.add_argument("--before", type=Path, required=True, help="last accepted version")
    e.add_argument("--after", type=Path, required=True, help="provisional edited version")
    e.add_argument("--allowed-box", type=parse_box, action="append", default=[], required=True)
    e.add_argument("--pixel-threshold", type=int, default=8,
                   help="per-channel difference that counts as a change (0-255, default 8)")
    e.add_argument("--max-outside-change", type=float, default=0.001,
                   help="max fraction of outside pixels allowed to change (default 0.001 = 0.1%%)")
    e.add_argument("--json", action="store_true")

    s = sub.add_parser("paste", help="paste only the allowed box(es) from an edit onto the base")
    s.add_argument("--base", type=Path, required=True)
    s.add_argument("--patch", type=Path, required=True)
    s.add_argument("--allowed-box", type=parse_box, action="append", default=[], required=True)
    s.add_argument("--feather", type=float, default=0.0, help="inner feather radius in px")
    s.add_argument("--out", type=Path, required=True)
    s.add_argument("--force", action="store_true")

    f = sub.add_parser("final", help="size, ratio, format, bytes, safe margins, reserved regions, alpha")
    f.add_argument("--image", type=Path, required=True)
    f.add_argument("--expected-size", type=parse_size)
    f.add_argument("--expected-width", type=int)
    f.add_argument("--expected-height", type=int)
    f.add_argument("--expected-ratio", type=parse_ratio)
    f.add_argument("--ratio-tolerance", type=float, default=0.01)
    f.add_argument("--safe-box", type=parse_box, action="append", default=[],
                   help="critical element box (logo, headline, product) that needs margins")
    f.add_argument("--min-margin-x", type=int, default=0)
    f.add_argument("--min-margin-y", type=int, default=0)
    f.add_argument("--reserved-box", type=parse_box, action="append", default=[],
                   help="region critical boxes must not touch (player badge, avatar overlap)")
    f.add_argument("--require-alpha", action="store_true")
    f.add_argument("--max-bytes", type=int)
    f.add_argument("--formats", default="PNG,JPEG,WEBP")
    f.add_argument("--json", action="store_true")

    a = sub.add_parser("alpha", help="transparency sanity check")
    a.add_argument("--image", type=Path, required=True)
    a.add_argument("--key-color", type=parse_color, help="chroma key used, to measure leftover spill")
    a.add_argument("--min-transparent", type=float, default=0.05)
    a.add_argument("--max-spill", type=float, default=0.01)
    a.add_argument("--json", action="store_true")
    return p


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "edit":
        errors, info = check_edit(args.before, args.after, args.allowed_box,
                                  args.pixel_threshold, args.max_outside_change)
        return report(errors, info, args.json)
    if args.command == "paste":
        errors = paste_allowed(args.base, args.patch, args.allowed_box, args.out, args.feather, args.force)
        return report(errors, {"out": str(args.out)} if not errors else {}, False)
    if args.command == "final":
        size = args.expected_size
        if size is None and (args.expected_width or args.expected_height):
            if not (args.expected_width and args.expected_height):
                print("FAIL give both --expected-width and --expected-height")
                return 2
            size = (args.expected_width, args.expected_height)
        formats = tuple(x.strip().upper() for x in args.formats.split(",") if x.strip())
        errors, info = check_final(args.image, size, args.expected_ratio, args.ratio_tolerance,
                                   args.safe_box, args.min_margin_x, args.min_margin_y,
                                   args.reserved_box, args.require_alpha, args.max_bytes, formats)
        return report(errors, info, args.json)
    errors, info = check_alpha(args.image, args.key_color, args.min_transparent, args.max_spill)
    return report(errors, info, args.json)


if __name__ == "__main__":
    sys.exit(main())
