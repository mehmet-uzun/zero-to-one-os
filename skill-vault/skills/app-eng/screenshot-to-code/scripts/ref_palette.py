#!/usr/bin/env python3
"""Measure the dominant colours of a reference image and check them against your tokens.

Standard library only. PNG decoding is borrowed from the sibling ui-design-reviewer
method (scripts/png_diff.py), which uses Pillow automatically when it is installed.
Convert JPEG or WebP references to PNG first (for example `sips -s format png in.jpg
--out ref.png` on macOS).

How it works: pixels are alpha-blended onto white, sampled (at most about 200k),
bucketed at 5 bits per channel, and the buckets are merged greedily into clusters whose
CIE76 Lab distance to the cluster centre is <= --merge (default 10). Clusters below
--min-share percent are dropped (anti-aliasing and photo noise).

Role hints: the largest cluster is "background"; then chroma >= 30 is "accent",
L < 35 "dark", L > 85 "light", anything else "neutral". Hints, not decisions.

Token check (--css, repeatable; any text file: CSS, SCSS, token JSON, DESIGN.md):
hex (#rgb, #rrggbb, #rrggbbaa) and rgb()/rgba() literals are read and each reference
colour gets its nearest token: match (dE <= 2.3, about one just-noticeable difference),
near (dE <= --max-delta, default 6), missing (further). hsl() and oklch() are not read.

Usage:
  python3 ref_palette.py REF.png [--top 8] [--min-share 1.0] [--region X,Y,W,H]
      [--css tokens.css ...] [--max-delta 6] [--strict] [--json] [--no-pillow]

Exit codes: 0 ok, 1 --strict and at least one reference colour is missing from the
tokens, 2 usage, decode or file error.
"""
import argparse
import importlib.util
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PNG_DIFF = os.path.join(HERE, "..", "..", "ui-design-reviewer", "scripts", "png_diff.py")
JND = 2.3
RE_HEX = re.compile(r"#([0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3})(?![0-9a-fA-F])")
RE_RGB = re.compile(r"rgba?\(\s*(\d{1,3})\s*[, ]\s*(\d{1,3})\s*[, ]\s*(\d{1,3})")


def _decoder():
    if not os.path.exists(PNG_DIFF):
        raise RuntimeError(f"PNG decoder not found: {PNG_DIFF} (install the ui-design-reviewer method next to this one)")
    spec = importlib.util.spec_from_file_location("png_diff", PNG_DIFF)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.decode_png


def hex_to_rgb(text):
    h = text.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb_to_hex(rgb):
    return "#" + "".join(f"{max(0, min(255, int(round(c)))):02x}" for c in rgb)


def _lin(c):
    c /= 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def rgb_to_lab(rgb):
    r, g, b = (_lin(c) for c in rgb)
    x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883

    def f(t):
        return t ** (1.0 / 3.0) if t > 0.008856 else 7.787 * t + 16.0 / 116.0

    fx, fy, fz = f(x), f(y), f(z)
    return 116.0 * fy - 16.0, 500.0 * (fx - fy), 200.0 * (fy - fz)


def delta_e(a, b):
    la, lb = rgb_to_lab(a), rgb_to_lab(b)
    return math.sqrt(sum((p - q) ** 2 for p, q in zip(la, lb)))


def palette(path, top=8, min_share=1.0, merge=10.0, region=None, use_pillow=True):
    width, height, rgba = _decoder()(path, use_pillow)
    x0, y0, w, h = region if region else (0, 0, width, height)
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(width, x0 + w), min(height, y0 + h)
    if x1 <= x0 or y1 <= y0:
        raise ValueError("region is outside the image")
    step = max(1, int(math.ceil(math.sqrt((x1 - x0) * (y1 - y0) / 200000.0))))
    buckets = {}
    total = 0
    for y in range(y0, y1, step):
        row = y * width * 4
        for x in range(x0, x1, step):
            i = row + x * 4
            a = rgba[i + 3] / 255.0
            r = rgba[i] * a + 255 * (1 - a)
            g = rgba[i + 1] * a + 255 * (1 - a)
            b = rgba[i + 2] * a + 255 * (1 - a)
            key = (int(r) >> 3, int(g) >> 3, int(b) >> 3)
            acc = buckets.get(key)
            if acc is None:
                buckets[key] = [1, r, g, b]
            else:
                acc[0] += 1
                acc[1] += r
                acc[2] += g
                acc[3] += b
            total += 1
    clusters = []  # [count, sum_r, sum_g, sum_b, centre_lab]
    for count, sr, sg, sb in sorted(buckets.values(), key=lambda v: -v[0]):
        lab = rgb_to_lab((sr / count, sg / count, sb / count))
        best, best_d = None, None
        for c in clusters:
            d = math.sqrt(sum((p - q) ** 2 for p, q in zip(lab, c[4])))
            if d <= merge and (best_d is None or d < best_d):
                best, best_d = c, d
        if best is None:
            clusters.append([count, sr, sg, sb, lab])
        else:
            best[0] += count
            best[1] += sr
            best[2] += sg
            best[3] += sb
            best[4] = rgb_to_lab((best[1] / best[0], best[2] / best[0], best[3] / best[0]))
    clusters.sort(key=lambda c: -c[0])
    out = []
    for c in clusters:
        share = 100.0 * c[0] / total
        if share < min_share:
            continue
        rgb = (c[1] / c[0], c[2] / c[0], c[3] / c[0])
        lightness, a_, b_ = rgb_to_lab(rgb)
        chroma = math.hypot(a_, b_)
        if not out:
            role = "background"
        elif chroma >= 30:
            role = "accent"
        elif lightness < 35:
            role = "dark"
        elif lightness > 85:
            role = "light"
        else:
            role = "neutral"
        out.append({"hex": rgb_to_hex(rgb), "share": round(share, 2), "L": round(lightness, 1),
                    "chroma": round(chroma, 1), "role": role})
        if len(out) >= top:
            break
    return out


