#!/usr/bin/env python3
"""check_links.py: offline checker for relative links and heading anchors in Markdown.

Scans Markdown files (.md, .mdx, .markdown by default) and reports:
  missing-file    a relative or root-relative link or image whose target does not exist
  missing-anchor  a `#anchor` that matches no heading or explicit id in the target Markdown file

External links (any URL scheme, protocol-relative `//host`) are counted and skipped; the
script never touches the network and never writes files. Links inside fenced code blocks
and inline code spans are ignored.

Usage:
  python3 check_links.py docs README.md --root .
  python3 check_links.py docs --root . --site-root docs --format json
  python3 check_links.py --self-test

Exit codes: 0 no broken links, 1 broken links found, 2 usage error.
Standard library only (Python 3.8+).
"""
import argparse
import fnmatch
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from urllib.parse import unquote

DEFAULT_EXT = (".md", ".mdx", ".markdown")
DEFAULT_EXCLUDE = ("node_modules/*", "*/node_modules/*", ".git/*", "*/.git/*", "vendor/*", "*/vendor/*")

FENCE_RE = re.compile(r"^\s{0,3}(`{3,}|~{3,})")
INLINE_CODE_RE = re.compile(r"(`+)(?:(?!\1).)+?\1")
INLINE_LINK_RE = re.compile(
    r"!?\[(?:[^\[\]]|\[[^\]]*\])*\]\(\s*(<[^>]*>|[^)\s]+)(?:\s+(?:\"[^\"]*\"|'[^']*'|\([^)]*\)))?\s*\)"
)
REF_DEF_RE = re.compile(r"^\s{0,3}\[([^\]]+)\]:\s*(<[^>]*>|\S+)")
HTML_LINK_RE = re.compile(r"<(?:a|img|source)\s[^>]*?(?:href|src)\s*=\s*[\"']([^\"']+)[\"']", re.I)
ATX_RE = re.compile(r"^\s{0,3}(#{1,6})\s+(.*?)\s*#*\s*$")
SETEXT_RE = re.compile(r"^\s{0,3}(=+|-+)\s*$")
CUSTOM_ID_RE = re.compile(r"\s*\{#([^}\s]+)\}\s*$")
HTML_ID_RE = re.compile(r"<[a-zA-Z][^>]*?\s(?:id|name)\s*=\s*[\"']([^\"']+)[\"']")
SCHEME_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.\-]*:")
LINE_ANCHOR_RE = re.compile(r"^L\d+(?:C\d+)?(?:-L\d+(?:C\d+)?)?$")


def strip_inline_markup(text):
    text = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = text.replace("`", "")
    text = re.sub(r"(\*\*|__)(.+?)\1", r"\2", text)
    text = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"\1", text)
    text = re.sub(r"(?<!\w)_(?!\s)(.+?)(?<!\s)_(?!\w)", r"\1", text)
    return text


def slugify(text):
    """GitHub-style heading slug: lowercase, drop punctuation, spaces become hyphens."""
    text = strip_inline_markup(text).strip().lower()
    text = re.sub(r"[^\w\- ]", "", text, flags=re.UNICODE)
    return text.replace(" ", "-")


def iter_lines_outside_code(lines):
    """Yield (line_number, line) for lines outside fenced code blocks and front matter."""
    in_fence = None
    start = 0
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() in ("---", "..."):
                start = i + 1
                break
    for idx in range(start, len(lines)):
        line = lines[idx]
        m = FENCE_RE.match(line)
        if m:
            marker = m.group(1)
            if in_fence is None:
                in_fence = marker
                continue
            if marker[0] == in_fence[0] and len(marker) >= len(in_fence) and line.strip() == marker:
                in_fence = None
                continue
        if in_fence is None:
            yield idx + 1, line


def anchors_of(path, cache):
    if path in cache:
        return cache[path]
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        cache[path] = set()
        return cache[path]
    anchors, counts = set(), {}
    prev_text = None

    def add_heading(raw):
        custom = CUSTOM_ID_RE.search(raw)
        if custom:
            anchors.add(custom.group(1))
            raw = CUSTOM_ID_RE.sub("", raw)
        slug = slugify(raw)
        n = counts.get(slug, 0)
        anchors.add(slug if n == 0 else "%s-%d" % (slug, n))
        counts[slug] = n + 1

    for _, line in iter_lines_outside_code(lines):
        for hid in HTML_ID_RE.findall(line):
            anchors.add(hid)
        atx = ATX_RE.match(line)
        if atx:
            add_heading(atx.group(2))
            prev_text = None
            continue
        setext = SETEXT_RE.match(line)
        if setext and prev_text:
            add_heading(prev_text)
            prev_text = None
            continue
        stripped = line.strip()
        if stripped and not re.match(r"^([-*+>|]|\d+[.)])\s", stripped) and not stripped.startswith("<"):
            prev_text = stripped
        else:
            prev_text = None
    cache[path] = anchors
    return anchors


def extract_links(lines):
    """Yield (line_number, target) for every link-like target outside code."""
    for lineno, line in iter_lines_outside_code(lines):
        clean = INLINE_CODE_RE.sub("", line)
        ref = REF_DEF_RE.match(clean)
        if ref and not ref.group(1).startswith("^"):
            yield lineno, ref.group(2)
            continue
        for m in INLINE_LINK_RE.finditer(clean):
            yield lineno, m.group(1)
        for m in HTML_LINK_RE.finditer(clean):
            yield lineno, m.group(1)


