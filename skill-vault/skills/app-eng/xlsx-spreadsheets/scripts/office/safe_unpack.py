#!/usr/bin/env python3
"""Safely unpack an Office (OOXML) ZIP package into a directory.

Replaces the bare `unzip` + `find -type l -delete` step. Documents from
outside parties are untrusted input, so before anything is written the
archive is checked for:

  - zip-slip (entries that resolve outside the output directory)
  - symlink entries
  - too many entries, oversized members, oversized total, absurd
    compression ratios (zip bombs)
  - an output path that is, or would overwrite, the input package

Nothing is executed or opened by an Office application.

Usage:
  python safe_unpack.py input.docx out_dir
  python safe_unpack.py input.pptx out_dir --pretty   # review copy only

--pretty re-indents XML parts for reading (needs defusedxml). Never pack a
pretty-printed tree back into a deliverable: whitespace inside <w:t>/<a:t>
changes the document. Use a separate review directory for it.

By default the output directory must be inside the current working
directory; pass --allow-outside to lift that.
"""
from __future__ import annotations

import argparse
import shutil
import stat
import sys
import zipfile
from pathlib import Path

MAX_MEMBERS = 5_000
MAX_MEMBER_SIZE = 100 * 1024 * 1024
MAX_TOTAL_SIZE = 512 * 1024 * 1024
MAX_COMPRESSION_RATIO = 1_000


def validate_members(archive: zipfile.ZipFile, source: Path, output: Path) -> list[zipfile.ZipInfo]:
    members = archive.infolist()
    if len(members) > MAX_MEMBERS:
        raise ValueError("archive contains too many entries")
    total = 0
    for m in members:
        if stat.S_ISLNK(m.external_attr >> 16):
            raise ValueError(f"archive contains a symlink: {m.filename}")
        target = (output / m.filename).resolve()
        if not target.is_relative_to(output):
            raise ValueError(f"unsafe archive entry: {m.filename}")
        if target == source:
            raise ValueError(f"archive entry would overwrite the input package: {m.filename}")
        if m.file_size > MAX_MEMBER_SIZE:
            raise ValueError(f"archive entry is too large: {m.filename}")
        total += m.file_size
        if total > MAX_TOTAL_SIZE:
            raise ValueError("archive uncompressed size is too large")
        if m.compress_size and m.file_size / m.compress_size > MAX_COMPRESSION_RATIO:
            raise ValueError(f"suspicious compression ratio: {m.filename}")
    return members


def unpack(source: Path, output: Path, pretty: bool = False) -> int:
    source, output = source.resolve(), output.resolve()
    if output == source:
        raise ValueError("output directory must not be the input package")
    output.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(source) as archive:
        members = validate_members(archive, source, output)
        for m in members:
            target = output / m.filename
            if m.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(m) as reader, target.open("wb") as writer:
                shutil.copyfileobj(reader, writer)
    if pretty:
        from defusedxml import minidom
        for path in [*output.rglob("*.xml"), *output.rglob("*.rels")]:
            doc = minidom.parseString(path.read_bytes())
            path.write_bytes(doc.toprettyxml(indent="  ", encoding="utf-8"))
    return len(members)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("package", help="input .docx/.pptx/.xlsx (or template) file")
    ap.add_argument("out_dir", help="directory to unpack into")
    ap.add_argument("--pretty", action="store_true", help="re-indent XML (review copy only)")
    ap.add_argument("--allow-outside", action="store_true",
                    help="allow an output directory outside the current working directory")
    args = ap.parse_args(argv)

    source = Path(args.package).expanduser()
    output = Path(args.out_dir).expanduser()
    if not source.is_file():
        print(f"error: input package does not exist: {source}", file=sys.stderr)
        return 2
    if not args.allow_outside and not output.resolve().is_relative_to(Path.cwd().resolve()):
        print(f"error: output escapes the current directory: {output} (use --allow-outside)",
              file=sys.stderr)
        return 2
    try:
        n = unpack(source, output, pretty=args.pretty)
    except (ValueError, zipfile.BadZipFile, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"unpacked {n} entries to {output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
