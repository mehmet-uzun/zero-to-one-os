#!/usr/bin/env python3
"""Structural health check for a file-based agent memory store and its index.

Checks a directory of markdown memory files plus its index file (default
MEMORY.md) for the problems a trust sweep should start from:

  INDEX_NEAR_LIMIT  the index approaches the part the harness auto-loads
                    (default: first 200 lines or 25 KB; warn at 90%)
  DANGLING_POINTER  an index link points at a file that does not exist
  ORPHAN_FILE       a memory file is not referenced from the index
  DUPLICATE_POINTER several index lines point at the same file
  SMALL_FRAGMENT    a memory file body is under 100 words (merge candidate)
  NEVER_VERIFIED    no last_verified stamp in the frontmatter
  OLD_VERIFICATION  last_verified older than --verify-days
  LOW_CONFIDENCE    confidence: low
  MISSING_PATH      a ~/ path, or an absolute path whose top-level directory
                    exists on this machine, is mentioned but does not exist

URLs, relative paths and slash paths outside any local top-level directory
(API routes such as /api/auth) are counted for manual verification, never
fetched or guessed. Stdlib only, read-only, no network. Secret-looking values are never
printed.

Exit codes:
    0  no findings
    2  findings (a result to report, not an error)
    3  invalid input
"""

import argparse
import json
import os
import re
import sys
from datetime import date

LINK = re.compile(r"\[[^\]]*\]\(([^)#\s]+)(?:#[^)]*)?\)")
BARE_MD = re.compile(r"(?<![\w(/.-])([\w./-]+\.md)\b")
FRONTMATTER = re.compile(r"\A---[ \t]*\n(.*?)\n---[ \t]*(?:\n|\Z)", re.S)
ABS_PATH = re.compile(r"(?<![\w:/.~-])((?:~/|/)(?:[\w.@+-]+/)*[\w.@+-]+/?)")
URL = re.compile(r"https?://[^\s)>\]\"'`]+")
DATE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})")
SECRETISH = re.compile(r"(?i)(token|secret|passw|api[_-]?key|bearer|private[_-]?key)")
SKIP_PATH_PREFIXES = ("/dev/", "/proc/", "/tmp/", "/private/tmp/")


def fail(message):
    print(f"error: {message}", file=sys.stderr)
    raise SystemExit(3)


def read(path):
    with open(path, "r", encoding="utf-8", errors="replace") as handle:
        return handle.read()


def frontmatter(text):
    """Return (fields, body). Reads flat keys and keys nested one level (e.g. metadata:)."""
    match = FRONTMATTER.match(text)
    if not match:
        return {}, text
    fields = {}
    for line in match.group(1).splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or ":" not in stripped:
            continue
        key, value = stripped.split(":", 1)
        value = value.split(" #", 1)[0].strip().strip("'\"")
        if value:
            fields.setdefault(key.strip(), value)
    return fields, text[match.end():]


def parse_date(value):
    match = DATE.match(value or "")
    if not match:
        return None
    try:
        return date(int(match.group(1)), int(match.group(2)), int(match.group(3)))
    except ValueError:
        return None