def resolve(target_path, exts):
    """Return an existing Path for the link target, or None."""
    candidates = [target_path]
    if not target_path.suffix:
        candidates += [target_path.with_name(target_path.name + e) for e in exts]
    candidates += [target_path / ("index" + e) for e in exts] + [target_path / "README.md"]
    for c in candidates:
        if c.exists():
            return c
    return None


def check_file(md, root, site_root, exts, check_anchors, cache, stats):
    findings = []
    try:
        lines = md.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError as exc:
        return [{"line": 0, "kind": "unreadable", "target": "", "detail": str(exc)}]
    for lineno, raw in extract_links(lines):
        target = raw.strip()
        if target.startswith("<") and target.endswith(">"):
            target = target[1:-1].strip()
        if not target or "{{" in target or "${" in target:
            continue
        stats["links"] += 1
        if SCHEME_RE.match(target) or target.startswith("//"):
            stats["external"] += 1
            continue
        path_part, _, anchor = target.partition("#")
        path_part = unquote(path_part.split("?", 1)[0])
        anchor = unquote(anchor)
        if not path_part:
            dest = md
        else:
            base = (site_root or root) if path_part.startswith("/") else md.parent
            dest_path = (base / path_part.lstrip("/")).resolve()
            dest = resolve(dest_path, exts)
            if dest is None:
                findings.append({"line": lineno, "kind": "missing-file", "target": raw, "detail": str(dest_path)})
                continue
        if anchor and check_anchors and dest.is_file() and dest.suffix.lower() in exts:
            if LINE_ANCHOR_RE.match(anchor):
                continue
            found = anchors_of(dest, cache)
            if anchor not in found and anchor.lower() not in found:
                findings.append({"line": lineno, "kind": "missing-anchor", "target": raw,
                                 "detail": "no heading or id '%s' in %s" % (anchor, dest.name)})
    return findings


def collect(paths, root, exts, excludes):
    files = []
    for p in paths:
        p = Path(p)
        if p.is_dir():
            for dirpath, dirnames, filenames in os.walk(p):
                dirnames[:] = [d for d in dirnames if d not in (".git", "node_modules")]
                for name in filenames:
                    if name.lower().endswith(exts):
                        files.append(Path(dirpath) / name)
        elif p.is_file():
            files.append(p)
        else:
            raise FileNotFoundError(str(p))
    out = []
    for f in sorted(set(x.resolve() for x in files)):
        rel = rel_to(f, root)
        if any(fnmatch.fnmatch(rel, pat) for pat in excludes):
            continue
        out.append(f)
    return out


def rel_to(path, root):
    try:
        return path.resolve().relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def run(argv):
    ap = argparse.ArgumentParser(description="Check relative links and anchors in Markdown files (offline).")
    ap.add_argument("paths", nargs="*", help="Markdown files or directories")
    ap.add_argument("--root", default=".", help="repository root used for reporting (default: .)")
    ap.add_argument("--site-root", default=None, help="directory that root-relative links (/x) resolve against (default: --root)")
    ap.add_argument("--ext", default=",".join(DEFAULT_EXT), help="comma-separated Markdown extensions")
    ap.add_argument("--exclude", action="append", default=[], help="glob relative to --root to skip (repeatable)")
    ap.add_argument("--no-anchors", action="store_true", help="skip anchor checks")
    ap.add_argument("--format", choices=["text", "json"], default="text")
    ap.add_argument("--self-test", action="store_true", help="run a built-in check and print SELF-TEST PASS")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()
    if not args.paths:
        ap.print_usage(sys.stderr)
        print("error: give at least one path", file=sys.stderr)
        return 2
    root = Path(args.root).resolve()
    site_root = Path(args.site_root).resolve() if args.site_root else None
    exts = tuple(e if e.startswith(".") else "." + e for e in args.ext.split(",") if e)
    try:
        files = collect(args.paths, root, exts, list(DEFAULT_EXCLUDE) + args.exclude)
    except FileNotFoundError as exc:
        print("error: path not found: %s" % exc, file=sys.stderr)
        return 2

    cache, stats, broken = {}, {"links": 0, "external": 0}, []
    for f in files:
        for item in check_file(f, root, site_root, exts, not args.no_anchors, cache, stats):
            item["file"] = rel_to(f, root)
            broken.append(item)

    if args.format == "json":
        print(json.dumps({"files": len(files), "links": stats["links"], "external_skipped": stats["external"],
                          "broken": broken}, indent=2, ensure_ascii=False))
    else:
        for b in broken:
            print("%s:%d: %s: %s (%s)" % (b["file"], b["line"], b["kind"], b["target"], b["detail"]))
        print("checked %d files, %d links (%d external skipped), %d broken"
              % (len(files), stats["links"], stats["external"], len(broken)))
    return 1 if broken else 0


def self_test():
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        (d / "b.md").write_text("# Intro\n\n## Set up the CLI\n\n## Set up the CLI\n", encoding="utf-8")
        (d / "a.md").write_text(
            "[ok](b.md#set-up-the-cli-1)\n[bad](missing.md)\n[anchor](b.md#nope)\n"
            "```\n[ignored](nowhere.md)\n```\n[ext](https://example.com)\n", encoding="utf-8")
        cache, stats = {}, {"links": 0, "external": 0}
        found = check_file((d / "a.md").resolve(), d.resolve(), None, DEFAULT_EXT, True, cache, stats)
        kinds = sorted(x["kind"] for x in found)
        ok = kinds == ["missing-anchor", "missing-file"] and stats == {"links": 4, "external": 1}
    print("SELF-TEST PASS" if ok else "SELF-TEST FAIL: %s %s" % (kinds, stats))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
