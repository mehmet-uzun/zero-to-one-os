#!/usr/bin/env python3
"""Compare two PNG screenshots and classify the difference as pass, warn or fail.

Standard library only (zlib, struct). When Pillow is installed it is used to decode,
because pure-Python decoding of a tall full-page screenshot takes several seconds;
the comparison itself is identical either way. --no-pillow forces the stdlib path.

A pixel counts as different when its perceptual colour distance (YIQ, alpha blended
onto white) exceeds --tolerance on a 0..1 scale. A differing pixel with no differing
neighbour is treated as anti-aliasing noise and not counted (--keep-isolated counts it).
Pixels inside --ignore regions are excluded from both the numerator and the total.

Classification of percent = differing / compared pixels * 100:
  fail  percent > threshold            (or the two images differ in size)
  warn  threshold/2 <= percent <= threshold, and percent > 0
  pass  otherwise

Usage:
  python3 png_diff.py BASELINE.png CURRENT.png [--threshold 0.1] [--tolerance 0.1]
      [--ignore X,Y,W,H ...] [--diff diff.png] [--sheet sheet.png] [--json]
      [--keep-isolated] [--no-pillow]

Exit codes: 0 pass or warn, 1 fail, 2 usage or decode error.
"""
import argparse
import json
import struct
import sys
import zlib

PNG_SIG = b"\x89PNG\r\n\x1a\n"
MAX_DELTA = 35215.0  # largest possible YIQ distance between two RGB colours


# --------------------------------------------------------------------------- decode

def _swar_add(a, b, masks={}):
    """Byte-wise (a + b) mod 256 for two equal-length byte strings, via big integers."""
    n = len(a)
    if n not in masks:
        masks[n] = (int.from_bytes(b"\x7f" * n, "big"), int.from_bytes(b"\x80" * n, "big"))
    low, high = masks[n]
    x = int.from_bytes(a, "big")
    y = int.from_bytes(b, "big")
    return bytearray((((x & low) + (y & low)) ^ ((x ^ y) & high)).to_bytes(n, "big"))


def _unfilter(raw, stride, height, bpp):
    out = bytearray(stride * height)
    prev = bytearray(stride)
    pos = 0
    for y in range(height):
        ftype = raw[pos]
        pos += 1
        line = bytearray(raw[pos:pos + stride])
        pos += stride
        if len(line) != stride:
            raise ValueError("truncated image data")
        if ftype == 1:
            for i in range(bpp, stride):
                line[i] = (line[i] + line[i - bpp]) & 0xFF
        elif ftype == 2:
            line = _swar_add(line, prev)
        elif ftype == 3:
            for i in range(stride):
                left = line[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + ((left + prev[i]) >> 1)) & 0xFF
        elif ftype == 4:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                if pa <= pb and pa <= pc:
                    pred = a
                elif pb <= pc:
                    pred = b
                else:
                    pred = c
                line[i] = (line[i] + pred) & 0xFF
        elif ftype != 0:
            raise ValueError("unknown PNG filter type %d" % ftype)
        out[y * stride:(y + 1) * stride] = line
        prev = line
    return out


def decode_png_stdlib(path):
    """Return (width, height, rgba_bytearray)."""
    with open(path, "rb") as fh:
        data = fh.read()
    if data[:8] != PNG_SIG:
        raise ValueError("%s is not a PNG file" % path)
    pos = 8
    ihdr = None
    palette = None
    trns = None
    idat = []
    while pos + 8 <= len(data):
        length, ctype = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if ctype == b"IHDR":
            ihdr = struct.unpack(">IIBBBBB", body)
        elif ctype == b"PLTE":
            palette = body
        elif ctype == b"tRNS":
            trns = body
        elif ctype == b"IDAT":
            idat.append(body)
        elif ctype == b"IEND":
            break
    if ihdr is None:
        raise ValueError("%s has no IHDR chunk" % path)
    width, height, depth, ctype, _comp, _filt, interlace = ihdr
    if interlace:
        raise ValueError("interlaced PNG is not supported; re-save without interlacing")
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}.get(ctype)
    if channels is None:
        raise ValueError("unsupported PNG colour type %d" % ctype)
    if ctype == 3 and depth != 8:
        raise ValueError("palette PNG with bit depth %d is not supported" % depth)
    if ctype != 3 and depth not in (8, 16):
        raise ValueError("bit depth %d is not supported" % depth)
    bpp = channels * depth // 8
    pixels = _unfilter(zlib.decompress(b"".join(idat)), width * bpp, height, bpp)
    if depth == 16:  # keep the most significant byte of each sample
        pixels = pixels[0::2]
    n = width * height
    rgba = bytearray(n * 4)
    if ctype == 6:
        rgba[:] = pixels
    elif ctype == 2:
        rgba[0::4] = pixels[0::3]
        rgba[1::4] = pixels[1::3]
        rgba[2::4] = pixels[2::3]
        rgba[3::4] = b"\xff" * n
    elif ctype == 0:
        for c in range(3):
            rgba[c::4] = pixels
        rgba[3::4] = b"\xff" * n
    elif ctype == 4:
        g = pixels[0::2]
        for c in range(3):
            rgba[c::4] = g
        rgba[3::4] = pixels[1::2]
    else:  # palette
        if not palette:
            raise ValueError("palette PNG without PLTE chunk")
        pal = palette + b"\x00" * (768 - len(palette))
        alpha = (trns or b"") + b"\xff" * (256 - len(trns or b""))
        for c in range(3):
            rgba[c::4] = bytes(pixels).translate(bytes(pal[c::3][:256]))
        rgba[3::4] = bytes(pixels).translate(bytes(alpha[:256]))
    return width, height, rgba


