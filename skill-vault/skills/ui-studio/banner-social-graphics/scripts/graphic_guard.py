#!/usr/bin/env python3
"""graphic_guard.py — deterministic checks for platform graphics.

Subcommands:
  final     exact pixel size + numeric safe margins for critical boxes
            (logo, headline, CTA, product mark) + optional reserved corner
            (e.g. a video timestamp overlay). Needs Pillow.
  contrast  WCAG contrast ratio between text and background colors.
            Standard library only.
  profile   validate a video-thumbnail channel profile (required fields,
            sections, approved reference files exist). Standard library only.

Exit code 0 = PASS, 1 = FAIL. Every failure is printed as one `FAIL ...` line.

Examples:
  python3 graphic_guard.py final --image hero.png --expected-width 1200 --expected-height 630 \\
      --safe-box 'headline:120,90,1080,300' --safe-box 'cta:860,470,1080,540'
  python3 graphic_guard.py final --image thumb.png --preset video-thumbnail \\
      --safe-box 'product-mark:900,200,1150,600'
  python3 graphic_guard.py contrast --fg '#FFFFFF' --bg '#1E1E1E' --bg '#6B7280'
  python3 graphic_guard.py profile --profile channel-profile.md
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Sequence, Tuple

SUPPORTED_IMAGE_FORMATS = ("PNG", "JPEG", "WEBP")

# Presets: (width, height, min horizontal margin, min vertical margin, reserved corner w, h)
PRESETS = {
    # 16:9 video thumbnail: marks >= 64 px from left/right, >= 36 px from top/bottom,
    # lower-right 154x72 kept clear for the player's duration badge.
    "video-thumbnail": (1280, 720, 64, 36, 154, 72),
}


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
        return not (self.x2 < other.x1 or self.x1 > other.x2 or self.y2 < other.y1 or self.y1 > other.y2)


def parse_box(value: str) -> Box:
    try:
        label, coordinates = value.split(":", 1)
        x1, y1, x2, y2 = (int(part) for part in coordinates.split(","))
    except (ValueError, TypeError) as exc:
        raise argparse.ArgumentTypeError("box must use label:x1,y1,x2,y2") from exc
    return Box(label=label, x1=x1, y1=y1, x2=x2, y2=y2)


# ---------------------------------------------------------------------------
# final
# ---------------------------------------------------------------------------

def _box_errors(box: Box, width: int, height: int) -> List[str]:
    errors: List[str] = []
    if box.x1 < 0 or box.y1 < 0 or box.x2 >= width or box.y2 >= height:
        errors.append(f"{box.label} box leaves the canvas: {box}")
    if box.x2 < box.x1 or box.y2 < box.y1:
        errors.append(f"{box.label} box has inverted coordinates: {box}")
    return errors


def default_margins(width: int, height: int, safe_fraction: float) -> Tuple[int, int]:
    """Margins that keep boxes inside the central `safe_fraction` of the canvas."""
    side = (1.0 - safe_fraction) / 2.0
    return int(round(width * side)), int(round(height * side))


def validate_final(
    image_path: Path,
    expected_size: Tuple[int, int],
    safe_boxes: Sequence[Box],
    min_horizontal_margin: int,
    min_vertical_margin: int,
    reserved_corner: Tuple[int, int] = (0, 0),
    scale: int = 1,
) -> List[str]:
    """Check size and margins. Box coordinates are in design pixels; `scale`
    is the export device-scale factor (2 for a 2x export)."""
    try:
        from PIL import Image
    except ImportError:
        return ["Pillow is required for `final` (python3 -m pip install Pillow)"]

    errors: List[str] = []
    if not image_path.is_file():
        return [f"Image does not exist: {image_path}"]
    try:
        with Image.open(image_path, formats=SUPPORTED_IMAGE_FORMATS) as image:
            actual = image.size
    except (OSError, Image.DecompressionBombError) as exc:
        return [f"Unsupported or invalid image {image_path}: {exc}. Use PNG, JPEG, or WebP."]

    if scale < 1:
        return ["Scale must be >= 1"]
    width, height = expected_size
    if actual != (width * scale, height * scale):
        errors.append(f"Unexpected dimensions for {image_path.name}: {actual} != {(width * scale, height * scale)}")
    if min_horizontal_margin < 0 or min_vertical_margin < 0:
        errors.append("Safe margins must be non-negative")

    corner_w, corner_h = reserved_corner
    if corner_w < 0 or corner_h < 0:
        errors.append("Reserved-corner dimensions must be non-negative")
    elif corner_w > width or corner_h > height:
        errors.append("Reserved corner must fit inside the canvas")
    if errors:
        return errors

    corner = Box("reserved corner", width - corner_w, height - corner_h, width - 1, height - 1) if corner_w and corner_h else None

    for box in safe_boxes:
        box_errors = _box_errors(box, width, height)
        errors.extend(box_errors)
        if box_errors:
            continue
        horizontal = min(box.x1, width - 1 - box.x2)
        vertical = min(box.y1, height - 1 - box.y2)
        if horizontal < min_horizontal_margin:
            errors.append(f"{box.label} horizontal safe margin is {horizontal}px; requires {min_horizontal_margin}px")
        if vertical < min_vertical_margin:
            errors.append(f"{box.label} vertical safe margin is {vertical}px; requires {min_vertical_margin}px")
        if corner and box.intersects(corner):
            errors.append(f"{box.label} intersects the reserved corner ({corner_w}x{corner_h} bottom-right)")
    return errors


# ---------------------------------------------------------------------------
# contrast
# ---------------------------------------------------------------------------

def parse_hex(color: str) -> Tuple[int, int, int]:
    value = color.strip().lstrip("#")
    if len(value) == 3:
        value = "".join(ch * 2 for ch in value)
    if not re.fullmatch(r"[0-9a-fA-F]{6}", value):
        raise ValueError(f"not a hex color: {color!r}")
    return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)


def relative_luminance(rgb: Tuple[int, int, int]) -> float:
    def channel(c: int) -> float:
        s = c / 255.0
        return s / 12.92 if s <= 0.04045 else ((s + 0.055) / 1.055) ** 2.4

    r, g, b = (channel(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(fg: str, bg: str) -> float:
    l1, l2 = relative_luminance(parse_hex(fg)), relative_luminance(parse_hex(bg))
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def validate_contrast(fg: str, backgrounds: Sequence[str], minimum: float) -> Tuple[List[str], List[str]]:
    """Returns (report lines, errors). With several backgrounds (text over an image
    or gradient: sample its lightest and darkest areas) the worst one decides."""
    lines: List[str] = []
    errors: List[str] = []
    for bg in backgrounds:
        try:
            ratio = contrast_ratio(fg, bg)
        except ValueError as exc:
            errors.append(str(exc))
            continue
        lines.append(f"{fg} on {bg}: {ratio:.2f}:1")
        if ratio < minimum:
            errors.append(f"{fg} on {bg} is {ratio:.2f}:1; requires {minimum}:1")
    return lines, errors


# ---------------------------------------------------------------------------
# profile
# ---------------------------------------------------------------------------

def _field_value(text: str, field: str) -> str | None:
    match = re.search(rf"(?mi)^\s*-?\s*{re.escape(field)}\s*:\s*(.+?)\s*$", text)
    return match.group(1).strip() if match else None


def _reference_paths(text: str, field: str, profile_dir: Path) -> List[Path]:
    value = _field_value(text, field)
    if not value:
        return []
    raw = re.findall(r"`([^`]+)`", value) or [part.strip() for part in value.split(",") if part.strip()]
    return [p if p.is_absolute() else (profile_dir / p).resolve() for p in map(Path, raw)]


def validate_profile(profile: Path) -> List[str]:
    if not profile.is_file():
        return [f"Profile does not exist: {profile}"]
    text = profile.read_text(encoding="utf-8")
    errors: List[str] = []
    for field in ("Channel URL", "Profile version", "Reviewed at", "Evidence", "Output root"):
        if not _field_value(text, field):
            errors.append(f"Missing required profile field: {field}")
    for heading in ("Core formula", "Identity rules", "Production boundaries", "Refresh gate"):
        if not re.search(rf"(?mi)^##\s+{re.escape(heading)}\s*$", text):
            errors.append(f"Missing required profile section: {heading}")
    for field, label in (("Approved subject references", "subject reference"), ("Approved style references", "style reference")):
        paths = _reference_paths(text, field, profile.parent)
        if not paths:
            errors.append(f"Missing approved {label} paths")
            continue
        for path in paths:
            if not path.is_file():
                errors.append(f"Approved {label} does not exist: {path}")
    return errors


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _print_result(errors: Iterable[str], lines: Iterable[str] = ()) -> int:
    for line in lines:
        print(line)
    errors = list(errors)
    for error in errors:
        print(f"FAIL {error}")
    if not errors:
        print("PASS")
    return 1 if errors else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Validate platform graphics: size, safe zones, contrast, thumbnail profile.")
    sub = parser.add_subparsers(dest="command", required=True)

    final = sub.add_parser("final", help="check exported size and safe margins of critical boxes")
    final.add_argument("--image", type=Path, required=True)
    final.add_argument("--preset", choices=sorted(PRESETS), help="preset size, margins and reserved corner")
    final.add_argument("--expected-width", type=int)
    final.add_argument("--expected-height", type=int)
    final.add_argument("--scale", type=int, default=1, help="export device-scale factor (boxes stay in design px)")
    final.add_argument("--safe-box", type=parse_box, action="append", default=[], help="label:x1,y1,x2,y2 in design px")
    final.add_argument("--safe-fraction", type=float, default=0.8,
                       help="central share of the canvas that must hold critical boxes when no px margins are given (default 0.8)")
    final.add_argument("--min-horizontal-margin", type=int)
    final.add_argument("--min-vertical-margin", type=int)
    final.add_argument("--reserved-corner", default=None, help="WxH kept clear in the bottom-right, e.g. 154x72")

    con = sub.add_parser("contrast", help="WCAG contrast of a text color against one or more backgrounds")
    con.add_argument("--fg", required=True)
    con.add_argument("--bg", action="append", required=True)
    con.add_argument("--min", type=float, default=4.5, help="4.5 body text, 3.0 large text (>= 24px, or >= 18.7px bold)")

    prof = sub.add_parser("profile", help="validate a video-thumbnail channel profile")
    prof.add_argument("--profile", type=Path, required=True)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "contrast":
        lines, errors = validate_contrast(args.fg, args.bg, args.min)
        return _print_result(errors, lines)

    if args.command == "profile":
        return _print_result(validate_profile(args.profile))

    width, height, margin_h, margin_v, corner_w, corner_h = PRESETS.get(args.preset, (None, None, None, None, 0, 0))
    width = args.expected_width or width
    height = args.expected_height or height
    if not width or not height:
        parser.error("final needs --expected-width and --expected-height, or --preset")
    if not 0 < args.safe_fraction <= 1:
        parser.error("--safe-fraction must be in (0, 1]")
    if margin_h is None or margin_v is None:
        margin_h, margin_v = default_margins(width, height, args.safe_fraction)
    if args.min_horizontal_margin is not None:
        margin_h = args.min_horizontal_margin
    if args.min_vertical_margin is not None:
        margin_v = args.min_vertical_margin
    if args.reserved_corner:
        match = re.fullmatch(r"(\d+)x(\d+)", args.reserved_corner.strip())
        if not match:
            parser.error("--reserved-corner must look like 154x72")
        corner_w, corner_h = int(match.group(1)), int(match.group(2))

    return _print_result(validate_final(
        args.image, (width, height), args.safe_box, margin_h, margin_v, (corner_w, corner_h), args.scale,
    ))


if __name__ == "__main__":
    sys.exit(main())
