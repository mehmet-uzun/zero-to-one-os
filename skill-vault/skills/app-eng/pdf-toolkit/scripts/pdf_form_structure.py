#!/usr/bin/env python3
"""Extract labels, horizontal lines and checkbox squares with exact coordinates from a PDF page set.

Use for non-fillable forms (no AcroForm fields). Coordinates are PDF points with the
origin at the TOP-left of the page (pdfplumber convention), y grows downward.
Output JSON: {"pages": [{"page_number", "pdf_width", "pdf_height"}], "labels": [...],
"lines": [...], "checkboxes": [...], "row_boundaries": [...]}.
Few or no labels means a scanned page: use the visual-estimation path instead.
"""
from __future__ import annotations

import argparse
import json
import sys

import _common


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("pdf", help="Input PDF")
    parser.add_argument("-o", "--output", help="Write JSON here (default stdout)")
    parser.add_argument("--password", help="Password for encrypted PDFs")
    args = parser.parse_args()
    _common.require_files(args.pdf)
    try:
        import pdfplumber
    except ImportError:
        print("Missing dependency: python3 -m pip install pdfplumber", file=sys.stderr)
        return _common.EXIT_INVALID

    out = {"pages": [], "labels": [], "lines": [], "checkboxes": [], "row_boundaries": []}
    try:
        with pdfplumber.open(args.pdf, password=args.password) as pdf:
            for num, page in enumerate(pdf.pages, start=1):
                out["pages"].append({"page_number": num, "pdf_width": float(page.width),
                                     "pdf_height": float(page.height)})
                for w in page.extract_words(keep_blank_chars=False, use_text_flow=False):
                    out["labels"].append({"page_number": num, "text": w["text"],
                                          "x0": round(w["x0"], 2), "top": round(w["top"], 2),
                                          "x1": round(w["x1"], 2), "bottom": round(w["bottom"], 2)})
                for ln in page.lines:
                    if abs(ln["top"] - ln["bottom"]) < 1.0:
                        out["lines"].append({"page_number": num, "x0": round(ln["x0"], 2),
                                             "x1": round(ln["x1"], 2), "y": round(ln["top"], 2)})
                for r in list(page.rects) + list(page.curves):
                    w, h = r["x1"] - r["x0"], r["bottom"] - r["top"]
                    if 4 <= w <= 20 and 4 <= h <= 20 and abs(w - h) <= 2:
                        out["checkboxes"].append({"page_number": num, "x0": round(r["x0"], 2),
                                                  "top": round(r["top"], 2), "x1": round(r["x1"], 2),
                                                  "bottom": round(r["bottom"], 2),
                                                  "center_x": round((r["x0"] + r["x1"]) / 2, 2),
                                                  "center_y": round((r["top"] + r["bottom"]) / 2, 2)})
                ys = sorted({l["y"] for l in out["lines"] if l["page_number"] == num})
                for a, b in zip(ys, ys[1:]):
                    out["row_boundaries"].append({"page_number": num, "top": a, "bottom": b})
    except Exception as exc:
        print(f"Error: cannot read PDF: {exc}", file=sys.stderr)
        return _common.EXIT_PROCESSING

    out["note"] = ("labels found" if out["labels"] else
                   "no text labels: likely scanned, use visual estimation (render pages to PNG)")
    text = json.dumps(out, ensure_ascii=False, indent=2)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
        print(json.dumps({"output": args.output, "labels": len(out["labels"]),
                          "lines": len(out["lines"]), "checkboxes": len(out["checkboxes"])}))
    else:
        print(text)
    return _common.EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