def decode_png(path, use_pillow=True):
    if use_pillow:
        try:
            from PIL import Image  # optional fast path
        except ImportError:
            pass
        else:
            with Image.open(path) as im:
                im = im.convert("RGBA")
                return im.size[0], im.size[1], bytearray(im.tobytes())
    return decode_png_stdlib(path)


# --------------------------------------------------------------------------- encode

def write_png(path, width, height, rgba):
    """Write 8-bit RGBA, filter type 0 on every row."""
    stride = width * 4
    raw = bytearray()
    for y in range(height):
        raw.append(0)
        raw += rgba[y * stride:(y + 1) * stride]

    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF)

    with open(path, "wb") as fh:
        fh.write(PNG_SIG)
        fh.write(chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)))
        fh.write(chunk(b"IDAT", zlib.compress(bytes(raw), 6)))
        fh.write(chunk(b"IEND", b""))


# --------------------------------------------------------------------------- compare

def _yiq_delta(p, q):
    """Perceptual distance between two RGBA pixels (4-byte sequences), alpha blended on white."""
    def comp(px):
        r, g, b, a = px[0], px[1], px[2], px[3]
        if a < 255:
            f = a / 255.0
            r, g, b = 255 + (r - 255) * f, 255 + (g - 255) * f, 255 + (b - 255) * f
        y = r * 0.29889531 + g * 0.58662247 + b * 0.11448223
        i = r * 0.59597799 - g * 0.27417610 - b * 0.32180189
        k = r * 0.21147017 - g * 0.52261711 + b * 0.31114694
        return y, i, k

    y1, i1, k1 = comp(p)
    y2, i2, k2 = comp(q)
    dy, di, dk = y1 - y2, i1 - i2, k1 - k2
    return 0.5053 * dy * dy + 0.299 * di * di + 0.1957 * dk * dk


def parse_region(text):
    parts = [int(v) for v in text.split(",")]
    if len(parts) != 4 or parts[2] <= 0 or parts[3] <= 0:
        raise argparse.ArgumentTypeError("region must be X,Y,W,H with positive W and H")
    return tuple(parts)


def compare(width, height, a, b, tolerance=0.1, ignore=(), keep_isolated=False):
    """Return a dict with counts and a per-pixel state mask (0 same, 1 diff, 2 isolated, 3 ignored)."""
    limit = MAX_DELTA * tolerance * tolerance
    mask = bytearray(width * height)
    for (x, y, w, h) in ignore:
        x0, x1 = max(0, x), min(width, x + w)
        if x1 <= x0:
            continue
        for yy in range(max(0, y), min(height, y + h)):
            mask[yy * width + x0:yy * width + x1] = b"\x03" * (x1 - x0)
    ignored = mask.count(3)
    stride = width * 4
    diffs = []
    for yy in range(height):
        ra = a[yy * stride:(yy + 1) * stride]
        rb = b[yy * stride:(yy + 1) * stride]
        if ra == rb:
            continue
        row = yy * width
        for xx in range(width):
            o = xx * 4
            pa = ra[o:o + 4]
            pb = rb[o:o + 4]
            if pa == pb or mask[row + xx] == 3:
                continue
            if _yiq_delta(pa, pb) > limit:
                mask[row + xx] = 1
                diffs.append((xx, yy))
    counted = 0
    isolated = 0
    bbox = None
    for (xx, yy) in diffs:
        if not keep_isolated:
            has_neighbour = False
            for dy in (-1, 0, 1):
                ny = yy + dy
                if ny < 0 or ny >= height:
                    continue
                for dx in (-1, 0, 1):
                    nx = xx + dx
                    if (dx or dy) and 0 <= nx < width and mask[ny * width + nx] in (1, 2):
                        has_neighbour = True
                        break
                if has_neighbour:
                    break
            if not has_neighbour:
                mask[yy * width + xx] = 2
                isolated += 1
                continue
        counted += 1
        if bbox is None:
            bbox = [xx, yy, xx, yy]
        else:
            bbox = [min(bbox[0], xx), min(bbox[1], yy), max(bbox[2], xx), max(bbox[3], yy)]
    compared = width * height - ignored
    return {
        "compared_pixels": compared,
        "diff_pixels": counted,
        "isolated_ignored": isolated,
        "ignored_pixels": ignored,
        "percent": (100.0 * counted / compared) if compared else 0.0,
        "bbox": None if bbox is None else [bbox[0], bbox[1], bbox[2] - bbox[0] + 1, bbox[3] - bbox[1] + 1],
        "mask": mask,
    }


