#!/usr/bin/env python3
"""asset_manifest.py - non-overwriting versioned paths and a hashed image manifest.

Standard library only. The manifest is a JSON file next to the assets; every
entry stores relative paths, SHA-256 of the output and of each input, the
SHA-256 of the normalized prompt, dimensions, provider, model, parameters and
cost. Writes are atomic (temp file + rename). Raw prompts are stored only with
--store-prompt, so a private brief does not end up in a committed manifest.

Subcommands:
  next-path  print the next free '<stem>-vNNN.<ext>' path in a directory
  add        hash a file and append an entry to the manifest
  verify     check that every entry's file exists and still matches its hash
  cost       sum recorded cost by provider and model

Optional cost ledger: set IMAGE_COST_LEDGER=/path/costs.jsonl (or --ledger) and
every `add` with --cost also appends one JSON line there.

Examples:
  python3 asset_manifest.py next-path --dir assets/img --stem hero --ext png
  python3 asset_manifest.py add --manifest assets/img/manifest.json \
      --file assets/img/hero-v002.png --provider local-diffusion --model sdxl \
      --params '{"size": "1536x1024", "seed": 42}' --cost 0 --prompt-file prompt.txt \
      --input refs/style.png:style-reference --status final --use-case photorealistic-natural
  python3 asset_manifest.py add --manifest assets/img/manifest.json --file assets/img/hero-v003.png \
      --candidate-json runs/r1/t1/hero-a-v001.png.json   # workspace copy of a worker candidate
  python3 asset_manifest.py verify --manifest assets/img/manifest.json
  python3 asset_manifest.py cost --manifest assets/img/manifest.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import struct
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

SAFE_STEM = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,120}$")
STATUSES = ("draft", "candidate", "final", "rejected", "rerender")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def normalize_prompt(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip())


def sha256_text(text: str) -> str:
    return hashlib.sha256(normalize_prompt(text).encode("utf-8")).hexdigest()


def image_info(path: Path) -> Tuple[Optional[str], Optional[int], Optional[int]]:
    """Return (format, width, height) for PNG, JPEG, GIF and WebP using only the stdlib."""
    with path.open("rb") as fh:
        head = fh.read(64)
        if head.startswith(b"\x89PNG\r\n\x1a\n") and head[12:16] == b"IHDR":
            w, h = struct.unpack(">II", head[16:24])
            return "png", w, h
        if head[:6] in (b"GIF87a", b"GIF89a"):
            w, h = struct.unpack("<HH", head[6:10])
            return "gif", w, h
        if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
            chunk = head[12:16]
            if chunk == b"VP8X":
                w = 1 + int.from_bytes(head[24:27], "little")
                h = 1 + int.from_bytes(head[27:30], "little")
                return "webp", w, h
            if chunk == b"VP8 ":
                w, h = struct.unpack("<HH", head[26:30])
                return "webp", w & 0x3FFF, h & 0x3FFF
            if chunk == b"VP8L":
                b = head[21:25]
                w = 1 + (((b[1] & 0x3F) << 8) | b[0])
                h = 1 + (((b[3] & 0x0F) << 10) | (b[2] << 2) | ((b[1] & 0xC0) >> 6))
                return "webp", w, h
            return "webp", None, None
        if head[:2] == b"\xff\xd8":
            fh.seek(2)
            while True:
                marker = fh.read(2)
                if len(marker) < 2 or marker[0] != 0xFF:
                    return "jpeg", None, None
                code = marker[1]
                if code in (0xD8, 0x01) or 0xD0 <= code <= 0xD7:
                    continue
                seg_len = struct.unpack(">H", fh.read(2))[0]
                if code in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                    fh.read(1)
                    h, w = struct.unpack(">HH", fh.read(4))
                    return "jpeg", w, h
                fh.seek(seg_len - 2, 1)
        if head.lstrip().startswith(b"<svg") or b"<svg" in head:
            return "svg", None, None
    return None, None, None


def next_path(directory: Path, stem: str, ext: str) -> Path:
    if not SAFE_STEM.match(stem):
        raise ValueError(f"unsafe stem: {stem!r} (letters, digits, . _ - only)")
    ext = ext.lstrip(".").lower()
    if not re.fullmatch(r"[a-z0-9]{2,5}", ext):
        raise ValueError(f"unsafe extension: {ext!r}")
    pattern = re.compile(rf"^{re.escape(stem)}-v(\d{{3,}})\.[A-Za-z0-9]+$")
    highest = 0
    if directory.is_dir():
        for child in directory.iterdir():
            m = pattern.match(child.name)
            if m:
                highest = max(highest, int(m.group(1)))
    return directory / f"{stem}-v{highest + 1:03d}.{ext}"


def load_manifest(path: Path) -> Dict:
    if not path.exists():
        return {"schema": 1, "entries": []}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("entries"), list):
        raise ValueError(f"not a manifest: {path}")
    return data


def atomic_write_json(path: Path, data: Dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".manifest-", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2, ensure_ascii=False, sort_keys=True)
            fh.write("\n")
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def rel_to(path: Path, base: Path) -> str:
    try:
        return os.path.relpath(path.resolve(), base.resolve())
    except ValueError:  # different drives on Windows
        return path.name


def cmd_add(args: argparse.Namespace) -> int:
    manifest_path: Path = args.manifest
    base = manifest_path.parent
    entry: Dict = {}
    cand: Dict = {}
    if args.candidate_json:
        cand = json.loads(Path(args.candidate_json).read_text(encoding="utf-8"))
        for key in ("provider", "model", "cost", "currency", "prompt_sha256", "params", "run_id", "task_id"):
            if cand.get(key) is not None:
                entry[key] = cand[key]
        if args.file:  # a copy of the candidate inside the workspace
            file_path = args.file
        else:
            cand_path = Path(cand["path"])
            if not cand_path.is_absolute() and not cand_path.exists():
                cand_path = Path(args.candidate_json).parent / cand_path.name
            file_path = cand_path
    else:
        if not args.file:
            print("FAIL --file or --candidate-json is required", file=sys.stderr)
            return 2
        file_path = args.file
    if not file_path.is_file():
        print(f"FAIL file does not exist: {file_path}", file=sys.stderr)
        return 1

    digest = sha256_file(file_path)
    if cand.get("sha256") and cand["sha256"] != digest:
        print(f"FAIL {file_path} does not match the candidate's hash; copy again", file=sys.stderr)
        return 1
    fmt, width, height = image_info(file_path)
    entry.update({
        "path": rel_to(file_path, base),
        "sha256": digest,
        "bytes": file_path.stat().st_size,
        "format": fmt,
        "width": width,
        "height": height,
        "status": args.status,
        "created_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
    })
    for key in ("provider", "model", "currency", "use_case", "note", "prompt_summary", "supersedes"):
        value = getattr(args, key, None)
        if value is not None:
            entry[key] = value
    if args.cost is not None:
        entry["cost"] = args.cost
        entry.setdefault("currency", "USD")
    if args.params:
        try:
            entry["params"] = json.loads(args.params)
        except json.JSONDecodeError as exc:
            print(f"FAIL --params is not valid JSON: {exc}", file=sys.stderr)
            return 2
    prompt = None
    if args.prompt_file:
        prompt = Path(args.prompt_file).read_text(encoding="utf-8")
    elif args.prompt is not None:
        prompt = args.prompt
    if prompt is not None:
        entry["prompt_sha256"] = sha256_text(prompt)
        if args.store_prompt:
            entry["prompt"] = normalize_prompt(prompt)
    inputs = []
    for spec in args.input:
        path_str, _, role = spec.rpartition(":")
        if not path_str:
            path_str, role = spec, "reference"
        p = Path(path_str)
        if not p.is_file():
            print(f"FAIL input does not exist: {p}", file=sys.stderr)
            return 1
        inputs.append({"path": rel_to(p, base), "role": role, "sha256": sha256_file(p)})
    if inputs:
        entry["inputs"] = inputs

    data = load_manifest(manifest_path)
    if any(e.get("sha256") == entry["sha256"] and e.get("path") == entry["path"] for e in data["entries"]):
        print(f"SKIP already recorded: {entry['path']}")
        return 0
    data["entries"].append(entry)
    atomic_write_json(manifest_path, data)

    ledger = args.ledger or os.environ.get("IMAGE_COST_LEDGER")
    if ledger and "cost" in entry:
        line = {k: entry.get(k) for k in ("created_utc", "provider", "model", "cost", "currency", "sha256")}
        lp = Path(os.path.expanduser(ledger))
        lp.parent.mkdir(parents=True, exist_ok=True)
        with lp.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(line, sort_keys=True) + "\n")
    print(json.dumps({"added": entry["path"], "sha256": entry["sha256"], "width": width, "height": height}))
    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    data = load_manifest(args.manifest)
    base = args.manifest.parent
    failures: List[str] = []
    for e in data["entries"]:
        p = Path(e["path"])
        if p.is_absolute():
            failures.append(f"absolute path stored: {e['path']}")
            continue
        full = base / p
        if not full.is_file():
            failures.append(f"missing: {e['path']}")
        elif sha256_file(full) != e.get("sha256"):
            failures.append(f"hash mismatch (file changed after recording): {e['path']}")
        for inp in e.get("inputs", []):
            ip = base / inp["path"]
            if ip.is_file() and sha256_file(ip) != inp.get("sha256"):
                failures.append(f"input changed since recording: {inp['path']}")
    for f in failures:
        print(f"FAIL {f}")
    if not failures:
        print(f"PASS {len(data['entries'])} entries")
    return 1 if failures else 0


def cmd_cost(args: argparse.Namespace) -> int:
    data = load_manifest(args.manifest)
    totals: Dict[str, Dict] = {}
    unknown = 0
    for e in data["entries"]:
        key = f"{e.get('provider', '?')}/{e.get('model', '?')}"
        t = totals.setdefault(key, {"count": 0, "cost": 0.0, "currency": e.get("currency", "USD")})
        t["count"] += 1
        if isinstance(e.get("cost"), (int, float)):
            t["cost"] = round(t["cost"] + float(e["cost"]), 6)
        else:
            unknown += 1
    grand = round(sum(t["cost"] for t in totals.values()), 6)
    print(json.dumps({"by_model": totals, "total": grand, "entries_without_cost": unknown}, indent=2, sort_keys=True))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Versioned paths and a hashed manifest for generated images.")
    sub = p.add_subparsers(dest="command", required=True)

    n = sub.add_parser("next-path", help="print the next free <stem>-vNNN.<ext> path")
    n.add_argument("--dir", type=Path, required=True)
    n.add_argument("--stem", required=True)
    n.add_argument("--ext", default="png")

    a = sub.add_parser("add", help="hash a file and append it to the manifest")
    a.add_argument("--manifest", type=Path, required=True)
    a.add_argument("--file", type=Path)
    a.add_argument("--candidate-json",
                   help="sidecar JSON from the image-generation-worker save script; with --file, the "
                        "file must be a byte-identical copy of the candidate")
    a.add_argument("--provider")
    a.add_argument("--model")
    a.add_argument("--params", help="JSON object of generation parameters (size, seed, quality, ...)")
    a.add_argument("--cost", type=float)
    a.add_argument("--currency")
    a.add_argument("--prompt", help="prompt text (hashed; stored only with --store-prompt)")
    a.add_argument("--prompt-file")
    a.add_argument("--store-prompt", action="store_true", help="also store the normalized prompt text")
    a.add_argument("--prompt-summary", help="short redacted description safe to commit")
    a.add_argument("--input", action="append", default=[], help="path:role, e.g. ref.png:style-reference")
    a.add_argument("--status", choices=STATUSES, default="final")
    a.add_argument("--use-case", dest="use_case")
    a.add_argument("--supersedes", help="relative path of the version this one replaces")
    a.add_argument("--note")
    a.add_argument("--ledger", help="JSONL cost ledger (default: $IMAGE_COST_LEDGER if set)")

    v = sub.add_parser("verify", help="check files exist and hashes match")
    v.add_argument("--manifest", type=Path, required=True)

    c = sub.add_parser("cost", help="sum recorded cost")
    c.add_argument("--manifest", type=Path, required=True)
    return p


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "next-path":
            print(next_path(args.dir, args.stem, args.ext))
            return 0
        if args.command == "add":
            return cmd_add(args)
        if args.command == "verify":
            return cmd_verify(args)
        return cmd_cost(args)
    except (ValueError, json.JSONDecodeError, OSError) as exc:
        print(f"FAIL {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
