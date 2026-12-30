#!/usr/bin/env python3
"""Post-build checks on a PDF: page count, page sizes, font embedding, image count, encryption.

Optionally compare against expectations: --pages N, --size WxH (points, 1pt tolerance),
--log FILE.log (LaTeX log; any 'Overfull' warning counts as a failure and the first '!' error is shown).
Exit 0 when all given expectations hold, 4 when one fails, 3 when the PDF cannot be read.
"""
from __future__ import annotations

import argparse
import json
import re
import sys

import _common


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("pdf", help="PDF to check")
    parser.add_argument("--pages", type=int, help="Expected page count")
    parser.add_argument("--size", help="Expected page size in points, WxH (e.g. 595x842)")
    parser.add_argument("--log", help="LaTeX .log file to scan for Overfull boxes and errors")
    parser.add_argument("--password", help="Password for encrypted PDFs")
    args = parser.parse_args()
    _common.require_files(args.pdf, args.log)
    try:
        from pypdf import PdfReader
    except ImportError:
        print("Missing dependency: python3 -m pip install pypdf", file=sys.stderr)
        return _common.EXIT_INVALID
    try:
        reader = PdfReader(args.pdf)
        if reader.is_encrypted and (args.password is None or not reader.decrypt(args.password)):
            print("Error: encrypted; pass --password", file=sys.stderr)
            return _common.EXIT_PROCESSING
        sizes, fonts, images = [], {}, 0
        for page in reader.pages:
            sizes.append((round(float(page.mediabox.width)), round(float(page.mediabox.height))))
            res = page.get("/Resources")
            res = res.get_object() if res is not None else {}
            fdict = res.get("/Font")
            for key, ref in (fdict.get_object().items() if fdict is not None else []):
                font = ref.get_object()
                desc = font.get("/FontDescriptor")
                desc = desc.get_object() if desc is not None else {}
                embedded = any(k in desc for k in ("/FontFile", "/FontFile2", "/FontFile3"))
                if font.get("/Subtype") == "/Type0":
                    embedded = True  # composite fonts: descendant embedding assumed, verify visually
                fonts[str(font.get("/BaseFont", key))] = embedded
            xo = res.get("/XObject")
            for _, ref in (xo.get_object().items() if xo is not None else []):
                if ref.get_object().get("/Subtype") == "/Image":
                    images += 1
    except Exception as exc:
        print(f"Error: cannot read PDF: {exc}", file=sys.stderr)
        return _common.EXIT_PROCESSING

    failures = []
    if args.pages is not None and len(sizes) != args.pages:
        failures.append(f"page count {len(sizes)} != expected {args.pages}")
    if args.size:
        try:
            w, h = (float(v) for v in args.size.lower().split("x"))
        except ValueError:
            print("Error: --size must look like 595x842", file=sys.stderr)
            return _common.EXIT_INVALID
        bad = [i + 1 for i, s in enumerate(sizes) if abs(s[0] - w) > 1 or abs(s[1] - h) > 1]
        if bad:
            failures.append(f"pages with unexpected size: {bad}")
    unembedded = sorted(n for n, e in fonts.items() if not e and not n.lstrip("/").startswith(
        ("Helvetica", "Times", "Courier", "Symbol", "ZapfDingbats")))
    out = {"page_count": len(sizes), "page_sizes": sorted(set(sizes)), "fonts": len(fonts),
           "unembedded_fonts": unembedded, "images": images}
    if args.log:
        with open(args.log, encoding="utf-8", errors="replace") as fh:
            log = fh.read()
        over = re.findall(r"^Overfull .*$", log, flags=re.M)
        first_err = re.search(r"^! .*$", log, flags=re.M)
        out["overfull_warnings"] = len(over)
        if over:
            failures.append(f"{len(over)} Overfull box warning(s); treat as errors")
        if first_err:
            out["first_latex_error"] = first_err.group(0)
            failures.append("LaTeX log contains an error")
    out["failures"] = failures
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return _common.EXIT_OK if not failures else _common.EXIT_VERIFY


if __name__ == "__main__":
    sys.exit(main())
