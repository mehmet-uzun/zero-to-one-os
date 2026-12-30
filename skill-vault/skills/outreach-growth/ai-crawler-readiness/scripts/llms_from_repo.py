#!/usr/bin/env python3
"""
llms.txt generator and maintainer for a site's source repository.

Detects the framework from its config file, finds user-facing content pages,
reads each page's title and description (front matter or HTML head), and builds
an llms.txt in the llmstxt.org structure: H1 site name, optional blockquote
summary, H2 sections of [title](url): description links.

Safe by default:
- Dry run: prints the result and a diff verdict; writes nothing without --write.
- Writes only to the framework's llms.txt path, atomically, and only when the
  content changed ("No update needed" otherwise).
- Hand-written blocks between "# BEGIN CUSTOM" and "# END CUSTOM" are preserved.
- llms-full.txt is created only with --full (or when it already exists).
- Stops above 500 entries unless --allow-large (ask the owner which pages matter).
- Never runs git. Staging and committing are the owner's decision.

Usage:
    python3 llms_from_repo.py --root . --base-url https://example.com
    python3 llms_from_repo.py --root . --base-url https://example.com --name "Example" --summary "What the site is" --write
    python3 llms_from_repo.py --root . --out-dir static --content-dirs docs,blog --base-url https://example.com
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from pathlib import Path

# config glob -> (output dir relative to root, content dirs)
FRAMEWORKS = [
    ("astro.config.*", "public", ["src/pages", "src/content"]),
    ("nuxt.config.*", "public", ["pages", "content"]),
    ("next.config.*", "public", ["app", "pages"]),
    ("svelte.config.*", "static", ["src/routes"]),
    ("hugo.toml", "static", ["content"]),
    ("hugo.yaml", "static", ["content"]),
    ("docusaurus.config.*", "static", ["docs", "blog"]),
    (".vitepress/config.*", "docs/public", ["docs"]),
    ("_config.yml", ".", ["_posts", "."]),
]
CONTENT_EXT = {".md", ".mdx", ".markdown", ".html", ".astro", ".vue", ".svelte", ".tsx", ".jsx"}
SKIP_PARTS = {"node_modules", "api", "admin", "beta", "_includes", "_layouts", "_data", "_sass", ".git", "dist", "build"}
SKIP_SUFFIX = (".test", ".spec", ".stories")
PAGE_FILES = {"page", "index"}  # route-defining basenames in app-router and folder-index layouts
MAX_ENTRIES = 500
TITLE_MAX, DESC_MAX = 70, 120  # house style for readability, not requirements of the llms.txt spec
CUSTOM = re.compile(r"(# BEGIN CUSTOM.*?# END CUSTOM)", re.S)


def detect(root: Path):
    for pattern, out, dirs in FRAMEWORKS:
        if list(root.glob(pattern)):
            return pattern, out, dirs
    return None, None, None


def front_matter(text: str) -> dict:
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.S)
    out = {}
    if m:
        for line in m.group(1).splitlines():
            kv = re.match(r"^([A-Za-z_][\w-]*)\s*:\s*(.+?)\s*$", line)
            if kv:
                out[kv.group(1).lower()] = kv.group(2).strip("\"'")
    return out


def meta_of(path: Path):
    try:
        text = path.read_text(encoding="utf-8", errors="replace")[:60000]
    except OSError:
        return None, None
    fm = front_matter(text)
    title = fm.get("title")
    desc = fm.get("description") or fm.get("summary")
    if not title:
        m = re.search(r"<title>\s*([^<]+?)\s*</title>", text, re.I) or re.search(r"title:\s*['\"]([^'\"]+)['\"]", text)
        title = m.group(1) if m else None
    if not title:
        m = re.search(r"^#\s+(.+)$", text, re.M)
        title = m.group(1).strip() if m else None
    if not desc:
        m = re.search(r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']+)', text, re.I) or \
            re.search(r"description:\s*['\"]([^'\"]+)['\"]", text)
        desc = m.group(1) if m else None
    return title, desc


def route_of(path: Path, content_root: Path) -> str:
    rel = path.relative_to(content_root).with_suffix("")
    parts = [p for p in rel.parts]
    if parts and parts[-1] in PAGE_FILES:
        parts = parts[:-1]
    parts = [p for p in parts if not (p.startswith("(") and p.endswith(")"))]  # route groups
    return "/" + "/".join(parts) if parts else "/"


def discover(root: Path, content_dirs: list) -> list:
    pages, seen = [], set()
    for d in content_dirs:
        base = (root / d).resolve()
        if not base.is_dir():
            continue
        for p in sorted(base.rglob("*")):
            if not p.is_file() or p.suffix.lower() not in CONTENT_EXT or p.stem.endswith(SKIP_SUFFIX):
                continue
            rel_parts = set(p.relative_to(base).parts[:-1])
            if rel_parts & SKIP_PARTS or any(x.startswith("_") and x not in ("_posts",) for x in rel_parts) or p.stem.startswith("_"):
                continue
            if p.stem in ("layout", "loading", "error", "not-found", "404", "route", "sitemap", "robots"):
                continue
            if p.suffix.lower() in {".tsx", ".jsx"} and p.stem not in PAGE_FILES:
                continue
            route = route_of(p, base)
            if "[" in route or route in seen:
                continue  # dynamic routes need their own entries; list them by hand
            seen.add(route)
            pages.append((route, p))
    return pages


def build(name: str, summary: str, base: str, pages: list) -> str:
    sections: dict = {}
    for route, p in pages:
        title, desc = meta_of(p)
        title = (title or route.strip("/").replace("-", " ").title() or name)[:TITLE_MAX]
        entry = f"- [{title}]({base.rstrip('/')}{route})"
        if desc:
            entry += f": {desc.strip()[:DESC_MAX]}"
        top = route.strip("/").split("/")[0] or "Home"
        sections.setdefault(top.replace("-", " ").title(), []).append(entry)
    lines = [f"# {name}", ""]
    if summary:
        lines += [f"> {summary}", ""]
    for sec, items in sections.items():
        lines += [f"## {sec}", ""] + items + [""]
    return "\n".join(lines).rstrip() + "\n"


def merge_custom(new: str, old: str) -> str:
    blocks = CUSTOM.findall(old or "")
    return new if not blocks else new.rstrip("\n") + "\n\n" + "\n\n".join(blocks) + "\n"


def atomic_write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".llms-", suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(content)
    os.replace(tmp, path)


def base_url_from(root: Path, arg: str):
    if arg:
        return arg
    for env in ("SITE_URL", "BASE_URL", "NEXT_PUBLIC_SITE_URL"):
        if os.environ.get(env):
            return os.environ[env]
    pkg = root / "package.json"
    if pkg.is_file():
        try:
            return json.loads(pkg.read_text(encoding="utf-8")).get("homepage")
        except ValueError:
            return None
    return None


def main() -> int:
    ap = argparse.ArgumentParser(description="Generate or update llms.txt from a site repository")
    ap.add_argument("--root", default=".")
    ap.add_argument("--base-url")
    ap.add_argument("--name", help="site name for the H1 (default: package.json name or folder name)")
    ap.add_argument("--summary", default="", help="one-sentence description for the blockquote")
    ap.add_argument("--out-dir", help="override the static output directory, relative to root")
    ap.add_argument("--content-dirs", help="comma-separated override of the directories to scan")
    ap.add_argument("--full", action="store_true", help="also write llms-full.txt (inlines each page's text)")
    ap.add_argument("--allow-large", action="store_true")
    ap.add_argument("--write", action="store_true", help="write the file (default: dry run)")
    a = ap.parse_args()

    root = Path(a.root).resolve()
    pattern, out_dir, dirs = detect(root)
    if a.out_dir:
        out_dir = a.out_dir
    if a.content_dirs:
        dirs = [d.strip() for d in a.content_dirs.split(",") if d.strip()]
    if not out_dir or not dirs:
        print("No supported framework config found. Re-run with --out-dir <static dir> and --content-dirs <dirs>.", file=sys.stderr)
        return 2
    base = base_url_from(root, a.base_url)
    if not base:
        print("Base URL unknown: pass --base-url (no SITE_URL, BASE_URL, NEXT_PUBLIC_SITE_URL or package.json homepage).", file=sys.stderr)
        return 2
    name = a.name or root.name
    pages = discover(root, dirs)
    if not pages:
        print(f"No content pages found under {dirs}.", file=sys.stderr)
        return 1
    if len(pages) > MAX_ENTRIES and not a.allow_large:
        print(f"{len(pages)} candidate pages (> {MAX_ENTRIES}). Ask the owner which sections matter, then use --content-dirs or --allow-large.", file=sys.stderr)
        return 3

    target = (root / out_dir / "llms.txt").resolve()
    if root not in target.parents:
        print("Output path escapes the repository root; refusing.", file=sys.stderr)
        return 2
    old = target.read_text(encoding="utf-8") if target.is_file() else ""
    summary = a.summary
    if old:  # keep hand-set site name and summary when the flags are not given
        h1 = re.match(r"#\s+(.+)\n", old)
        if h1 and not a.name:
            name = h1.group(1).strip()
        bq = re.search(r"^>\s+(.+)$", old, re.M)
        if bq and not summary:
            summary = bq.group(1).strip()
    new = merge_custom(build(name, summary, base, pages), old)

    print(f"framework: {pattern or 'manual'}; scanned {dirs}; {len(pages)} page(s); output: {target.relative_to(root)}")
    if new == old:
        print("No update needed")
        return 0
    if not a.write:
        print("--- dry run, nothing written (add --write) ---")
        print(new)
        return 0
    atomic_write(target, new)
    print(f"wrote {target.relative_to(root)} ({len(pages)} entries). Review the diff; staging and commits are yours to decide.")

    full_path = target.with_name("llms-full.txt")
    if a.full or full_path.is_file():
        parts = [new.rstrip("\n"), ""]
        for route, p in pages:
            body = re.sub(r"^---\s*\n.*?\n---\s*\n", "", p.read_text(encoding="utf-8", errors="replace"), flags=re.S)
            parts += [f"## {base.rstrip('/')}{route}", "", body.strip()[:20000], ""]
        atomic_write(full_path, "\n".join(parts) + "\n")
        print(f"wrote {full_path.relative_to(root)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
