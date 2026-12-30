#!/usr/bin/env python3
"""Extract slide titles, text, images and speaker notes from a .pptx into JSON plus an assets/ folder.

Feeds the content step when converting a PowerPoint deck to an HTML deck. Slide order is preserved.
Requires: python3 -m pip install python-pptx
Exit codes: 0 ok, 1 file missing, 2 missing dependency or not a .pptx, 3 extraction failed.
"""
from __future__ import annotations

import argparse
import json
import os
import sys


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("pptx", help="Input .pptx")
    ap.add_argument("out_dir", nargs="?", default=".", help="Output directory (default: current)")
    args = ap.parse_args()
    if not os.path.isfile(args.pptx):
        print(f"Error: file not found: {args.pptx}", file=sys.stderr)
        return 1
    if not args.pptx.lower().endswith(".pptx"):
        print("Error: only .pptx is supported (save .ppt as .pptx first)", file=sys.stderr)
        return 2
    try:
        from pptx import Presentation
        from pptx.enum.shapes import MSO_SHAPE_TYPE
    except ImportError:
        print("Missing dependency: python3 -m pip install python-pptx", file=sys.stderr)
        return 2
    assets = os.path.join(args.out_dir, "assets")
    os.makedirs(assets, exist_ok=True)
    try:
        prs = Presentation(args.pptx)
        slides = []
        for num, slide in enumerate(prs.slides, start=1):
            item = {"number": num, "title": "", "text": [], "images": [], "notes": ""}
            title_shape = slide.shapes.title
            for shape in slide.shapes:
                if shape.has_text_frame and shape.text_frame.text.strip():
                    if title_shape is not None and shape.shape_id == title_shape.shape_id:
                        item["title"] = shape.text_frame.text.strip()
                    else:
                        item["text"].append(shape.text_frame.text.strip())
                if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
                    name = f"slide{num}_img{len(item['images']) + 1}.{shape.image.ext}"
                    with open(os.path.join(assets, name), "wb") as fh:
                        fh.write(shape.image.blob)
                    item["images"].append(f"assets/{name}")
            if slide.has_notes_slide:
                item["notes"] = slide.notes_slide.notes_text_frame.text.strip()
            slides.append(item)
        path = os.path.join(args.out_dir, "extracted-slides.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(slides, fh, ensure_ascii=False, indent=2)
    except Exception as exc:
        print(f"Error: extraction failed: {exc}", file=sys.stderr)
        return 3
    print(json.dumps({"output": path, "slides": len(slides)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
