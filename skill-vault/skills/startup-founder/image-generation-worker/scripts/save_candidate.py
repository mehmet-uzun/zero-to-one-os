#!/usr/bin/env python3
"""save_candidate.py - store one generated image in a run-scoped folder and print a short JSON.

Standard library only. Keeps raw provider output (base64, long responses) out of
the conversation: the worker points this script at the file the image tool
wrote (--src) or at a file holding the base64 payload (--b64-file), and gets
back one compact JSON line with the relative path, SHA-256, size and cost.

Layout:  <runs-root>/<run-id>/<task-id>/<name>-vNNN.<ext>   (never overwritten)
Sidecar: the same path + '.json' holds the printed record for the orchestrator.

Examples:
  python3 save_candidate.py --runs-root runs --run-id r20261001 --task-id hero-a \
      --src ~/Downloads/tool-output.png --provider image-mcp --model default \
      --cost 0.04 --prompt-file runs/r20261001/hero-a/prompt.txt
  python3 save_candidate.py --runs-root runs --run-id r1 --task-id t2 \
      --b64-file runs/r1/t2/raw.b64 --consume --provider http-api --model m1
"""

from __future__ import annotations

import argparse
import base64
import binascii
import hashlib
import json
import os
import re
import struct
import sys
from pathlib import Path
from typing import Optional, Tuple

SAFE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,80}$")
MAX_BYTES = 100 * 1024 * 1024


def sniff(data: bytes) -> Tuple[Optional[str], Optional[int], Optional[int]]:
    """Return (ext, width, height) from the first bytes of an image."""
    if data.startswith(b"\x89PNG\r\n\x1a\n") and data[12:16] == b"IHDR":
        w, h = struct.unpack(">II", data[16:24])
        return "png", w, h
    if data[:6] in (b"GIF87a", b"GIF89a"):
        w, h = struct.unpack("<HH", data[6:10])
        return "gif", w, h
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        chunk = data[12:16]
        if chunk == b"VP8X":
            return "webp", 1 + int.from_bytes(data[24:27], "little"), 1 + int.from_bytes(data[27:30], "little")
        if chunk == b"VP8 ":
            w, h = struct.unpack("<HH", data[26:30])
            return "webp", w & 0x3FFF, h & 0x3FFF
        if chunk == b"VP8L":
            b = data[21:25]
            w = 1 + (((b[1] & 0x3F) << 8) | b[0])
            h = 1 + (((b[3] & 0x0F) << 10) | (b[2] << 2) | ((b[1] & 0xC0) >> 6))
            return "webp", w, h
        return "webp", None, None
    if data[:2] == b"\xff\xd8":
        i = 2
        while i + 4 <= len(data):
            if data[i] != 0xFF:
                return "jpg", None, None
            code = data[i + 1]
            if code in (0xD8, 0x01) or 0xD0 <= code <= 0xD7:
                i += 2
                continue
            seg_len = struct.unpack(">H", data[i + 2:i + 4])[0]
            if code in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                h, w = struct.unpack(">HH", data[i + 5:i + 9])
                return "jpg", w, h
            i += 2 + seg_len
        return "jpg", None, None
    return None, None, None


def decode_b64(text: str) -> bytes:
    text = text.strip()
    if text.startswith("data:"):
        _, _, text = text.partition(",")
    text = re.sub(r"\s+", "", text)
    return base64.b64decode(text, validate=True)


def normalize_prompt(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip())


def rel(path: Path) -> str:
    try:
        return os.path.relpath(path.resolve(), Path.cwd().resolve())
    except ValueError:
        return path.name


def emit(record: dict) -> int:
    print(json.dumps(record, sort_keys=True))
    return 0 if record.get("status") == "ok" else 1


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Save one generated image to a run-scoped folder.")
    p.add_argument("--runs-root", type=Path, default=Path("runs"))
    p.add_argument("--run-id", required=True)
    p.add_argument("--task-id", required=True)
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--src", type=Path, help="image file written by the image tool")
    src.add_argument("--b64-file", type=Path, help="file holding raw base64 or a data URL")
    p.add_argument("--consume", action="store_true",
                   help="delete the --b64-file after a successful decode (only inside the task folder)")
    p.add_argument("--name", help="file stem (default: task id)")
    p.add_argument("--provider")
    p.add_argument("--model")
    p.add_argument("--cost", type=float)
    p.add_argument("--currency", default="USD")
    p.add_argument("--params", help="JSON object of parameters actually sent")
    p.add_argument("--prompt", help="prompt text, hashed only")
    p.add_argument("--prompt-file", type=Path, help="prompt file, hashed only")
    args = p.parse_args(argv)

    base = {"worker": "image-generation-worker", "run_id": args.run_id, "task_id": args.task_id}
    for label, value in (("run-id", args.run_id), ("task-id", args.task_id), ("name", args.name or args.task_id)):
        if not SAFE_ID.match(value):
            return emit({**base, "status": "error", "error": f"unsafe {label}: use letters, digits, . _ -"})

    task_dir = args.runs_root / args.run_id / args.task_id
    try:
        if args.src:
            if not args.src.is_file():
                return emit({**base, "status": "error", "error": f"source file not found: {args.src.name}"})
            if args.src.stat().st_size > MAX_BYTES:
                return emit({**base, "status": "error", "error": "source larger than 100 MB"})
            data = args.src.read_bytes()
        else:
            data = decode_b64(args.b64_file.read_text(encoding="utf-8", errors="strict"))
    except (OSError, UnicodeDecodeError, binascii.Error, ValueError) as exc:
        return emit({**base, "status": "error", "error": f"could not read image payload: {exc.__class__.__name__}"})

    ext, width, height = sniff(data)
    if ext is None:
        return emit({**base, "status": "error", "error": "payload is not a PNG, JPEG, WebP or GIF image"})

    task_dir.mkdir(parents=True, exist_ok=True)
    stem = args.name or args.task_id
    pattern = re.compile(rf"^{re.escape(stem)}-v(\d{{3,}})\.[a-z]+$")
    highest = max((int(m.group(1)) for c in task_dir.iterdir() if (m := pattern.match(c.name))), default=0)
    out = task_dir / f"{stem}-v{highest + 1:03d}.{ext}"
    with out.open("xb") as fh:  # 'x' = fail instead of overwriting
        fh.write(data)

    if args.b64_file and args.consume:
        try:
            if args.b64_file.resolve().parent == task_dir.resolve():
                args.b64_file.unlink()
        except OSError:
            pass

    record = {
        **base,
        "status": "ok",
        "path": rel(out),
        "sha256": hashlib.sha256(data).hexdigest(),
        "bytes": len(data),
        "format": ext,
        "width": width,
        "height": height,
        "provider": args.provider,
        "model": args.model,
        "cost": args.cost,
        "currency": args.currency if args.cost is not None else None,
    }
    if args.params:
        try:
            record["params"] = json.loads(args.params)
        except json.JSONDecodeError:
            record["params_error"] = "params was not valid JSON"
    prompt = None
    if args.prompt_file and args.prompt_file.is_file():
        prompt = args.prompt_file.read_text(encoding="utf-8")
    elif args.prompt is not None:
        prompt = args.prompt
    if prompt is not None:
        record["prompt_sha256"] = hashlib.sha256(normalize_prompt(prompt).encode("utf-8")).hexdigest()
    sidecar = out.with_name(out.name + ".json")
    sidecar.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return emit(record)


if __name__ == "__main__":
    sys.exit(main())
