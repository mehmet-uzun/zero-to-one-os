"""poster_kit: a margin-aware Pillow canvas for art posters, with bundled fonts and a layout check.

Every drawing helper records the element's bounding box. check() then reports
  - elements that leave the canvas,
  - collidable elements (text by default) that cross the margin,
  - collidable elements that overlap or sit closer than `gap` pixels.
Background fields, textures and repeated marks are drawn with collide=False
(the default for shapes), so they may overlap freely.

    from poster_kit import Poster
    p = Poster(3600, 4800, margin=260, bg="#efe9df", seed=7)
    f = p.font("CrimsonPro-Regular", 64)
    p.text((p.left, p.bottom), "plate iv / field notes", f, fill="#2b2a28", anchor="ld")
    problems = p.check(gap=24)
    p.save_png("poster.png"); p.save_pdf("poster.pdf")

CLI:
    python3 poster_kit.py --list-fonts
    python3 poster_kit.py --demo out.png      # renders a small demo and runs check()
Requires Pillow.
"""

from __future__ import annotations

import argparse
import random
import sys
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONT_DIR = Path(__file__).resolve().parent.parent / "fonts"


def list_fonts():
    return sorted(p.stem for p in FONT_DIR.glob("*.ttf"))


def load_font(name, size):
    """Load a bundled font by stem (e.g. 'Jura-Light') or a path to a .ttf/.otf file."""
    path = Path(name)
    if not path.suffix:
        path = FONT_DIR / f"{name}.ttf"
    if not path.is_file():
        raise ValueError(f"font {name!r} not found; bundled: {', '.join(list_fonts())}")
    return ImageFont.truetype(str(path), size)


@dataclass
class Element:
    name: str
    bbox: tuple
    kind: str
    collide: bool


def _union(boxes):
    xs0, ys0, xs1, ys1 = zip(*boxes)
    return (min(xs0), min(ys0), max(xs1), max(ys1))


def _overlap(a, b, gap=0):
    return a[0] < b[2] + gap and b[0] < a[2] + gap and a[1] < b[3] + gap and b[1] < a[3] + gap