def read_colors(paths):
    colors = {}
    for path in paths:
        with open(path, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
        for m in RE_HEX.finditer(text):
            h = m.group(1)[:6] if len(m.group(1)) == 8 else m.group(1)
            rgb = hex_to_rgb(h)
            colors[rgb_to_hex(rgb)] = rgb
        for m in RE_RGB.finditer(text):
            rgb = tuple(min(255, int(v)) for v in m.groups())
            colors[rgb_to_hex(rgb)] = rgb
    return colors


def match(pal, tokens, max_delta=6.0):
    result = []
    for entry in pal:
        rgb = hex_to_rgb(entry["hex"])
        nearest, best = None, None
        for hx, trgb in tokens.items():
            d = delta_e(rgb, trgb)
            if best is None or d < best:
                nearest, best = hx, d
        if best is None:
            status = "missing"
        elif best <= JND:
            status = "match"
        elif best <= max_delta:
            status = "near"
        else:
            status = "missing"
        result.append(dict(entry, nearest=nearest, delta=None if best is None else round(best, 2), status=status))
    return result


def parse_region(text):
    parts = [int(p) for p in text.split(",")]
    if len(parts) != 4 or parts[2] <= 0 or parts[3] <= 0:
        raise argparse.ArgumentTypeError("region must be X,Y,W,H with positive W and H")
    return tuple(parts)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("image", help="reference PNG")
    ap.add_argument("--top", type=int, default=8, help="max colours to report (default 8)")
    ap.add_argument("--min-share", type=float, default=1.0, help="drop clusters below this percent (default 1.0)")
    ap.add_argument("--merge", type=float, default=10.0, help="Lab distance for merging buckets (default 10)")
    ap.add_argument("--region", type=parse_region, help="X,Y,W,H crop, e.g. one section of a full-page reference")
    ap.add_argument("--css", action="append", default=[], help="token or stylesheet file to compare against (repeatable)")
    ap.add_argument("--max-delta", type=float, default=6.0, help="largest dE still counted as near (default 6)")
    ap.add_argument("--strict", action="store_true", help="exit 1 when a reference colour has no token")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    ap.add_argument("--no-pillow", action="store_true", help="force the standard-library decoder")
    args = ap.parse_args(argv)
    try:
        pal = palette(args.image, args.top, args.min_share, args.merge, args.region, not args.no_pillow)
        tokens = read_colors(args.css) if args.css else None
    except Exception as exc:  # decode, file and region errors all end the same way
        print(f"error: {exc}", file=sys.stderr)
        return 2
    matches = match(pal, tokens, args.max_delta) if tokens is not None else None
    if args.json:
        print(json.dumps({"image": args.image, "palette": pal, "matches": matches}, indent=2))
    else:
        rows = matches if matches is not None else pal
        for r in rows:
            line = f"{r['hex']}  {r['share']:6.2f}%  L {r['L']:5.1f}  C {r['chroma']:5.1f}  {r['role']}"
            if matches is not None:
                line += f"  -> {r['status']}" + (f" {r['nearest']} dE {r['delta']}" if r["nearest"] else " (no tokens read)")
            print(line)
    missing = sum(1 for m in (matches or []) if m["status"] == "missing")
    return 1 if args.strict and missing else 0


if __name__ == "__main__":
    sys.exit(main())
