#!/usr/bin/env python3
"""List the entries of an Electron ASAR archive without extracting anything.

Read-only. ASAR stores a Pickle header (a JSON directory tree) followed by a
packed payload. This reads and validates the fixed Pickle extents, reads only the
JSON header (bounded by --max-header), and prints each file with its size and
whether it is unpacked or a symlink. It never reads or writes the packed file
contents, so listing a large archive costs only the header read.

Usage:
  python3 asar_list.py <path/to/app.asar> [--json] [--max-header BYTES]

Exit 0 on success, 2 on bad input or a malformed header.
"""
import argparse
import json
import os
import struct
import sys

DEFAULT_MAX_HEADER = 64 * 1024 * 1024
HARD_MAX_HEADER = 256 * 1024 * 1024


class BadAsar(ValueError):
    pass


def _parse_extents(prefix, size):
    if len(prefix) < 16:
        raise BadAsar("truncated ASAR Pickle extent prefix")
    if struct.unpack("<I", prefix[0:4])[0] != 4:
        raise BadAsar("not an ASAR archive (Pickle lead field is not 4)")
    header_bytes = struct.unpack("<I", prefix[4:8])[0]
    payload_bytes = struct.unpack("<I", prefix[8:12])[0]
    json_bytes = struct.unpack("<I", prefix[12:16])[0]
    if header_bytes < 8 or payload_bytes != header_bytes - 4 or json_bytes > payload_bytes - 4:
        raise BadAsar("invalid ASAR Pickle extents")
    if header_bytes > size - 8:
        raise BadAsar("ASAR header leaves its container (truncated file)")
    return json_bytes


def _walk(node, prefix, out):
    files = node.get("files")
    if not isinstance(files, dict):
        return
    for name, entry in files.items():
        path = f"{prefix}/{name}" if prefix else name
        if isinstance(entry, dict) and "files" in entry:
            out.append({"path": path, "type": "directory"})
            _walk(entry, path, out)
        elif isinstance(entry, dict):
            rec = {"path": path, "type": "file"}
            if "size" in entry:
                rec["size"] = entry["size"]
            if entry.get("unpacked"):
                rec["unpacked"] = True
            if "link" in entry:
                rec["type"] = "symlink"
                rec["link"] = entry["link"]
            if entry.get("executable"):
                rec["executable"] = True
            out.append(rec)


def list_asar(path, max_header):
    size = os.path.getsize(path)
    with open(path, "rb") as f:
        prefix = f.read(16)
        json_bytes = _parse_extents(prefix, size)
        if json_bytes > max_header:
            raise BadAsar(f"ASAR JSON header is {json_bytes} bytes; raise --max-header "
                          f"(cap {HARD_MAX_HEADER}) only if you trust the archive")
        raw = f.read(json_bytes)
    if len(raw) < json_bytes:
        raise BadAsar("ASAR header is shorter than its declared length")
    try:
        header = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise BadAsar(f"ASAR header JSON is invalid: {exc}")
    entries = []
    _walk(header, "", entries)
    file_count = sum(1 for e in entries if e["type"] == "file")
    return {"path": path, "file_size": size, "header_json_bytes": json_bytes,
            "entry_count": len(entries), "file_count": file_count, "entries": entries}


def main(argv=None):
    ap = argparse.ArgumentParser(description="List ASAR entries without extracting.")
    ap.add_argument("path")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--max-header", type=int, default=DEFAULT_MAX_HEADER,
                    help=f"max header bytes to read (default {DEFAULT_MAX_HEADER}, cap {HARD_MAX_HEADER})")
    args = ap.parse_args(argv)

    if args.max_header < 16 or args.max_header > HARD_MAX_HEADER:
        print(f"error: --max-header must be between 16 and {HARD_MAX_HEADER}", file=sys.stderr)
        return 2
    if not os.path.isfile(args.path):
        print(f"error: not a regular file: {args.path}", file=sys.stderr)
        return 2
    try:
        report = list_asar(args.path, args.max_header)
    except BadAsar as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"error: cannot read {args.path}: {exc}", file=sys.stderr)
        return 2

    if args.json:
        json.dump(report, sys.stdout, indent=2)
        print()
    else:
        print(f"{report['path']}  ({report['file_size']} bytes)  "
              f"{report['file_count']} files / {report['entry_count']} entries")
        for e in report["entries"]:
            extra = ""
            if e["type"] == "symlink":
                extra = f" -> {e.get('link', '')}"
            elif e["type"] == "file":
                extra = f"  {e.get('size', '?')} bytes"
                if e.get("unpacked"):
                    extra += " (unpacked)"
            print(f"  [{e['type']}] {e['path']}{extra}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
