#!/usr/bin/env python3
"""annotate_boxes.py: draw numbered boxes on an image so located elements can be referred to by id.

Boxes are X1,Y1,X2,Y2 pixel boxes (positional arguments or --json FILE with a list of boxes or
{"boxes": [...]}). Output keeps the source untouched. Refer to elements as "box 3" in later steps
instead of repeating coordinates, and keep only the latest annotated image in context.
Requires Pillow.

Usage:
  python3 annotate_boxes.py shot.png 10,20,110,60 200,20,300,60 -o shot.boxes.png
  python3 annotate_boxes.py shot.png --json boxes.json
"""
import argparse
import json
from pathlib import Path

try:
    from PIL import Image, ImageDraw
except ImportError:
    Image = None

COLORS = ["#e6194b", "#3cb44b", "#4363d8", "#f58231", "#911eb4", "#008080", "#9a6324", "#800000"]


def parse_box(text: str) -> tuple[int, int, int, int]:
    try:
        x1, y1, x2, y2 = (int(v) for v in text.split(","))
    except ValueError:
        raise SystemExit(f"annotate_boxes: invalid box {text!r}: expected X1,Y1,X2,Y2") from None
    return min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("image", type=Path)
    ap.add_argument("boxes", nargs="*", help="X1,Y1,X2,Y2 pixel boxes, numbered from 1")
    ap.add_argument("--json", type=Path, help="JSON list of boxes ([x1,y1,x2,y2] or 'X1,Y1,X2,Y2' strings)")
    ap.add_argument("-o", "--output", type=Path, help="default: <stem>.boxes.png next to the input")
    args = ap.parse_args()
    if Image is None:
        ap.exit(1, "annotate_boxes: requires Pillow (pip3 install pillow)\n")
    src = args.image.expanduser()
    if not src.is_file():
        ap.exit(1, f"annotate_boxes: image not found: {src}\n")
    boxes = [parse_box(b) for b in args.boxes]
    if args.json:
        data = json.loads(args.json.expanduser().read_text())
        for item in data.get("boxes", []) if isinstance(data, dict) else data:
            boxes.append(parse_box(item) if isinstance(item, str) else tuple(int(v) for v in item))
    if not boxes:
        ap.exit(1, "annotate_boxes: give at least one box\n")
    with Image.open(src) as opened:
        image = opened.convert("RGB")
    draw = ImageDraw.Draw(image)
    line = max(2, round(max(image.size) / 600))
    for number, (x1, y1, x2, y2) in enumerate(boxes, 1):
        color = COLORS[(number - 1) % len(COLORS)]
        draw.rectangle((x1, y1, x2, y2), outline=color, width=line)
        label = str(number)
        size = 10 + 6 * len(label)
        top = max(0, y1 - size - 2)
        draw.rectangle((x1, top, x1 + size, top + size), fill=color)
        draw.text((x1 + 3, top + 1), label, fill="white")
    out = args.output.expanduser() if args.output else src.with_name(src.stem + ".boxes.png")
    image.save(out)
    print(f"wrote {out} ({len(boxes)} boxes)")


if __name__ == "__main__":
    main()
