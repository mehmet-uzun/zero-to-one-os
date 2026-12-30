#!/usr/bin/env python3
"""Fill a NON-fillable PDF form by adding FreeText annotations from fields.json.

Same fields.json as pdf_check_boxes.py. The coordinate system is auto-detected per page:
pdf_width/pdf_height means PDF points with origin top-left (as in pdf_form_structure.py);
image_width/image_height means pixel coordinates of a rendered page image (scaled to points).
Run pdf_check_boxes.py first. Verify afterwards by rendering the output pages.
"""
from __future__ import annotations

import argparse
import json
import sys

import _common


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("pdf", help="Input PDF")
    parser.add_argument("fields", help="fields.json")
    parser.add_argument("-o", "--output", required=True, help="Output PDF")
    parser.add_argument("--password", help="Password for encrypted PDFs")
    args = parser.parse_args()
    _common.require_files(args.pdf, args.fields)
    try:
        from pypdf import PdfReader, PdfWriter
        from pypdf.annotations import FreeText
    except ImportError:
        print("Missing dependency: python3 -m pip install pypdf", file=sys.stderr)
        return _common.EXIT_INVALID
    try:
        with open(args.fields, encoding="utf-8") as fh:
            data = json.load(fh)
        page_meta = {p["page_number"]: p for p in data["pages"]}
        fields = data["form_fields"]
    except (ValueError, KeyError) as exc:
        print(f"Error: invalid fields.json: {exc}", file=sys.stderr)
        return _common.EXIT_INVALID

    reader = PdfReader(args.pdf)
    if reader.is_encrypted and (args.password is None or not reader.decrypt(args.password)):
        print("Error: input is encrypted; pass --password", file=sys.stderr)
        return _common.EXIT_PROCESSING
    writer = PdfWriter()
    writer.append(reader)

    added = 0
    for f in fields:
        text = (f.get("entry_text") or {}).get("text")
        if not text:
            continue
        num = f["page_number"]
        meta = page_meta.get(num)
        if meta is None or not 1 <= num <= len(writer.pages):
            print(f"Error: page {num} not described or out of range", file=sys.stderr)
            return _common.EXIT_INVALID
        page = writer.pages[num - 1]
        pw, ph = float(page.mediabox.width), float(page.mediabox.height)
        x0, top, x1, bottom = f["entry_bounding_box"]
        if "image_width" in meta:
            sx, sy = pw / meta["image_width"], ph / meta["image_height"]
            x0, x1, top, bottom = x0 * sx, x1 * sx, top * sy, bottom * sy
        size = (f.get("entry_text") or {}).get("font_size", 14)
        rect = (x0, ph - bottom, x1, ph - top)  # flip to bottom-left origin
        ann = FreeText(text=str(text), rect=rect, font="Helvetica", font_size=f"{size}pt",
                       font_color="000000", border_color=None, background_color=None)
        writer.add_annotation(page_number=num - 1, annotation=ann)
        added += 1
    with open(args.output, "wb") as fh:
        writer.write(fh)
    print(json.dumps({"output": args.output, "annotations": added}))
    return _common.EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
