#!/usr/bin/env python3
"""Convert ONE trusted local file to page-marked Markdown with a local-first engine ladder.

Ladder (engine=auto): markitdown -> docling standard -> docling OCR. VLM only with --allow-vlm.
Writes the Markdown to a file (never to stdout) plus <out>.manifest.json and prints one summary line.

Exit codes: 0 ok, 1 not converted, 2 usage, 3 OCR needed but unavailable, 4 engine missing.
Requirements: Python 3.10+, markitdown (pinned). Optional: pypdf (page markers), docling CLI.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

EXTERNAL_EXT = {".mp3", ".wav", ".m4a", ".mp4"}  # markitdown audio extras call a cloud speech service
URL_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*://")
OK, FAILED, USAGE, NEED_OCR, MISSING = 0, 1, 2, 3, 4


class Fail(Exception):
    def __init__(self, code: int, msg: str):
        super().__init__(msg)
        self.code, self.msg = code, msg


def pkg_version(name: str) -> str | None:
    try:
        return version(name)
    except PackageNotFoundError:
        return None


def validate(path_str: str, max_bytes: int, allow_external: bool) -> Path:
    if URL_RE.match(path_str):
        raise Fail(USAGE, "URLs are not accepted here; fetch the file first (see web-page-fetch)")
    p = Path(path_str)
    if p.is_symlink():
        raise Fail(USAGE, "symbolic links are refused")
    if not p.is_file():
        raise Fail(USAGE, f"not a regular file: {path_str}")
    if p.suffix.lower() in EXTERNAL_EXT and not allow_external:
        raise Fail(USAGE, f"{p.suffix} may use an external transcription service; pass --allow-external-services after user approval")
    size = p.stat().st_size
    if size > max_bytes:
        raise Fail(USAGE, f"file exceeds byte limit ({size} > {max_bytes})")
    return p.resolve()


def pdf_page_count(path: Path) -> int | None:
    if path.suffix.lower() != ".pdf":
        return None
    try:
        from pypdf import PdfReader
        return len(PdfReader(str(path)).pages)
    except Exception:
        return None


# ---------- engines ----------

def engine_markitdown(path: Path, page_markers: bool) -> tuple[str, dict]:
    try:
        from markitdown import MarkItDown, StreamInfo
    except ImportError:
        raise Fail(MISSING, 'markitdown not installed: uv pip install "markitdown[pdf,docx,pptx,xlsx]==0.1.8"')
    conv = MarkItDown(enable_plugins=False)  # plugins run arbitrary code; keep off
    info = {"engine": "markitdown", "engine_version": pkg_version("markitdown"), "mode": "convert_local", "page_markers": False}
    if path.suffix.lower() == ".pdf" and page_markers:
        try:
            from pypdf import PdfReader, PdfWriter
            reader = PdfReader(str(path))
            parts = []
            for i, page in enumerate(reader.pages, 1):
                w = PdfWriter()
                w.add_page(page)
                buf = io.BytesIO()
                w.write(buf)
                buf.seek(0)
                res = conv.convert_stream(buf, stream_info=StreamInfo(extension=".pdf", mimetype="application/pdf"))
                parts.append(f"<!-- sayfa: {i} -->\n\n{res.markdown.strip()}\n")
            info.update(mode="convert_stream per page", page_markers=True)
            return "\n".join(parts), info
        except ImportError:
            info["warning"] = "pypdf missing: page boundaries not preserved (pip install pypdf)"
        except Exception as exc:  # encrypted or damaged: fall back to whole-file conversion
            info["warning"] = f"per-page split failed ({type(exc).__name__}); converted as one block"
    res = conv.convert_local(path)
    return res.markdown, info


def engine_native(path: Path, page_markers: bool = True) -> tuple[str, dict]:
    """Raw text layer only (no layout, no OCR). PDF input only."""
    if path.suffix.lower() != ".pdf":
        raise Fail(USAGE, "native engine supports PDF only")
    try:
        from pypdf import PdfReader
    except ImportError:
        raise Fail(MISSING, "native engine needs pypdf")
    reader = PdfReader(str(path))
    parts = [f"<!-- sayfa: {i} -->\n\n{(p.extract_text() or '').strip()}\n" for i, p in enumerate(reader.pages, 1)]
    return "\n".join(parts), {"engine": "native", "engine_version": pkg_version("pypdf"), "mode": "text layer", "page_markers": True}


def engine_docling(path: Path, mode: str) -> tuple[str, dict]:
    exe = shutil.which("docling")
    if not exe:
        raise Fail(MISSING, "docling CLI not found (heavy install; see references/engines.md)")
    cmd = [exe, str(path), "--to", "md"]
    if mode == "ocr":
        cmd.append("--force-ocr")
    elif mode == "vlm":
        cmd += ["--pipeline", "vlm"]
    elif mode != "standard":
        raise Fail(USAGE, f"unknown docling mode: {mode}")
    with tempfile.TemporaryDirectory() as tmp:
        cmd += ["--output", tmp]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=3600)
        outs = sorted(Path(tmp).glob("*.md"))
        if proc.returncode != 0 or not outs:
            raise Fail(FAILED, f"docling failed ({mode}): {proc.stderr.strip()[-300:]}")
        text = outs[0].read_text(encoding="utf-8", errors="replace")
    info = {"engine": "docling", "engine_version": pkg_version("docling"), "mode": mode, "page_markers": False,
            "warning": "docling CLI output has no per-page markers; use the SDK page_no per chunk for page citations"}
    return text, info


# ---------- quality ----------

def quality(text: str, pages: int | None) -> dict:
    stripped = text.strip()
    body = re.sub(r"<!-- sayfa: \d+ -->", "", stripped)
    lines = [l.strip() for l in body.splitlines() if len(l.strip()) > 20]
    repl = body.count("�")
    flags = []
    if not body.strip():
        flags.append("empty")
    if body and repl / max(len(body), 1) > 0.01:
        flags.append("garbled")
    if lines:
        top = max((lines.count(l) for l in set(lines)), default=0)
        if top >= 5 and top / len(lines) > 0.3:
            flags.append("repeated")
    if pages and len(body.strip()) / pages < 100:
        flags.append("scanned-suspected")
    return {"chars": len(body), "headings": len(re.findall(r"(?m)^#{1,6} ", body)),
            "tables": len(re.findall(r"(?m)^\|.*\|\s*$", body)), "flags": flags,
            "ok": not flags}


def atomic_write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp")
    tmp.write_text(content, encoding="utf-8")
    tmp.replace(path)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def convert_file(src: str, out: Path, *, engine="auto", allow_vlm=False, page_markers=True, overwrite=False,
                 max_bytes=256 * 1024 * 1024, allow_external=False) -> dict:
    path = validate(src, max_bytes, allow_external)
    if out.exists() and not overwrite:
        raise Fail(USAGE, f"output exists (use --overwrite): {out}")
    pages = pdf_page_count(path)
    attempts: list[dict] = []

    ladder: list[tuple[str, str]]
    if engine == "auto":
        ladder = [("markitdown", ""), ("docling", "standard"), ("docling", "ocr")]
        if allow_vlm:
            ladder.append(("docling", "vlm"))
    elif engine == "markitdown":
        ladder = [("markitdown", "")]
    elif engine == "docling":
        ladder = [("docling", "standard"), ("docling", "ocr")] + ([("docling", "vlm")] if allow_vlm else [])
    elif engine == "native":
        ladder = [("native", "")]
    else:
        raise Fail(USAGE, f"unknown engine: {engine}")

    results: list[tuple[str, dict, dict]] = []
    last_err: Fail | None = None
    for name, mode in ladder:
        try:
            if name == "markitdown":
                text, info = engine_markitdown(path, page_markers)
            elif name == "native":
                text, info = engine_native(path, page_markers)
            else:
                text, info = engine_docling(path, mode)
        except Fail as exc:
            attempts.append({"engine": name, "mode": mode, "error": exc.msg})
            last_err = exc
            if exc.code == USAGE:
                raise
            continue
        q = quality(text, pages)
        attempts.append({"engine": name, "mode": info.get("mode"), "flags": q["flags"]})
        results.append((text, info, q))
        if q["ok"]:
            break

    if not results:
        if last_err is not None and last_err.code == MISSING:
            raise Fail(MISSING, "; ".join(a["error"] for a in attempts if a.get("error")))
        raise Fail(FAILED, "no engine produced output: " + json.dumps(attempts))
    good = [r for r in results if r[2]["ok"]]
    text, info, q = good[0] if good else max(results, key=lambda r: r[2]["chars"])
    if not q["ok"]:
        ocr_tried = any(a["engine"] == "docling" and "error" not in a for a in attempts)
        if ("empty" in q["flags"] or "scanned-suspected" in q["flags"]) and not ocr_tried:
            raise Fail(NEED_OCR, "text layer missing or near-empty; needs an OCR engine "
                       "(docling, or ocrmypdf then re-run). Attempts: " + json.dumps(attempts))
        if "empty" in q["flags"]:
            raise Fail(FAILED, "conversion produced empty Markdown. Attempts: " + json.dumps(attempts))

    atomic_write(out, text)
    manifest = {
        "source": path.name, "source_sha256": sha256(path), "output": out.name,
        "generated_at": datetime.now(timezone.utc).isoformat(), "pages": pages,
        "quality": q, "attempts": attempts, **info,
    }
    atomic_write(out.with_name(out.name + ".manifest.json"), json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
    return manifest


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("file")
    ap.add_argument("-o", "--output", type=Path, help="default: <file>.md next to the source")
    ap.add_argument("--engine", default="auto", choices=["auto", "markitdown", "docling", "native"])
    ap.add_argument("--allow-vlm", action="store_true", help="allow the docling VLM pipeline (GPU or slow)")
    ap.add_argument("--no-page-markers", action="store_true")
    ap.add_argument("--overwrite", action="store_true")
    ap.add_argument("--allow-external-services", action="store_true")
    ap.add_argument("--max-bytes", type=int, default=256 * 1024 * 1024)
    args = ap.parse_args()
    out = args.output or Path(args.file + ".md")
    try:
        m = convert_file(args.file, out, engine=args.engine, allow_vlm=args.allow_vlm,
                         page_markers=not args.no_page_markers, overwrite=args.overwrite,
                         max_bytes=args.max_bytes, allow_external=args.allow_external_services)
    except Fail as exc:
        print(f"convert: {exc.msg}", file=sys.stderr)
        return exc.code
    print(json.dumps({"output": str(out), "engine": m["engine"], "mode": m.get("mode"), "pages": m["pages"],
                      "chars": m["quality"]["chars"], "flags": m["quality"]["flags"],
                      "page_markers": m["page_markers"], "warning": m.get("warning")}, ensure_ascii=False))
    return OK


if __name__ == "__main__":
    sys.exit(main())
