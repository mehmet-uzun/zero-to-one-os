#!/usr/bin/env python3
"""Shared helpers for knowledge vault scripts. Standard library only.

A vault is a folder with SCHEMA.md, raw/ (immutable sources), wiki/ (compiled
pages, index.md, log.md) and archive/ (pages moved out of wiki/). The page
contract lives in references/vault-schema.md next to this skill.

Imported by the scripts in this folder and by the knowledge-vault-curator
scripts. Not meant to be run directly.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import os
import re
from pathlib import Path

TYPES = ("source", "entity", "concept", "comparison", "synthesis")
TYPE_DIRS = {
    "source": "sources",
    "entity": "entities",
    "concept": "concepts",
    "comparison": "comparisons",
    "synthesis": "synthesis",
}
DIR_TYPES = {v: k for k, v in TYPE_DIRS.items()}
NON_PAGES = {"index.md", "log.md", "metrics.md"}
LOG_ROTATED = re.compile(r"^log-\d{4}\.md$")
STATUSES = ("Current", "Outdated", "Disputed")
LOG_OPS = (
    "init", "ingest", "query", "lint", "create", "update", "rename",
    "merge", "split", "archive", "delete", "note",
)

WIKILINK = re.compile(r"(!?)\[\[([^\]|#]*)(?:#([^\]|]*))?(?:\|([^\]]*))?\]\]")
MDLINK = re.compile(r"\[([^\]]*)\]\(([^)\s]+)\)")
LOG_HEADER = re.compile(r"^## \[(\d{4}-\d{2}-\d{2})\] (\S+) \| (.*)$", re.M)
HEADER_LINE = re.compile(r"^> (Raw|Fingerprint|Monitored|Status|Reason): ?(.*)$", re.M)
DATE_PREFIX = re.compile(r"^(\d{4}-\d{2}-\d{2})")


def today(override: str | None = None) -> str:
    """ISO date for log and frontmatter. Uses the local clock unless overridden."""
    if override:
        dt.date.fromisoformat(override)
        return override
    return dt.date.today().isoformat()


def find_vault(start: Path) -> Path | None:
    """First ancestor (or start itself) that holds SCHEMA.md and wiki/."""
    p = start.resolve()
    if p.is_file():
        p = p.parent
    for cand in [p, *p.parents]:
        if (cand / "SCHEMA.md").is_file() and (cand / "wiki").is_dir():
            return cand
    return None


def require_vault(path: str) -> Path:
    vault = Path(path).expanduser().resolve()
    if not (vault / "wiki").is_dir():
        raise SystemExit(f"[error] {vault} has no wiki/ folder; run init_vault.py first")
    return vault


def slugify(text: str, limit: int = 60) -> str:
    s = text.lower().strip()
    s = re.sub(r"[^\w\s-]", "", s, flags=re.UNICODE)
    s = re.sub(r"[\s_]+", "-", s).strip("-")
    s = re.sub(r"-{2,}", "-", s)
    return s[:limit].strip("-") or "untitled"


def short_hash(text: str, n: int = 6) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:n]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


# ---------------------------------------------------------------- frontmatter

def _scalar(value: str):
    v = value.strip()
    if v == "":
        return ""
    if (v[0] == v[-1]) and v[0] in "\"'" and len(v) >= 2:
        return v[1:-1]
    if v.lower() in ("true", "false"):
        return v.lower() == "true"
    return v


def _flow_list(value: str) -> list:
    inner = value.strip()[1:-1]
    items, buf, quote = [], "", None
    for ch in inner:
        if quote:
            if ch == quote:
                quote = None
            buf += ch
        elif ch in "\"'":
            quote = ch
            buf += ch
        elif ch == ",":
            items.append(buf)
            buf = ""
        else:
            buf += ch
    if buf.strip():
        items.append(buf)
    return [_scalar(i) for i in items if i.strip()]


def parse_frontmatter(text: str):
    """Return (frontmatter dict, body, problems).

    A small YAML subset: `key: value`, flow lists `[a, b]` and block lists.
    Problems are short codes the linter reports: MISSING_OPEN, MISSING_CLOSE,
    EMPTY_FRONTMATTER, NULL_BYTES, NESTED_QUOTES, OBJECT_IN_LIST,
    DUPLICATE_KEY, UNPARSED_LINE.
    """
    problems = []
    if "\x00" in text:
        problems.append("NULL_BYTES")
        text = text.replace("\x00", "")
    if not text.startswith("---"):
        return {}, text, problems + ["MISSING_OPEN"]
    lines = text.split("\n")
    close = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            close = i
            break
        if lines[i].startswith("# "):
            break
    if close is None:
        return {}, text, problems + ["MISSING_CLOSE"]
    raw = lines[1:close]
    body = "\n".join(lines[close + 1:])
    if not any(line.strip() for line in raw):
        return {}, body, problems + ["EMPTY_FRONTMATTER"]
    fm: dict = {}
    key = None
    for line in raw:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = re.match(r"^([A-Za-z0-9_-]+):(.*)$", line)
        if m:
            key, value = m.group(1), m.group(2).strip()
            if key in fm:
                problems.append("DUPLICATE_KEY")
            if value.startswith("[") and value.endswith("]"):
                if "{" in value:
                    problems.append("OBJECT_IN_LIST")
                fm[key] = _flow_list(value)
            elif value == "":
                fm[key] = []
            else:
                if value.startswith('"') and value.count('"') > 2 and '\\"' not in value:
                    problems.append("NESTED_QUOTES")
                fm[key] = _scalar(value)
            continue
        m = re.match(r"^\s+-\s+(.*)$", line)
        if m and key is not None:
            if not isinstance(fm.get(key), list):
                fm[key] = []
            fm[key].append(_scalar(m.group(1)))
            continue
        problems.append("UNPARSED_LINE")
    return fm, body, problems


def as_list(value) -> list:
    if value is None or value == "":
        return []
    if isinstance(value, list):
        return [str(v) for v in value if str(v).strip()]
    return [str(value)]


def header_block(body: str) -> dict:
    """The `> Raw: / > Fingerprint: / > Monitored: / > Status:` lines of a page."""
    out = {}
    for k, v in HEADER_LINE.findall(body):
        out.setdefault(k, v.strip())
    return out


# ---------------------------------------------------------------------- pages

class Page:
    __slots__ = ("key", "path", "rel", "fm", "body", "problems", "text")

    def __init__(self, key, path, rel, fm, body, problems, text):
        self.key, self.path, self.rel = key, path, rel
        self.fm, self.body, self.problems, self.text = fm, body, problems, text

    @property
    def stem(self) -> str:
        return self.key.rsplit("/", 1)[-1]

    @property
    def title(self) -> str:
        t = self.fm.get("title")
        return str(t) if t else self.stem.replace("-", " ")

    @property
    def aliases(self) -> list:
        return as_list(self.fm.get("aliases"))

    @property
    def type(self) -> str:
        t = self.fm.get("type") or self.fm.get("category")
        if t:
            return str(t)
        folder = self.key.split("/", 1)[0]
        return DIR_TYPES.get(folder, "")

    @property
    def header(self) -> dict:
        return header_block(self.body)

    @property
    def status(self) -> str:
        return self.header.get("Status") or str(self.fm.get("status") or "Current")


def is_page_file(rel_parts: tuple) -> bool:
    if any(part.startswith(".") or part.startswith("_") for part in rel_parts[:-1]):
        return False
    name = rel_parts[-1]
    if not name.endswith(".md") or name in NON_PAGES or LOG_ROTATED.match(name):
        return False
    return True


def load_pages(vault: Path) -> list:
    wiki = vault / "wiki"
    pages = []
    for md in sorted(wiki.rglob("*.md")):
        rel = md.relative_to(wiki)
        if not is_page_file(rel.parts):
            continue
        text = md.read_text(encoding="utf-8", errors="replace")
        fm, body, problems = parse_frontmatter(text)
        key = str(rel.with_suffix("")).replace(os.sep, "/")
        pages.append(Page(key, md, str(rel).replace(os.sep, "/"), fm, body, problems, text))
    return pages


def norm(name: str) -> str:
    n = name.strip().lower()
    if n.endswith(".md"):
        n = n[:-3]
    return n.replace("\\", "/")


class Resolver:
    """Resolve a wikilink target to a page key: full key, then stem, title, alias."""

    def __init__(self, pages: list):
        self.by_key, self.by_name = {}, {}
        for p in pages:
            self.by_key[norm(p.key)] = p.key
        for p in pages:
            names = [p.stem, p.title] + p.aliases
            for n in names:
                k = norm(n)
                if not k:
                    continue
                self.by_name.setdefault(k, set()).add(p.key)

    def resolve(self, target: str):
        """Return (key, ambiguous_candidates)."""
        t = norm(target)
        if t.startswith("wiki/"):
            t = t[5:]
        if t in self.by_key:
            return self.by_key[t], []
        cands = self.by_name.get(t) or self.by_name.get(t.rsplit("/", 1)[-1])
        if not cands:
            return None, []
        if len(cands) == 1:
            return next(iter(cands)), []
        return None, sorted(cands)


def iter_wikilinks(text: str):
    """Yield (target, heading, label, is_embed, match) for page links.

    Embeds of non-markdown files (images, PDFs) are skipped.
    """
    for m in WIKILINK.finditer(text):
        embed, target, heading, label = m.group(1), m.group(2), m.group(3), m.group(4)
        target = (target or "").strip()
        if not target:
            continue
        ext = os.path.splitext(target)[1].lower()
        if ext and ext != ".md":
            continue
        yield target, heading, label, bool(embed), m


def build_graph(pages: list, resolver: Resolver | None = None):
    """Directed link graph. Returns (out, inb, broken, ambiguous)."""
    resolver = resolver or Resolver(pages)
    out = {p.key: set() for p in pages}
    inb = {p.key: set() for p in pages}
    broken, ambiguous = [], []
    for p in pages:
        for target, _h, _l, _e, _m in iter_wikilinks(p.body):
            key, cands = resolver.resolve(target)
            if key:
                if key != p.key:
                    out[p.key].add(key)
                    inb[key].add(p.key)
            elif cands:
                ambiguous.append((p.key, target, cands))
            else:
                broken.append((p.key, target))
    return out, inb, broken, ambiguous


def body_words(body: str) -> int:
    text = re.sub(r"```.*?```", " ", body, flags=re.S)
    return len(re.findall(r"\w+", text, flags=re.UNICODE))


def page_date(page: Page) -> str:
    for k in ("updated", "date", "created", "ingested"):
        v = page.fm.get(k)
        if isinstance(v, str) and re.match(r"^\d{4}-\d{2}-\d{2}$", v):
            return v
    return ""


def last_edit(page: Page) -> dt.date:
    """Latest of frontmatter `updated` and file mtime. Opening a file does not count."""
    dates = [dt.date.fromtimestamp(page.path.stat().st_mtime)]
    v = page.fm.get("updated")
    if isinstance(v, str):
        try:
            dates.append(dt.date.fromisoformat(v))
        except ValueError:
            pass
    return max(dates)


# ------------------------------------------------------------------------ log

def append_log(vault: Path, op: str, title: str, detail: str | None = None,
               date: str | None = None) -> str:
    if op not in LOG_OPS:
        raise SystemExit(f"[error] unknown op {op!r}; valid: {', '.join(LOG_OPS)}")
    log = vault / "wiki" / "log.md"
    if not log.exists():
        raise SystemExit(f"[error] {log} not found; run init_vault.py first")
    title = " ".join(title.split())
    header = f"## [{today(date)}] {op} | {title}"
    entry = f"\n{header}\n" + (f"{detail.strip()}\n" if detail and detail.strip() else "")
    with open(log, "a", encoding="utf-8") as fh:
        fh.write(entry)
    return header


def log_entries(vault: Path) -> list:
    log = vault / "wiki" / "log.md"
    if not log.exists():
        return []
    return LOG_HEADER.findall(log.read_text(encoding="utf-8", errors="replace"))


def schema_tags(vault: Path):
    """Backticked tokens under the `## Tag taxonomy` heading of SCHEMA.md, or None."""
    schema = vault / "SCHEMA.md"
    if not schema.exists():
        return None
    text = schema.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"^## Tag taxonomy\s*$(.*?)(?=^## |\Z)", text, flags=re.M | re.S)
    if not m:
        return None
    return set(re.findall(r"`([^`\s]+)`", m.group(1)))