class Poster:
    def __init__(self, width, height, margin=None, bg="#f2efe8", dpi=300, seed=0, mode="RGB"):
        self.img = Image.new(mode, (width, height), bg)
        self.draw = ImageDraw.Draw(self.img)
        self.width, self.height, self.dpi = width, height, dpi
        self.margin = round(min(width, height) * 0.06) if margin is None else margin
        self.rng = random.Random(seed)
        self.elements = []
        self.pages = []

    # content box
    @property
    def left(self):
        return self.margin

    @property
    def top(self):
        return self.margin

    @property
    def right(self):
        return self.width - self.margin

    @property
    def bottom(self):
        return self.height - self.margin

    def font(self, name, size):
        return load_font(name, size)

    def _record(self, name, bbox, kind, collide):
        bbox = tuple(float(v) for v in bbox)
        self.elements.append(Element(name or f"{kind}{len(self.elements)}", bbox, kind, collide))
        return bbox

    def mark(self, bbox, name=None, collide=True):
        """Register a region drawn by your own code (e.g. a dense glyph field) for check()."""
        return self._record(name, bbox, "mark", collide)

    # text
    def text(self, xy, s, font, fill="#1d1d1b", anchor="la", tracking=0, spacing=None, align="left",
             name=None, collide=True):
        """Draw text and record its box. tracking adds pixels between characters (single line only)."""
        x, y = xy
        if "\n" in s:
            if tracking:
                raise ValueError("tracking is supported for single-line text only")
            spacing = round(font.size * 0.3) if spacing is None else spacing
            kw = dict(font=font, anchor=anchor, spacing=spacing, align=align)
            self.draw.multiline_text(xy, s, fill=fill, **kw)
            return self._record(name, self.draw.multiline_textbbox(xy, s, **kw), "text", collide)
        if not tracking:
            self.draw.text(xy, s, font=font, fill=fill, anchor=anchor)
            return self._record(name, self.draw.textbbox(xy, s, font=font, anchor=anchor), "text", collide)
        h_anchor, v_anchor = anchor[0], anchor[1]
        widths = [font.getlength(ch) for ch in s]
        total = sum(widths) + tracking * (len(s) - 1)
        cx = x - {"l": 0, "m": total / 2, "r": total}.get(h_anchor, 0)
        boxes = []
        for ch, w in zip(s, widths):
            self.draw.text((cx, y), ch, font=font, fill=fill, anchor="l" + v_anchor)
            if ch.strip():
                boxes.append(self.draw.textbbox((cx, y), ch, font=font, anchor="l" + v_anchor))
            cx += w + tracking
        bbox = _union(boxes) if boxes else (x, y, x, y)
        return self._record(name, bbox, "text", collide)

    # shapes (collide=False by default: they are usually fields and marks)
    def rect(self, box, fill=None, outline=None, width=1, name=None, collide=False):
        self.draw.rectangle(box, fill=fill, outline=outline, width=width)
        return self._record(name, box, "rect", collide)

    def ellipse(self, box, fill=None, outline=None, width=1, name=None, collide=False):
        self.draw.ellipse(box, fill=fill, outline=outline, width=width)
        return self._record(name, box, "ellipse", collide)

    def line(self, points, fill="#1d1d1b", width=1, name=None, collide=False):
        self.draw.line(points, fill=fill, width=width)
        xs, ys = [p[0] for p in points], [p[1] for p in points]
        half = width / 2
        return self._record(name, (min(xs) - half, min(ys) - half, max(xs) + half, max(ys) + half), "line", collide)

    def polygon(self, points, fill=None, outline=None, width=1, name=None, collide=False):
        self.draw.polygon(points, fill=fill, outline=outline, width=width)
        xs, ys = [p[0] for p in points], [p[1] for p in points]
        return self._record(name, (min(xs), min(ys), max(xs), max(ys)), "polygon", collide)

    def grid(self, cols, rows, gutter=0, box=None):
        """Cell boxes (rows of (x0, y0, x1, y1)) of a cols x rows grid inside box (default: margin box)."""
        bx0, by0, bx1, by1 = box or (self.left, self.top, self.right, self.bottom)
        cw = (bx1 - bx0 - gutter * (cols - 1)) / cols
        ch = (by1 - by0 - gutter * (rows - 1)) / rows
        return [[(bx0 + c * (cw + gutter), by0 + r * (ch + gutter),
                  bx0 + c * (cw + gutter) + cw, by0 + r * (ch + gutter) + ch)
                 for c in range(cols)] for r in range(rows)]

    # checks
    def check(self, gap=0):
        problems = []
        for e in self.elements:
            x0, y0, x1, y1 = e.bbox
            if x0 < 0 or y0 < 0 or x1 > self.width or y1 > self.height:
                problems.append(f"off-canvas: {e.name} {self._fmt(e.bbox)}")
            elif e.collide and (x0 < self.left or y0 < self.top or x1 > self.right or y1 > self.bottom):
                problems.append(f"outside margin ({self.margin}px): {e.name} {self._fmt(e.bbox)}")
        solid = [e for e in self.elements if e.collide]
        for i, a in enumerate(solid):
            for b in solid[i + 1:]:
                if _overlap(a.bbox, b.bbox, gap):
                    problems.append(f"overlap{' or closer than %dpx' % gap if gap else ''}: {a.name} x {b.name}")
        return problems

    def report(self, gap=0):
        problems = self.check(gap)
        for msg in problems:
            print("LAYOUT", msg)
        print(f"layout check: {len(problems)} problem(s), {len(self.elements)} element(s)")
        return 0 if not problems else 1

    @staticmethod
    def _fmt(b):
        return "(" + ", ".join(str(round(v)) for v in b) + ")"

    def debug_overlay(self, path, gap=0):
        """Save a copy with element boxes: red = collidable, grey = free, blue = margin box."""
        img = self.img.convert("RGB")
        d = ImageDraw.Draw(img)
        d.rectangle((self.left, self.top, self.right, self.bottom), outline=(40, 90, 220), width=3)
        for e in self.elements:
            d.rectangle(e.bbox, outline=(220, 40, 40) if e.collide else (150, 150, 150), width=2)
        img.save(path)

    # output
    def new_page(self, bg="#f2efe8", gap=0):
        """Finish the current page (returns its check() problems) and start a fresh one of the same size."""
        problems = self.check(gap)
        self.pages.append(self.img)
        self.img = Image.new(self.img.mode, (self.width, self.height), bg)
        self.draw = ImageDraw.Draw(self.img)
        self.elements = []
        return problems

    def save_png(self, path):
        self.img.save(path, dpi=(self.dpi, self.dpi))

    def save_pdf(self, path):
        pages = [p.convert("RGB") for p in self.pages + [self.img]]
        pages[0].save(path, "PDF", resolution=self.dpi, save_all=True, append_images=pages[1:])


def demo(path):
    p = Poster(1200, 1600, margin=96, bg="#ece6da", seed=11)
    ink, accent = "#22211f", "#b4462d"
    label_zone = 120
    field = (p.left, p.top, p.right, p.bottom - label_zone)
    for cell_row in p.grid(9, 12, gutter=10, box=field):
        for (x0, y0, x1, y1) in cell_row:
            r = p.rng.random()
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            rad = min(x1 - x0, y1 - y0) * (0.12 + 0.3 * r)
            p.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), outline=accent if r > 0.92 else ink, width=2)
    p.mark(field, name="orbit-field")  # the field as one collidable block: labels must stay clear of it
    p.text((p.left, p.bottom), "PLATE IX  /  SURVEY OF QUIET ORBITS", p.font("Jura-Light", 30),
           fill=ink, anchor="ld", tracking=4, name="title")
    p.text((p.right, p.bottom), "n = 108", p.font("DMMono-Regular", 24), fill=ink, anchor="rd", name="count")
    code = p.report(gap=16)
    p.save_png(path)
    return code


def main(argv=None):
    ap = argparse.ArgumentParser(description="Poster canvas helpers with layout check.")
    ap.add_argument("--list-fonts", action="store_true")
    ap.add_argument("--demo", metavar="OUT_PNG")
    args = ap.parse_args(argv)
    if args.list_fonts:
        print("\n".join(list_fonts()))
        return 0
    if args.demo:
        return demo(args.demo)
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
