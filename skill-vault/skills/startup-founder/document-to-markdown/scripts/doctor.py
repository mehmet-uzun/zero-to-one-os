#!/usr/bin/env python3
"""Report which document engines and system tools are installed (no network, no plugin loading).

Usage: python3 doctor.py [FILE] [--json]
Exit codes: 0 default engine ready, 4 default engine (markitdown) missing.
"""
from __future__ import annotations

import argparse
import json
import platform
import shutil
import sys
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

TARGET_MARKITDOWN = "0.1.8"
PY_PACKAGES = ("markitdown", "docling", "liteparse", "pypdf", "pdfminer.six", "pdfplumber", "pymupdf", "mineru")
TOOLS = ("docling", "lit", "mineru", "soffice", "tesseract", "pdftotext", "pdfinfo", "pandoc", "ocrmypdf", "exiftool")

HINTS = {
    "markitdown": 'uv pip install "markitdown[pdf,docx,pptx,xlsx]==0.1.8"',
    "docling": "uv pip install docling   (heavy: pulls torch; pin the version you verify)",
    "liteparse": 'uv pip install "liteparse==2.15.0"',
    "mineru": 'uv tool install "mineru>=4.0,<5"   (local engine; after install run: mineru telemetry disable)',
    "pypdf": "uv pip install pypdf   (needed for per-page markers on PDFs)",
    "soffice": "install LibreOffice (legacy .doc/.xls/.ppt, ODF, RTF)",
    "tesseract": "install Tesseract (local OCR)",
    "ocrmypdf": "install ocrmypdf (adds a text layer to a scanned PDF locally)",
    "pandoc": "install pandoc (EPUB, RTF fallback)",
    "exiftool": "install ExifTool (image metadata for markitdown)",
}

LEGACY = {".doc", ".xls", ".ppt", ".rtf", ".odt", ".ods", ".odp", ".pps", ".pot"}
IMAGES = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp", ".gif"}


def pkg(name: str):
    try:
        return version(name)
    except PackageNotFoundError:
        return None


def advise(path: Path, py: dict, tools: dict) -> list[str]:
    ext = path.suffix.lower()
    out = []
    if ext == ".pdf":
        out.append("PDF: markitdown first; escalate to docling (standard, then OCR) if empty, garbled or repeated.")
        if not py.get("pypdf"):
            out.append("pypdf missing: page markers will not be per page. " + HINTS["pypdf"])
    elif ext in LEGACY:
        if tools.get("soffice") or py.get("docling"):
            out.append("Legacy format: convert through docling or LibreOffice (soffice --headless --convert-to docx).")
        else:
            out.append("Legacy format needs a converter. " + HINTS["soffice"])
    elif ext in IMAGES:
        if tools.get("tesseract") or py.get("docling") or py.get("liteparse"):
            out.append("Image: OCR through docling (OCR mode) or liteparse.")
        else:
            out.append("Image needs a local OCR engine. " + HINTS["tesseract"] + " or " + HINTS["docling"])
    elif ext == ".epub":
        out.append("EPUB: markitdown handles it; pandoc is the fallback.")
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("file", nargs="?", type=Path)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    py = {n: pkg(n) for n in PY_PACKAGES}
    tools = {t: shutil.which(t) for t in TOOLS}
    report = {
        "python": platform.python_version(),
        "markitdown_target": TARGET_MARKITDOWN,
        "python_packages": py,
        "tools": tools,
        "missing_hints": {k: v for k, v in HINTS.items() if not (py.get(k) or tools.get(k))},
        "advice": advise(args.file, py, tools) if args.file else [],
    }
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"python {report['python']}")
        for n, v in py.items():
            print(f"  py   {n:14} {v or 'not installed'}")
        for t, p in tools.items():
            print(f"  tool {t:14} {p or 'not found'}")
        mv = py.get("markitdown")
        if mv and mv != TARGET_MARKITDOWN:
            print(f"note: markitdown {mv} installed, skill verified against {TARGET_MARKITDOWN}")
        for k, v in report["missing_hints"].items():
            print(f"hint {k}: {v}")
        for a in report["advice"]:
            print("advice:", a)
    return 0 if py.get("markitdown") else 4


if __name__ == "__main__":
    sys.exit(main())