def main():
    parser = argparse.ArgumentParser(description="Structural health check for a markdown agent memory store.")
    parser.add_argument("--dir", required=True, help="memory directory")
    parser.add_argument("--index", default="MEMORY.md", help="index file name inside --dir (default MEMORY.md)")
    parser.add_argument("--line-limit", type=int, default=200, help="index lines the harness auto-loads")
    parser.add_argument("--byte-limit", type=int, default=25 * 1024, help="index bytes the harness auto-loads")
    parser.add_argument("--min-words", type=int, default=100, help="body words below which a file is a fragment")
    parser.add_argument("--verify-days", type=int, default=90, help="age after which a stamp is old")
    parser.add_argument("--output", choices=("text", "json"), default="text")
    args = parser.parse_args()

    root = os.path.abspath(os.path.expanduser(args.dir))
    if not os.path.isdir(root):
        fail(f"not a directory: {args.dir}")
    index_path = os.path.join(root, args.index)
    today = date.today()
    findings = []

    def add(code, where, detail):
        findings.append({"code": code, "file": where, "detail": detail})

    files = []
    for current, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if not d.startswith("."))
        for name in sorted(filenames):
            if name.lower().endswith((".md", ".markdown")):
                files.append(os.path.relpath(os.path.join(current, name), root).replace(os.sep, "/"))
    entries = [f for f in files if f != args.index]

    index_stats = {"exists": os.path.isfile(index_path)}
    referenced = {}
    if index_stats["exists"]:
        text = read(index_path)
        lines = text.splitlines()
        size = len(text.encode("utf-8"))
        index_stats.update({"lines": len(lines), "bytes": size,
                            "line_limit": args.line_limit, "byte_limit": args.byte_limit})
        if len(lines) >= 0.9 * args.line_limit or size >= 0.9 * args.byte_limit:
            add("INDEX_NEAR_LIMIT", args.index,
                f"{len(lines)}/{args.line_limit} lines, {size}/{args.byte_limit} bytes; content past the limit "
                "is not auto-loaded. Move cold entries into topic files.")
        for number, line in enumerate(lines, start=1):
            targets = LINK.findall(line) or BARE_MD.findall(line)
            seen_on_line = set()
            for target in targets:
                if "://" in target:
                    continue
                rel = os.path.normpath(target).replace(os.sep, "/")
                if rel in seen_on_line:
                    continue  # one line mentioning a file twice is still one entry
                seen_on_line.add(rel)
                referenced.setdefault(rel, []).append(number)
        for rel, line_numbers in sorted(referenced.items()):
            if not os.path.isfile(os.path.join(root, rel)):
                add("DANGLING_POINTER", args.index, f"line {line_numbers[0]} points at missing {rel}")
            if len(line_numbers) > 1:
                add("DUPLICATE_POINTER", args.index,
                    f"{rel} referenced on lines {', '.join(map(str, line_numbers))}; one topic, one entry")
    else:
        add("NO_INDEX", args.index, "index file not found; every memory file is effectively orphaned")

    stamps = {"verified": 0, "never_verified": 0, "old": 0, "low_confidence": 0}
    to_check_manually = {"urls": [], "relative_paths": 0, "non_file_paths": 0}
    types = {}
    for rel in entries:
        if index_stats["exists"] and rel not in referenced:
            add("ORPHAN_FILE", rel, "not referenced from the index; it may never be recalled")
        text = read(os.path.join(root, rel))
        fields, body = frontmatter(text)
        kind = fields.get("type", "untyped")
        types[kind] = types.get(kind, 0) + 1
        words = len(body.split())
        if words < args.min_words:
            add("SMALL_FRAGMENT", rel, f"{words} words; consider merging with a related entry")
        stamp = parse_date(fields.get("last_verified", ""))
        if stamp is None:
            stamps["never_verified"] += 1
            add("NEVER_VERIFIED", rel, "no last_verified stamp")
        else:
            stamps["verified"] += 1
            age = (today - stamp).days
            if age > args.verify_days:
                stamps["old"] += 1
                add("OLD_VERIFICATION", rel, f"last_verified {stamp.isoformat()} ({age} days)")
        if fields.get("confidence", "").lower() == "low":
            stamps["low_confidence"] += 1
            add("LOW_CONFIDENCE", rel, "confidence: low")
        for match in ABS_PATH.finditer(body):
            path = match.group(1).rstrip(".,;:")
            if len(path) < 3 or path.startswith(SKIP_PATH_PREFIXES) or "<" in path:
                continue
            if not path.startswith("~/") and not os.path.isdir("/" + path.strip("/").split("/", 1)[0]):
                # "/api/auth" is a route, not a file: its top-level directory does not exist here.
                to_check_manually["non_file_paths"] += 1
                continue
            if not os.path.exists(os.path.expanduser(path)):
                add("MISSING_PATH", rel, f"mentions {path}, which does not exist on this machine")
        for url in URL.findall(body):
            url = url.rstrip(".,;:")
            if SECRETISH.search(url) or "?" in url:
                url = url.split("?", 1)[0] + " (query string withheld)"
            to_check_manually["urls"].append({"file": rel, "url": url})
        to_check_manually["relative_paths"] += len(re.findall(r"(?<![\w/~.])(?:\./|[\w-]+/)[\w./-]+\.\w+", body))

    report = {
        "store": root,
        "index": index_stats,
        "entries": len(entries),
        "types": types,
        "stamps": stamps,
        "findings": findings,
        "verify_manually": to_check_manually,
    }
    if args.output == "json":
        print(json.dumps(report, indent=2))
    else:
        print("MEMORY INDEX CHECK")
        print("=" * 68)
        print(f"store    {root}")
        if index_stats["exists"]:
            print(f"index    {args.index}: {index_stats['lines']}/{args.line_limit} lines, "
                  f"{index_stats['bytes']}/{args.byte_limit} bytes")
        print(f"entries  {len(entries)}  types: " + ", ".join(f"{k} {v}" for k, v in sorted(types.items())))
        print(f"stamps   verified {stamps['verified']}, never {stamps['never_verified']}, "
              f"old {stamps['old']}, low confidence {stamps['low_confidence']}")
        print()
        if findings:
            counts = {}
            for item in findings:
                counts[item["code"]] = counts.get(item["code"], 0) + 1
            print("Findings: " + ", ".join(f"{k} {v}" for k, v in counts.items()))
            print("-" * 68)
            for item in findings:
                print(f"  {item['code']:<18} {item['file']}: {item['detail']}")
        else:
            print("No structural findings.")
        if to_check_manually["urls"]:
            print()
            print(f"URLs to verify (not fetched): {len(to_check_manually['urls'])}")
            for item in to_check_manually["urls"][:30]:
                print(f"  {item['file']}: {item['url']}")
        if to_check_manually["relative_paths"]:
            print(f"Relative paths mentioned: {to_check_manually['relative_paths']} "
                  "(resolve against the project they describe before judging them)")
        if to_check_manually["non_file_paths"]:
            print(f"Slash paths outside any local top-level directory: {to_check_manually['non_file_paths']} "
                  "(routes or remote paths; verify them by hand if they matter)")
    return 2 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
