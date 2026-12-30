#!/usr/bin/env python3
"""Bind a review approval to the exact content that was reviewed.

An approval is only valid for the bytes the reviewers saw. This tool records a
deterministic SHA-256 over a set of files (directories expand recursively) and
later checks whether anything changed, was added or was removed.

Usage:
  gate_hash.py record APPROVAL.json PATH...   write digest + per-file hashes
  gate_hash.py check APPROVAL.json [PATH...]  exit 0 unchanged, 1 changed, 2 error
  gate_hash.py hash PATH...                   print the digest only
  gate_hash.py --self-test                    run the built-in test

Paths are stored relative to the current directory. Standard library only, no
network, never modifies the reviewed files.
"""

import argparse
import hashlib
import json
import os
import shutil
import sys
import tempfile

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv"}


def file_sha(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def expand(paths):
    files = []
    for raw in paths:
        if os.path.isdir(raw):
            for root, dirs, names in os.walk(raw):
                dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
                for name in names:
                    files.append(os.path.join(root, name))
        elif os.path.isfile(raw):
            files.append(raw)
        else:
            raise FileNotFoundError(raw)
    return sorted({os.path.relpath(f).replace(os.sep, "/") for f in files})


def manifest(paths):
    return {rel: file_sha(rel) for rel in expand(paths)}


def combined(files):
    digest = hashlib.sha256()
    for rel in sorted(files):
        digest.update(rel.encode("utf-8") + b"\0" + files[rel].encode("ascii") + b"\n")
    return digest.hexdigest()


def cmd_record(out, paths):
    files = manifest(paths)
    record = {"digest": combined(files), "inputs": list(paths), "files": files}
    with open(out, "w", encoding="utf-8") as handle:
        json.dump(record, handle, indent=2, sort_keys=True)
        handle.write("\n")
    print("recorded %s (%d files) -> %s" % (record["digest"], len(files), out))
    return 0


def cmd_check(approval, paths):
    with open(approval, encoding="utf-8") as handle:
        record = json.load(handle)
    inputs = list(paths) or record.get("inputs") or list(record["files"])
    try:
        now = manifest(inputs)
    except FileNotFoundError as missing:
        now = manifest([p for p in inputs if os.path.exists(p)])
        print("missing input: %s" % missing)
    old = record["files"]
    changed = sorted(p for p in old if p in now and now[p] != old[p])
    removed = sorted(p for p in old if p not in now)
    added = sorted(p for p in now if p not in old)
    for label, items in (("changed", changed), ("removed", removed), ("added", added)):
        for item in items:
            print("%s: %s" % (label, item))
    if changed or removed or added or combined(now) != record["digest"]:
        print("APPROVAL VOID: content differs from the approved snapshot %s" % record["digest"][:12])
        return 1
    print("APPROVAL VALID: %s" % record["digest"])
    return 0


def self_test():
    here = os.getcwd()
    work = tempfile.mkdtemp(prefix="gate-hash-")
    try:
        os.chdir(work)
        os.makedirs("doc")
        with open("doc/a.md", "w") as h:
            h.write("alpha\n")
        with open("plan.md", "w") as h:
            h.write("plan\n")
        quiet = open(os.devnull, "w")
        real = sys.stdout
        sys.stdout = quiet
        try:
            results = [cmd_record("approval.json", ["doc", "plan.md"]), cmd_check("approval.json", [])]
            with open("doc/a.md", "a") as h:
                h.write("edit\n")
            results.append(cmd_check("approval.json", []))
            cmd_record("approval.json", ["doc", "plan.md"])
            with open("doc/new.md", "w") as h:
                h.write("new\n")
            results.append(cmd_check("approval.json", []))
            os.remove("doc/new.md")
            os.remove("plan.md")
            results.append(cmd_check("approval.json", []))
        finally:
            sys.stdout = real
            quiet.close()
        expected = [0, 0, 1, 1, 1]
        print("self-test %s: %s" % ("ok" if results == expected else "FAILED", results))
        return 0 if results == expected else 1
    finally:
        os.chdir(here)
        shutil.rmtree(work, ignore_errors=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Bind a review approval to a content hash.")
    parser.add_argument("--self-test", action="store_true", help="run the built-in test and exit")
    sub = parser.add_subparsers(dest="command")
    rec = sub.add_parser("record", help="record digest and per-file hashes")
    rec.add_argument("approval")
    rec.add_argument("paths", nargs="+")
    chk = sub.add_parser("check", help="verify content still matches the record")
    chk.add_argument("approval")
    chk.add_argument("paths", nargs="*")
    hsh = sub.add_parser("hash", help="print the combined digest")
    hsh.add_argument("paths", nargs="+")
    args = parser.parse_args(argv)
    try:
        if args.self_test:
            return self_test()
        if args.command == "record":
            return cmd_record(args.approval, args.paths)
        if args.command == "check":
            return cmd_check(args.approval, args.paths)
        if args.command == "hash":
            print(combined(manifest(args.paths)))
            return 0
        parser.print_help()
        return 2
    except (OSError, ValueError, KeyError) as error:
        print("gate_hash.py: error: %s" % error, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
