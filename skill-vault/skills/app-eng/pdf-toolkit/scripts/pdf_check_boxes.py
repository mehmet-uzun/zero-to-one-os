#!/usr/bin/env python3
"""Validate a fields.json for annotation-based form filling before writing anything.

fields.json: {"pages": [{"page_number", "pdf_width", "pdf_height"} or {"page_number",
"image_width", "image_height"}], "form_fields": [{"page_number", "description",
"label_bounding_box", "entry_bounding_box": [x0, top, x1, bottom], "entry_text":
{"text", "font_size"}}]}. Reports intersecting boxes and entry boxes too small for the font.
Exit 0 clean, 4 when any problem is found.
"""
from __future__ import annotations

import argparse
import json
import sys

import _common


def overlap(a, b):
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("fields", help="fields.json")
    args = parser.parse_args()
    _common.require_files(args.fields)
    try:
        with open(args.fields, encoding="utf-8") as fh:
            data = json.load(fh)
        fields = data["form_fields"]
    except (ValueError, KeyError) as exc:
        print(f"Error: invalid fields.json: {exc}", file=sys.stderr)
        return _common.EXIT_INVALID

    problems = []
    for i, f in enumerate(fields):
        entry = f.get("entry_bounding_box")
        label = f.get("label_bounding_box")
        name = f.get("description") or f.get("field_label") or f"field {i}"
        if not entry or len(entry) != 4 or entry[0] >= entry[2] or entry[1] >= entry[3]:
            problems.append(f"{name}: malformed entry_bounding_box")
            continue
        size = (f.get("entry_text") or {}).get("font_size", 14)
        if entry[3] - entry[1] < size * 0.9:
            problems.append(f"{name}: entry box height {entry[3]-entry[1]:.1f} too small for font size {size}")
        if label and len(label) == 4 and overlap(entry, label):
            problems.append(f"{name}: entry box overlaps its own label box")
        for j in range(i):
            g = fields[j]
            ge = g.get("entry_bounding_box")
            if g.get("page_number") == f.get("page_number") and ge and len(ge) == 4 and overlap(entry, ge):
                problems.append(f"{name}: entry box intersects '{g.get('description') or j}'")
    print(json.dumps({"ok": not problems, "fields": len(fields), "problems": problems}, ensure_ascii=False, indent=2))
    return _common.EXIT_OK if not problems else _common.EXIT_VERIFY


if __name__ == "__main__":
    sys.exit(main())
