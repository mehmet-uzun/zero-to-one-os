#!/usr/bin/env python3
"""hash_fixture: canonical content hash of an eval fixture (goldens, cases, corpus).

Two runs that hash the same fixture get the same string, so a manifest's
fixture_hash proves both arms measured the same items. Canonicalization:
  *.jsonl  every non-empty line parsed as JSON and re-serialized with sorted keys;
           lines sorted (item order does not change the hash)
  *.json   parsed and re-serialized with sorted keys
  other    raw bytes with CRLF normalized to LF
Directories are walked in sorted order (hidden files and __pycache__ skipped) and
each file's relative path is part of the hash, so renames count as changes.

--raw hashes the bytes of a single file exactly (same as sha256sum), for
comparing against a fingerprint recorded that way.

Output: "sha256:<64 hex>" and the 12-character short form used in reports.

Exit codes: 0 hash printed; 2 missing path or a JSON/JSONL parse error (file:line).

Usage:
  hash_fixture.py eval/goldens.jsonl
  hash_fixture.py eval/goldens.jsonl eval/cases.yaml --short
  hash_fixture.py eval/ --json
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path


class FixtureError(Exception):
    pass


def canon_json(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def file_digest(path):
    if path.suffix == ".jsonl":
        lines = []
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            try:
                lines.append(canon_json(json.loads(line)))
            except ValueError as e:
                raise FixtureError(f"{path}:{n}: invalid JSON ({e})")
        data = "\n".join(sorted(lines)).encode("utf-8")
    elif path.suffix == ".json":
        try:
            data = canon_json(json.loads(path.read_text(encoding="utf-8"))).encode("utf-8")
        except ValueError as e:
            raise FixtureError(f"{path}: invalid JSON ({e})")
    else:
        data = path.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def walk(path):
    files = []
    for p in sorted(path.rglob("*")):
        rel = p.relative_to(path)
        if any(part.startswith(".") or part == "__pycache__" for part in rel.parts):
            continue
        if p.is_file():
            files.append(p)
    return files


def fixture_hash(paths, raw=False):
    if raw:
        if len(paths) != 1 or not paths[0].is_file():
            raise FixtureError("--raw takes exactly one file")
        return hashlib.sha256(paths[0].read_bytes()).hexdigest()
    entries = []
    for p in paths:
        if not p.exists():
            raise FixtureError(f"no such path: {p}")
        if p.is_dir():
            for f in walk(p):
                entries.append(f"{p.name}/{f.relative_to(p).as_posix()}\t{file_digest(f)}")
        else:
            entries.append(f"{p.name}\t{file_digest(p)}")
    if len(entries) == 1 and not paths[0].is_dir():
        return entries[0].split("\t", 1)[1]
    return hashlib.sha256("\n".join(sorted(entries)).encode("utf-8")).hexdigest()


def main(argv=None):
    ap = argparse.ArgumentParser(description="Canonical content hash of eval fixtures for run manifests.")
    ap.add_argument("paths", nargs="+", help="files or directories")
    ap.add_argument("--short", action="store_true", help="print only the 12-character short form")
    ap.add_argument("--raw", action="store_true", help="exact byte hash of one file (sha256sum-compatible)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    try:
        digest = fixture_hash([Path(p) for p in args.paths], raw=args.raw)
    except (OSError, FixtureError) as e:
        print(f"hash_fixture: {e}", file=sys.stderr)
        return 2
    full, short = f"sha256:{digest}", digest[:12]
    if args.json:
        print(json.dumps({"fixture_hash": full, "short": short, "paths": args.paths, "raw": args.raw}))
    elif args.short:
        print(short)
    else:
        print(full)
        print(f"short: {short}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
