#!/usr/bin/env python3
"""Render a .docx (or .dotx/.doc/.odt) to PNG pages for visual checks.

Pipeline: soffice -> PDF (fallback: soffice -> ODT -> PDF), then pdftoppm -> PNG.
Each run uses an isolated LibreOffice profile, so concurrent runs do not collide.
The DPI is derived from the page size in word/document.xml (w:pgSz, twips) so the
longest side lands near the target pixel size; override with --dpi.

Usage:
  python scripts/render_docx.py report.docx
  python scripts/render_docx.py report.docx --output-dir pages --width 1600 --height 2000
  python scripts/render_docx.py report.docx --dpi 110

Output: <output-dir>/page-<N>.png (default output dir: folder named after the file).
Requires: LibreOffice (soffice) and Poppler (pdftoppm). Exit 1 with a message if missing.
Headless rendering approximates Word; fonts missing on this machine are substituted.
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from office.soffice import run_soffice  # noqa: E402

TWIPS_PER_INCH = 1440
W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def need_tools() -> None:
    missing = [t for t in ("soffice", "pdftoppm") if shutil.which(t) is None]
    if missing:
        raise RuntimeError("missing required tool(s): " + ", ".join(missing)
                           + " (install LibreOffice and Poppler)")


def dpi_from_docx(path: Path, max_w: int, max_h: int) -> int:
    with ZipFile(path) as zf:
        root = ET.fromstring(zf.read("word/document.xml"))
    sect = root.find(f".//{{{W_NS}}}sectPr")
    pg = sect.find(f"{{{W_NS}}}pgSz") if sect is not None else None
    if pg is None:
        raise RuntimeError("page size (w:pgSz) not found")
    w = int(pg.get(f"{{{W_NS}}}w") or 0) / TWIPS_PER_INCH
    h = int(pg.get(f"{{{W_NS}}}h") or 0) / TWIPS_PER_INCH
    if w <= 0 or h <= 0:
        raise RuntimeError("invalid page size")
    return round(min(max_w / w, max_h / h))


def convert_pdf(src: Path, outdir: Path) -> Path | None:
    pdf = outdir / (src.stem + ".pdf")
    run_soffice(["--invisible", "--headless", "--norestore", "--convert-to", "pdf",
                 "--outdir", str(outdir), str(src)],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
    if pdf.exists():
        return pdf
    run_soffice(["--invisible", "--headless", "--norestore", "--convert-to", "odt",
                 "--outdir", str(outdir), str(src)],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
    odt = outdir / (src.stem + ".odt")
    if odt.exists():
        run_soffice(["--invisible", "--headless", "--norestore", "--convert-to", "pdf",
                     "--outdir", str(outdir), str(odt)],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        if pdf.exists():
            return pdf
    return None


def pdf_page_dpi(pdf: Path, max_w: int, max_h: int) -> int:
    out = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True, check=False).stdout
    m = re.search(r"Page size:\s*([\d.]+)\s*x\s*([\d.]+)\s*pts", out)
    if not m:
        return 100
    w, h = float(m.group(1)) / 72, float(m.group(2)) / 72
    return round(min(max_w / w, max_h / h))


def render(src: Path, out_dir: Path, dpi: int | None, max_w: int, max_h: int) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="render_docx_") as tmp:
        tmpdir = Path(tmp)
        pdf = convert_pdf(src, tmpdir)
        if pdf is None:
            raise RuntimeError("could not produce a PDF (direct and ODT fallback both failed)")
        if dpi is None:
            try:
                if src.suffix.lower() in (".docx", ".docm", ".dotx", ".dotm"):
                    dpi = dpi_from_docx(src, max_w, max_h)
                else:
                    raise RuntimeError("not an OOXML container")
            except Exception:
                dpi = pdf_page_dpi(pdf, max_w, max_h)
        subprocess.run(["pdftoppm", "-png", "-r", str(dpi), str(pdf), str(tmpdir / "page")],
                       check=True)
        pages = sorted(tmpdir.glob("page-*.png"), key=lambda p: int(p.stem.split("-")[-1]))
        result = []
        for p in pages:
            dest = out_dir / f"page-{int(p.stem.split('-')[-1])}.png"
            shutil.move(str(p), dest)
            result.append(dest)
        return result


def main() -> int:
    ap = argparse.ArgumentParser(description="Render a .docx to PNG pages.")
    ap.add_argument("input", help="input .docx (or .dotx/.doc/.odt)")
    ap.add_argument("--output-dir", default=None, help="output directory (default: next to the input)")
    ap.add_argument("--width", type=int, default=1600, help="max width in px (default 1600)")
    ap.add_argument("--height", type=int, default=2000, help="max height in px (default 2000)")
    ap.add_argument("--dpi", type=int, default=None, help="override the computed DPI")
    args = ap.parse_args()
    src = Path(args.input).expanduser().resolve()
    if not src.is_file():
        print(f"error: not a file: {src}", file=sys.stderr)
        return 1
    out_dir = Path(args.output_dir).expanduser().resolve() if args.output_dir else src.with_suffix("")
    try:
        need_tools()
        pages = render(src, out_dir, args.dpi, args.width, args.height)
    except (RuntimeError, subprocess.CalledProcessError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    for p in pages:
        print(p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
