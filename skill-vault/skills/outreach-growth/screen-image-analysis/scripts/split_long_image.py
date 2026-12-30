#!/usr/bin/env python3
"""split_long_image.py: cut a tall screenshot into readable chunks at low-content bands.

For a scrolling page, chat history or log capture that would be downscaled too hard if
viewed in one piece. Cuts are placed in blank bands between lines of content; overlap is
added only when no safe band exists, so text crossing a cut shows up in both neighbours.
Writes chunk_001.png ... and manifest.json (crop ranges, overlap, cut quality, sha256).
You then read each chunk yourself, in order, and merge the transcript (see
references/long-screenshot-ocr.md). Requires Pillow.

Usage:
  python3 split_long_image.py page.png [--mode general|chat] [--chunks-dir DIR]
         [--target-height N] [--min-height N] [--max-height N] [--overlap N]
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

try:
    from PIL import Image, ImageChops, ImageOps
except ImportError:
    Image = None
    ImageChops = None
    ImageOps = None

ANALYSIS_WIDTH = 900
SAFE_OCCUPANCY_LEVEL = 20.0


@dataclass(frozen=True)
class CoreRange:
    top: int
    bottom: int
    cut_energy: float | None
    cut_quality: float | None
    top_safe_margin: int | None
    bottom_safe_margin: int | None


@dataclass(frozen=True)
class Chunk:
    index: int
    core_top: int
    core_bottom: int
    crop_top: int
    crop_bottom: int
    top_overlap: int
    bottom_overlap: int
    cut_quality: float | None
    image_path: Path
    image_sha256: str


def clamp(value: float, minimum: int, maximum: int) -> int:
    return round(max(minimum, min(maximum, value)))


def percentile(values: Sequence[float], percent: float) -> float:
    if not values:
        raise ValueError("percentile requires at least one value")
    ordered = sorted(values)
    position = (len(ordered) - 1) * percent / 100
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return float(ordered[lower])
    fraction = position - lower
    return float(ordered[lower] * (1 - fraction) + ordered[upper] * fraction)


def rolling_mean(values: Sequence[float], radius: int) -> list[float]:
    if radius <= 0 or len(values) <= 1:
        return [float(value) for value in values]
    padded = [float(values[0])] * radius
    padded.extend(float(value) for value in values)
    padded.extend([float(values[-1])] * radius)
    window = radius * 2 + 1
    total = sum(padded[:window])
    result = []
    for index in range(len(values)):
        result.append(total / window)
        if index + window < len(padded):
            total += padded[index + window] - padded[index]
    return result


def row_energy(image: "Image.Image") -> tuple[list[float], list[float], float]:
    """Return per-row edge energy and foreground occupancy with Pillow operations."""
    scale = min(1.0, ANALYSIS_WIDTH / image.width)
    analysis_width = max(1, round(image.width * scale))
    analysis_height = max(1, round(image.height * scale))
    analysis = image.convert("RGB")
    if scale < 1.0:
        analysis = analysis.resize(
            (analysis_width, analysis_height), Image.Resampling.BILINEAR
        )
    gray = analysis.convert("L")

    width, height = gray.size
    shifted_x = Image.new("L", gray.size)
    shifted_x.paste(gray, (1, 0))
    shifted_x.paste(gray.crop((0, 0, 1, height)), (0, 0))
    horizontal = ImageChops.difference(gray, shifted_x)

    shifted_y = Image.new("L", gray.size)
    shifted_y.paste(gray, (0, 1))
    shifted_y.paste(gray.crop((0, 0, width, 1)), (0, 0))
    vertical = ImageChops.difference(gray, shifted_y)

    combined = Image.blend(horizontal, vertical, 0.32)
    collapsed = combined.resize((1, height), Image.Resampling.BOX)
    edges = [float(value) for value in collapsed.tobytes()]

    border_width = max(1, min(24, width // 18))
    left = analysis.crop((0, 0, border_width, height)).resize(
        (1, height), Image.Resampling.BOX
    )
    right = analysis.crop((width - border_width, 0, width, height)).resize(
        (1, height), Image.Resampling.BOX
    )
    edge_reference = Image.new("RGB", (2, height))
    edge_reference.paste(left, (0, 0))
    edge_reference.paste(right, (1, 0))
    background = edge_reference.resize((width, height), Image.Resampling.BILINEAR)
    foreground_difference = ImageChops.difference(analysis, background)
    red_difference, green_difference, blue_difference = foreground_difference.split()
    foreground_distance = ImageChops.lighter(
        ImageChops.lighter(red_difference, green_difference), blue_difference
    )
    foreground_mask = foreground_distance.point(
        lambda value: 255 if value >= 14 else 0,
        mode="L",
    )
    occupancy_column = foreground_mask.resize((1, height), Image.Resampling.BOX)
    occupancy = [float(value) for value in occupancy_column.tobytes()]

    radius = max(1, round(3 * scale))
    smoothed_edges = rolling_mean(edges, radius)
    smoothed_occupancy = rolling_mean(occupancy, radius)
    energy = [
        edge_value + occupancy_value * 0.55
        for edge_value, occupancy_value in zip(smoothed_edges, smoothed_occupancy)
    ]
    return energy, smoothed_occupancy, scale


def resolve_split_sizes(
    width: int,
    mode: str,
    target_height: int | None,
    min_height: int | None,
    max_height: int | None,
    overlap: int | None,
) -> tuple[int, int, int, int]:
    automatic_target = clamp(
        width * (1.75 if mode == "chat" else 1.45),
        1400 if mode == "chat" else 1200,
        2400,
    )
    target = target_height or automatic_target
    minimum = min_height or max(600, round(target * 0.58))
    maximum = max_height or min(3400, round(target * 1.42))
    resolved_overlap = overlap if overlap is not None else (64 if mode == "chat" else 40)

    if min(target, minimum, maximum) <= 0:
        raise ValueError("split heights must be greater than zero")
    if not minimum <= target <= maximum:
        raise ValueError("split heights must satisfy min-height <= target-height <= max-height")
    if resolved_overlap < 0:
        raise ValueError("overlap cannot be negative")
    if resolved_overlap * 2 >= minimum:
        raise ValueError("overlap must be less than half of min-height")
    return target, minimum, maximum, resolved_overlap


def choose_cut(
    energy: Sequence[float],
    occupancy: Sequence[float],
    start: int,
    target: int,
    minimum: int,
    maximum: int,
    mode: str,
    safe_radius: int,
) -> tuple[int, float, float, int]:
    image_height = len(energy)
    lower = min(image_height - 1, start + minimum)
    upper = min(image_height - minimum, start + maximum)
    desired = min(image_height - 1, start + target)
    if lower >= upper:
        return upper, float(energy[upper]), 0.0, 0

    local = [float(value) for value in energy[lower : upper + 1]]
    low = percentile(local, 8)
    high = percentile(local, 92)
    normalized = [(value - low) / max(0.001, high - low) for value in local]

    threshold = percentile(local, 32 if mode == "chat" else 25)
    low_rows = [
        1.0
        if value <= threshold and occupancy[index] <= SAFE_OCCUPANCY_LEVEL
        else 0.0
        for index, value in enumerate(energy)
    ]
    blank_ratio = rolling_mean(low_rows, safe_radius)[lower : upper + 1]
    distance_weight = 0.20 if mode == "chat" else 0.30

    selected_offset = min(
        range(len(local)),
        key=lambda offset: (
            normalized[offset]
            + abs((lower + offset) - desired) / max(1, maximum - minimum) * distance_weight
            + occupancy[lower + offset] / 255 * 0.75
            - blank_ratio[offset] * 0.48
        ),
    )
    selected = lower + selected_offset

    band_threshold = percentile(local, 40)
    band_left = selected
    band_right = selected
    while (
        band_left > lower
        and energy[band_left - 1] <= band_threshold
        and occupancy[band_left - 1] <= SAFE_OCCUPANCY_LEVEL
    ):
        band_left -= 1
    while (
        band_right < upper
        and energy[band_right + 1] <= band_threshold
        and occupancy[band_right + 1] <= SAFE_OCCUPANCY_LEVEL
    ):
        band_right += 1
    if band_right - band_left >= max(4, safe_radius // 2):
        selected = (band_left + band_right) // 2
        safe_margin = min(selected - band_left, band_right - selected)
    else:
        safe_margin = 0

    selected_energy = float(energy[selected])
    percentile_rank = sum(value <= selected_energy for value in local) / len(local)
    quality = max(0.0, min(1.0, 1.0 - percentile_rank))
    return selected, selected_energy, quality, safe_margin


def find_core_ranges(
    image: "Image.Image",
    mode: str,
    target_height: int,
    min_height: int,
    max_height: int,
) -> tuple[list[CoreRange], dict[str, float]]:
    if image.height <= max_height:
        return [CoreRange(0, image.height, None, None, None, None)], {
            "analysis_scale": 1.0,
            "safe_band_radius_px": 0.0,
        }

    energy, occupancy, scale = row_energy(image)
    target = max(1, round(target_height * scale))
    minimum = max(1, round(min_height * scale))
    maximum = max(minimum + 1, round(max_height * scale))
    safe_radius = max(2, round(image.width * 0.012 * scale))

    cuts = [0]
    cut_details: list[tuple[float, float, int]] = []
    analysis_height = len(energy)
    while analysis_height - cuts[-1] > maximum:
        if analysis_height - cuts[-1] < minimum * 2:
            break
        cut, selected_energy, quality, safe_margin = choose_cut(
            energy,
            occupancy,
            cuts[-1],
            target,
            minimum,
            maximum,
            mode,
            safe_radius,
        )
        if cut <= cuts[-1]:
            cut = min(analysis_height, cuts[-1] + target)
        cuts.append(cut)
        cut_details.append((selected_energy, quality, safe_margin))
    cuts.append(analysis_height)

    original_cuts = [0]
    for cut in cuts[1:-1]:
        mapped = max(original_cuts[-1] + 1, min(image.height - 1, round(cut / scale)))
        original_cuts.append(mapped)
    original_cuts.append(image.height)

    ranges = []
    for index, (top, bottom) in enumerate(zip(original_cuts, original_cuts[1:])):
        detail = cut_details[index] if index < len(cut_details) else (None, None, None)
        top_safe_margin = (
            round(cut_details[index - 1][2] / scale) if index > 0 else None
        )
        bottom_safe_margin = (
            round(detail[2] / scale) if detail[2] is not None else None
        )
        ranges.append(
            CoreRange(
                top=top,
                bottom=bottom,
                cut_energy=detail[0],
                cut_quality=detail[1],
                top_safe_margin=top_safe_margin,
                bottom_safe_margin=bottom_safe_margin,
            )
        )
    return ranges, {
        "analysis_scale": scale,
        "safe_band_radius_px": safe_radius / scale,
    }



def save_chunks(image, ranges: Sequence[CoreRange], chunks_dir: Path, overlap: int) -> list[Chunk]:
    chunks_dir.mkdir(parents=True, exist_ok=True)
    chunks = []
    digits = max(3, len(str(len(ranges))))
    for index, core in enumerate(ranges, 1):
        top_overlap = 0 if not core.top or (core.top_safe_margin or 0) > 0 else overlap
        bottom_overlap = (0 if core.bottom >= image.height or (core.bottom_safe_margin or 0) > 0
                          else overlap)
        crop_top = max(0, core.top - top_overlap)
        crop_bottom = min(image.height, core.bottom + bottom_overlap)
        path = chunks_dir / f"chunk_{index:0{digits}d}.png"
        buf = io.BytesIO()
        image.crop((0, crop_top, image.width, crop_bottom)).save(buf, format="PNG")
        data = buf.getvalue()
        path.write_bytes(data)
        chunks.append(Chunk(index, core.top, core.bottom, crop_top, crop_bottom, top_overlap,
                            bottom_overlap, core.cut_quality, path, hashlib.sha256(data).hexdigest()))
    return chunks


def main() -> None:
    ap = argparse.ArgumentParser(prog="split_long_image.py", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", type=Path, help="long screenshot")
    ap.add_argument("--mode", choices=("general", "chat"), default="general")
    ap.add_argument("--chunks-dir", type=Path, help="default: <input-stem>_chunks next to the input")
    ap.add_argument("--target-height", type=int)
    ap.add_argument("--min-height", type=int)
    ap.add_argument("--max-height", type=int)
    ap.add_argument("--overlap", type=int, help="pixel overlap used only when no safe cut band exists")
    args = ap.parse_args()
    if Image is None:
        ap.exit(1, "split_long_image: requires Pillow (pip3 install pillow)\n")
    src = args.input.expanduser().resolve()
    if not src.is_file():
        ap.exit(1, f"split_long_image: image not found: {src}\n")
    out_dir = (args.chunks_dir.expanduser().resolve() if args.chunks_dir
               else src.with_name(src.stem + "_chunks"))
    try:
        with Image.open(src) as opened:
            image = ImageOps.exif_transpose(opened)
            image.load()
        target, minimum, maximum, overlap = resolve_split_sizes(
            image.width, args.mode, args.target_height, args.min_height, args.max_height, args.overlap)
        ranges, analysis = find_core_ranges(image, args.mode, target, minimum, maximum)
        chunks = save_chunks(image, ranges, out_dir, overlap)
    except (OSError, ValueError) as exc:
        ap.exit(1, f"split_long_image: {exc}\n")
    manifest = {
        "source": str(src), "size": list(image.size), "mode": args.mode,
        "target_min_max_overlap": [target, minimum, maximum, overlap], "analysis": analysis,
        "chunks": [{"index": c.index, "file": c.image_path.name, "crop": [c.crop_top, c.crop_bottom],
                    "core": [c.core_top, c.core_bottom], "top_overlap": c.top_overlap,
                    "bottom_overlap": c.bottom_overlap, "cut_quality": c.cut_quality,
                    "risky_cut": bool(c.top_overlap or c.bottom_overlap), "sha256": c.image_sha256}
                   for c in chunks],
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=1))
    risky = sum(1 for c in chunks if c.top_overlap or c.bottom_overlap)
    print(f"{len(chunks)} chunks in {out_dir} ({risky} with overlap because no safe cut band was found)")
    print(out_dir / "manifest.json")


if __name__ == "__main__":
    main()
