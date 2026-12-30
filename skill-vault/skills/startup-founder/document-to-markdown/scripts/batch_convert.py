#!/usr/bin/env python3
"""Batch-convert a directory of trusted local files with convert.py (same ladder, same manifest).

Skips symlinks, never overwrites unless --overwrite, refuses audio/video (external transcription)
unless --allow-external-services, keeps relative directories, writes <name>.<ext>.md.
Exit codes: 0 all ok, 1 some failed, 2 usage.
Requirements: Python 3.10+, markitdown (see convert.py).
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import convert  # noqa: E402

DEFAULT_EXT = (".csv", ".docx", ".epub", ".htm", ".html", ".ipynb", ".jpeg", ".jpg", ".json", ".msg",
               ".pdf", ".png", ".pptx", ".txt", ".xls", ".xlsx", ".xml", ".doc", ".ppt", ".rtf", ".odt")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("input_dir", type=Path)
    ap.add_argument("output_dir", type=Path)
    ap.add_argument("--extensions", nargs="+", default=list(DEFAULT_EXT))
    ap.add_argument("-r", "--recursive", action="store_true")
    ap.add_argument("--engine", default="auto", choices=["auto", "markitdown", "docling", "native"])
    ap.add_argument("--overwrite", action="store_true")
    ap.add_argument("--allow-vlm", action="store_true")
    ap.add_argument("--allow-external-services", action="store_true")
    ap.add_argument("--max-bytes", type=int, default=256 * 1024 * 1024)
    ap.add_argument("--manifest", type=Path)
    args = ap.parse_args()

    exts = {("." + e.lstrip(".")).lower() for e in args.extensions}
    ext_net = sorted(exts & convert.EXTERNAL_EXT)
    if ext_net and not args.allow_external_services:
        ap.error(f"{', '.join(ext_net)} may use an external transcription service; pass --allow-external-services only after user approval")
    if not args.input_dir.is_dir():
        ap.error(f"input directory does not exist: {args.input_dir}")
    root = args.input_dir.resolve()
    out_root = args.output_dir.resolve()
    it = root.rglob("*") if args.recursive else root.iterdir()
    files = sorted((p for p in it if p.suffix.lower() in exts and (p.is_file() or p.is_symlink())), key=lambda p: p.as_posix())

    records = []
    for src in files:
        rel = src.relative_to(root)
        rec = {"source": rel.as_posix(), "status": "converted", "output": None, "error": None}
        out = out_root / rel.parent / f"{rel.name}.md"
        try:
            if src.is_symlink():
                rec.update(status="skipped", error="symbolic link")
            elif out.exists() and not args.overwrite:
                rec.update(status="skipped", error="output exists", output=out.relative_to(out_root).as_posix())
            else:
                m = convert.convert_file(str(src), out, engine=args.engine, allow_vlm=args.allow_vlm,
                                         overwrite=args.overwrite, max_bytes=args.max_bytes,
                                         allow_external=args.allow_external_services)
                rec.update(output=out.relative_to(out_root).as_posix(), engine=m["engine"], pages=m["pages"],
                           chars=m["quality"]["chars"], flags=m["quality"]["flags"])
        except convert.Fail as exc:
            rec.update(status="failed", error=exc.msg[:300], code=exc.code)
        except Exception as exc:  # keep the batch going
            rec.update(status="failed", error=f"{type(exc).__name__}: {exc}"[:300])
        records.append(rec)
        print(f"{rec['status']:9} {rec['source']} {rec.get('output') or rec['error'] or ''}".rstrip())

    counts = {s: sum(r["status"] == s for r in records) for s in ("converted", "skipped", "failed")}
    if args.manifest:
        args.manifest.parent.mkdir(parents=True, exist_ok=True)
        args.manifest.write_text(json.dumps({"generated_at": datetime.now(timezone.utc).isoformat(),
                                             "counts": counts, "records": records}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Summary: {counts['converted']} converted, {counts['skipped']} skipped, {counts['failed']} failed")
    return 1 if counts["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