def classify(percent, threshold):
    if percent > threshold:
        return "fail"
    if percent > 0 and percent >= threshold / 2.0:
        return "warn"
    return "pass"


# --------------------------------------------------------------------------- images

FADE = bytes(255 - (255 - v) // 8 for v in range(256))


def diff_image(width, height, base, mask):
    out = bytearray(width * height * 4)
    faded = bytes(base[0::4]).translate(FADE)
    for c in range(3):
        out[c::4] = faded
    out[3::4] = b"\xff" * (width * height)
    colours = {1: (230, 0, 0), 2: (255, 190, 0), 3: (120, 170, 255)}
    for idx, state in enumerate(mask):
        if state:
            o = idx * 4
            out[o:o + 3] = bytes(colours[state])
    return out


def side_by_side(images, gap=8):
    """images: list of (width, height, rgba). Returns (width, height, rgba) with white gaps."""
    total_w = sum(w for w, _h, _p in images) + gap * (len(images) - 1)
    total_h = max(h for _w, h, _p in images)
    white_gap = b"\xff" * (gap * 4)
    rows = bytearray()
    for y in range(total_h):
        parts = []
        for w, h, px in images:
            if y < h:
                parts.append(bytes(px[y * w * 4:(y + 1) * w * 4]))
            else:
                parts.append(b"\xff" * (w * 4))
        rows += white_gap.join(parts)
    return total_w, total_h, rows


# --------------------------------------------------------------------------- cli

def main(argv=None):
    ap = argparse.ArgumentParser(description="Compare two PNG screenshots (pass/warn/fail).")
    ap.add_argument("baseline")
    ap.add_argument("current")
    ap.add_argument("--threshold", type=float, default=0.1, help="fail above this percent of differing pixels (default 0.1)")
    ap.add_argument("--tolerance", type=float, default=0.1, help="per-pixel colour tolerance 0..1 (default 0.1)")
    ap.add_argument("--ignore", type=parse_region, action="append", default=[], help="X,Y,W,H region to exclude; repeatable")
    ap.add_argument("--diff", help="write a diff PNG (red = changed, amber = isolated noise, blue = ignored)")
    ap.add_argument("--sheet", help="write baseline | current | diff side by side")
    ap.add_argument("--json", action="store_true", help="print a JSON result")
    ap.add_argument("--keep-isolated", action="store_true", help="count isolated single-pixel differences")
    ap.add_argument("--no-pillow", action="store_true", help="always use the stdlib decoder")
    args = ap.parse_args(argv)
    if not (0 <= args.tolerance <= 1) or args.threshold < 0:
        print("error: --tolerance must be within 0..1 and --threshold >= 0", file=sys.stderr)
        return 2
    try:
        wa, ha, pa = decode_png(args.baseline, not args.no_pillow)
        wb, hb, pb = decode_png(args.current, not args.no_pillow)
    except (OSError, ValueError, zlib.error) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2

    result = {"baseline": args.baseline, "current": args.current, "threshold": args.threshold,
              "tolerance": args.tolerance, "width": wa, "height": ha}
    if (wa, ha) != (wb, hb):
        result.update(status="fail", reason="size-mismatch: %dx%d vs %dx%d" % (wa, ha, wb, hb),
                      diff_pixels=None, percent=None, bbox=None)
        if args.sheet:
            sw, sh, sp = side_by_side([(wa, ha, pa), (wb, hb, pb)])
            write_png(args.sheet, sw, sh, sp)
            result["sheet"] = args.sheet
    else:
        r = compare(wa, ha, pa, pb, args.tolerance, args.ignore, args.keep_isolated)
        mask = r.pop("mask")
        result.update(r)
        result["percent"] = round(result["percent"], 4)
        result["status"] = classify(result["percent"], args.threshold)
        result["reason"] = ""
        dimg = None
        if args.diff or args.sheet:
            dimg = diff_image(wa, ha, pa, mask)
        if args.diff:
            write_png(args.diff, wa, ha, dimg)
            result["diff_image"] = args.diff
        if args.sheet:
            sw, sh, sp = side_by_side([(wa, ha, pa), (wb, hb, pb), (wa, ha, dimg)])
            write_png(args.sheet, sw, sh, sp)
            result["sheet"] = args.sheet

    if args.json:
        print(json.dumps(result, indent=1))
    else:
        if result["percent"] is None:
            print("%s  %s" % (result["status"].upper(), result["reason"]))
        else:
            print("%s  %.4f%% of %d compared pixels differ (threshold %.4f%%, %d isolated ignored, bbox %s)"
                  % (result["status"].upper(), result["percent"], result["compared_pixels"],
                     args.threshold, result["isolated_ignored"], result["bbox"]))
    return 1 if result["status"] == "fail" else 0


if __name__ == "__main__":
    sys.exit(main())
