#!/usr/bin/env python3
"""extract_fg.py: extract an icon or logo foreground from a screenshot as a transparent PNG.

Manual mode: inside the search region take the pixels that qualify as ink, run
8-neighbour connected components, keep every sufficiently large component.
Background specks are scattered points while icon strokes are continuous, so
connectivity separates them without knowing the main color; anti-aliasing is kept.

Usage:
  python3 extract_fg.py shot.png --region X1,Y1,X2,Y2 -o icon.png
  python3 extract_fg.py shot.png --region X1,Y1,X2,Y2 --mode dark          # gray or black line art
  python3 extract_fg.py shot.png --region X1,Y1,X2,Y2 --exclude-color '#E6E6E6'  # colored background
Auto mode (input made with crop.py --scale, icon centred on a light disc; several files allowed):
  python3 extract_fg.py d/icon1.png d/icon2.png
  python3 extract_fg.py d/icon1.png --disc-radius 60
  python3 extract_fg.py d/icon1.png --boxes "101,84,184,171"   # a box you measured, for correction

Output: PNG with transparent background (only foreground pixels keep their color); prints bbox,
pixel count and component count. Auto mode keeps one graphic component (the most saturated of
the three largest colored ones, so white rings and text drop out). Requires Pillow; auto mode needs numpy.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image


def connected_components(ink: set, w: int, h: int) -> list[list[tuple[int, int]]]:
    """8-neighbour connected components, largest first."""
    seen: set = set()
    comps: list[list[tuple[int, int]]] = []
    for p in ink:
        if p in seen:
            continue
        stack = [p]
        seen.add(p)
        comp = []
        while stack:
            cx, cy = stack.pop()
            comp.append((cx, cy))
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if dx == 0 and dy == 0:
                        continue
                    q = (cx + dx, cy + dy)
                    if q in seen or q not in ink:
                        continue
                    seen.add(q)
                    stack.append(q)
        comps.append(comp)
    comps.sort(key=len, reverse=True)
    return comps


def process_one(image: str, args: argparse.Namespace) -> int:

    try:
        im = Image.open(image).convert("RGB")
    except Exception as e:
        print(f"error: cannot open {image}: {e}", file=sys.stderr)
        return 1
    w, h = im.size

    auto_mode = args.region is None
    if auto_mode:
        try:
            import numpy as np
        except ImportError:
            print("error: auto mode requires numpy; pass --region instead", file=sys.stderr)
            return 1
        arr = np.asarray(im).astype(int)
        box = None
        if args.boxes:
            try:
                box = tuple(int(v) for v in args.boxes.split(","))
            except ValueError:
                print("error: --boxes must be X1,Y1,X2,Y2", file=sys.stderr)
                return 1
            cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
            radius = args.disc_radius or max(box[2] - box[0], box[3] - box[1]) * 0.8
        else:
            cx, cy = w / 2, h / 2
            radius = args.disc_radius or min(w, h) / 2 * 0.6
        yy, xx = np.mgrid[0:h, 0:w]
        dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
        ring = (dist > radius * 0.75) & (dist < radius * 0.95)
        if ring.sum() == 0:
            print("error: disc ring empty (--disc-radius too small?)", file=sys.stderr)
            return 1
        mean = arr[ring].mean(0).round(0).astype(int)
        auto_excl = tuple(int(v) for v in mean)
        print(f"auto: center=({cx:.0f},{cy:.0f}) disc radius≈{radius:.0f} "
              f"exclude-color=#{auto_excl[0]:02X}{auto_excl[1]:02X}{auto_excl[2]:02X}")
        x1, y1, x2, y2 = 0, 0, w, h
    else:
        auto_excl = None
        box = None
        try:
            x1, y1, x2, y2 = (int(v) for v in args.region.split(","))
        except ValueError:
            print("error: --region must be X1,Y1,X2,Y2", file=sys.stderr)
            return 1
    x1, y1 = max(0, x1), max(0, y1)
    x2, y2 = min(w, x2), min(h, y2)
    if x2 <= x1 or y2 <= y1:
        print("error: empty region", file=sys.stderr)
        return 1

    excl = None
    if auto_excl:
        excl = auto_excl
        exclude_tol = 35  # auto mode: wider tolerance to exclude a gradient disc
    elif args.exclude_color:
        v = args.exclude_color.lstrip("#")
        try:
            excl = tuple(int(v[i:i + 2], 16) for i in (0, 2, 4))
        except ValueError:
            print("error: --exclude-color must be #RRGGBB", file=sys.stderr)
            return 1
        exclude_tol = args.exclude_tol
    else:
        exclude_tol = args.exclude_tol

    ink: set = set()
    px = im.load()
    for y in range(y1, y2):
        for x in range(x1, x2):
            r, g, b = px[x, y]
            mx, mn = max(r, g, b), min(r, g, b)
            if args.mode == "color":
                if mx - mn <= args.sat:
                    continue
            else:
                if mx >= args.dark:
                    continue
            if excl is not None:
                d = ((r - excl[0]) ** 2 + (g - excl[1]) ** 2 + (b - excl[2]) ** 2) ** 0.5
                if d <= exclude_tol:
                    continue
            ink.add((x - x1, y - y1))

    if not ink:
        print("error: no foreground pixels found in region (raise --sat or lower --dark?)",
              file=sys.stderr)
        return 1

    comps = connected_components(ink, x2 - x1, y2 - y1)
    # An icon may be made of separate sub-shapes; keep every large enough component
    # and drop scattered specks (far smaller than the largest component).
    min_size = max(len(comps[0]) * 0.02, 8)
    mx0 = [p[0] for p in comps[0]]
    my0 = [p[1] for p in comps[0]]
    main_box = (min(mx0), min(my0), max(mx0), max(my0))

    def overlaps_main(c) -> bool:
        cx = [p[0] for p in c]
        cy = [p[1] for p in c]
        return not (max(cx) < main_box[0] or min(cx) > main_box[2]
                    or max(cy) < main_box[1] or min(cy) > main_box[3])

    kept = [c for c in comps if len(c) >= min_size or overlaps_main(c)]
    if auto_mode:
        # Auto mode: pick one graphic component, the most saturated of the 3 largest colored ones.
        colored = []
        for c in kept:
            rs = [px[x1 + p[0], y1 + p[1]][0] for p in c]
            gs = [px[x1 + p[0], y1 + p[1]][1] for p in c]
            bs = [px[x1 + p[0], y1 + p[1]][2] for p in c]
            n = len(c)
            sat = max(sum(rs) / n, sum(gs) / n, sum(bs) / n) - min(sum(rs) / n, sum(gs) / n, sum(bs) / n)
            if sat > 25:
                colored.append((len(c), sat, c))
        if colored:
            colored.sort(key=lambda t: t[0], reverse=True)
            chosen = max(colored[:3], key=lambda t: t[1])[2]
        else:
            chosen = kept[0]
        if box:
            bx0, by0, bx1, by1 = box
            scored = []
            for c in kept:
                overlap = sum(1 for p in c if bx0 <= p[0] < bx1 and by0 <= p[1] < by1)
                scored.append((overlap, len(c), c))
            scored.sort(key=lambda t: (t[0], t[1]), reverse=True)
            chosen = scored[0][2]
        best = chosen
        pad = 0
    else:
        best = [p for c in kept for p in c]
        pad = args.pad
    bx1 = x1 + min(p[0] for p in best) - pad
    by1 = y1 + min(p[1] for p in best) - pad
    bx2 = x1 + max(p[0] for p in best) + 1 + pad
    by2 = y1 + max(p[1] for p in best) + 1 + pad
    bx1, by1 = max(0, bx1), max(0, by1)
    bx2, by2 = min(w, bx2), min(h, by2)

    out = Image.new("RGBA", (bx2 - bx1, by2 - by1), (0, 0, 0, 0))
    o = out.load()
    for lx, ly in best:
        o[x1 + lx - bx1, y1 + ly - by1] = px[x1 + lx, y1 + ly] + (255,)

    if not args.no_keep_whites:
        # Near-white pixels reachable from the bbox edge become transparent (outer background);
        # near-white pixels enclosed by colored foreground (inner cut-outs) stay white.
        w, h = out.width, out.height
        near: set = set()
        for y in range(h):
            for x in range(w):
                r, g, b, a = o[x, y]
                if a == 0:
                    continue
                mx, mn = max(r, g, b), min(r, g, b)
                if mx >= 240 and mx - mn <= 25:
                    near.add((x, y))
        bg: set = set()
        stack = [p for p in near if p[0] == 0 or p[1] == 0 or p[0] == w - 1 or p[1] == h - 1]
        while stack:
            cx, cy = stack.pop()
            if (cx, cy) in bg:
                continue
            bg.add((cx, cy))
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    q = (cx + dx, cy + dy)
                    if q in near and q not in bg:
                        stack.append(q)
        for x, y in bg:
            o[x, y] = (255, 255, 255, 0)
        for x, y in near - bg:
            o[x, y] = (255, 255, 255, 255)

    if args.output:
        dest = Path(args.output)
    elif auto_mode:
        dest = Path(image).with_suffix(".clean.png")
    else:
        dest = Path(image).with_suffix(".fg.png")
    out.save(dest)

    print(f"bbox (source pixels): x1: {bx1}, y1: {by1}, x2: {bx2}, y2: {by2}")
    print(f"foreground pixels: {len(best)}  kept components: {len(kept)}/{len(comps)}  largest component share: {len(comps[0]) / len(ink) * 100:.0f}%")
    print(f"wrote {dest} ({out.width}x{out.height})")
    return 0
def main() -> int:
    ap = argparse.ArgumentParser(description="Extract an icon or logo foreground from a screenshot region as a transparent PNG")
    ap.add_argument("image", nargs="+", help="screenshot path (PNG/JPEG/WebP)")
    ap.add_argument("--region", metavar="X1,Y1,X2,Y2",
                    help="manual mode: search region in source pixels (loose is fine); omit for auto mode (icon centred)")
    ap.add_argument("-o", "--output", default=None,
                    help="output PNG (default <stem>.fg.png; auto mode <stem>.clean.png)")
    ap.add_argument("--disc-radius", type=float, default=None,
                    help="auto mode: disc radius in pixels (default min(w,h)/2 x 0.6)")
    ap.add_argument("--boxes", default=None, metavar="X1,Y1,X2,Y2",
                    help="auto mode: a box measured on the enlarged image, used to correct centre/radius and to select the overlapping component")
    ap.add_argument("--mode", choices=("color", "dark"), default="color",
                    help="color: colored lines (default); dark: gray or black line art (logos, icons)")
    ap.add_argument("--sat", type=int, default=12,
                    help="color mode saturation threshold (RGB max-min, default 12)")
    ap.add_argument("--dark", type=int, default=215,
                    help="dark mode brightness threshold (RGB max, default 215)")
    ap.add_argument("--exclude-color", default=None, metavar="#RRGGBB",
                    help="exclude pixels close to this color (for colored backgrounds)")
    ap.add_argument("--exclude-tol", type=float, default=24,
                    help="distance tolerance for --exclude-color (default 24)")
    ap.add_argument("--pad", type=int, default=3, help="pixels added around the output bbox (default 3)")
    ap.add_argument("--no-keep-whites", action="store_true",
                    help="do not keep inner white details enclosed by foreground (kept by default)")
    args = ap.parse_args()
    code = 0
    for image in args.image:
        code |= process_one(image, args)
    return code


if __name__ == "__main__":
    sys.exit(main())
