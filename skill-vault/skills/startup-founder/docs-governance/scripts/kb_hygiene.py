#!/usr/bin/env python3
"""kb_hygiene.py: documentation and knowledge-base hygiene report.

Walks a directory of Markdown files (a repository docs tree, an exported wiki,
an Obsidian vault, an SOP folder) and reports:

  - link map: which page links to which (Markdown and [[wiki]] links)
  - orphan pages: no inbound links (entry pages such as README.md are exempt)
  - broken internal links: relative targets that do not exist
  - stale pages: last_reviewed frontmatter, else last git commit date, else mtime
  - missing-owner pages: no `owner:` in YAML frontmatter
  - glossary drift: the same acronym defined differently in two or more pages
  - glossary candidates: acronyms used in 3+ pages with no definition page
  - word budgets (optional): word counts against a ceilings manifest
  - cleanup priority: top 20 by staleness x (inbound links + 1)

The cleanup list is a review queue, not a delete list. Some orphans are
reference pages found through search; curate, do not bulk-delete.

Usage
  python3 kb_hygiene.py --input docs [--stale-days 180] [--output markdown|json]
  python3 kb_hygiene.py --input . --budgets docs/budgets.json
  python3 kb_hygiene.py --sample          # run on a small synthetic vault
  python3 kb_hygiene.py --self-test       # built-in checks, exit 0 when all pass

Exit codes: 0 report written, 1 no Markdown files found, 2 bad input.
Read-only: never modifies the scanned files. Standard library only; git is
optional (used for last-commit dates). No network access.

Adapted from kb_ingester.py in alirezarezvani/claude-skills (knowledge-ops).
"""
from __future__ import annotations

import argparse
import datetime as dt
import fnmatch
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

YAML_FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)
MD_LINK_RE = re.compile(r"(?<!!)\[([^\]]*)\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
IMG_LINK_RE = re.compile(r"!\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
WIKI_LINK_RE = re.compile(r"\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]+)?\]\]")
ACRONYM_RE = re.compile(r"\b([A-Z]{2,6})\b")
ACRONYM_DEF_RE = re.compile(
    r"\b((?:[A-Z][A-Za-z]+\s+){1,4}[A-Z][A-Za-z]+)\s*\(([A-Z]{2,6})\)"
    r"|\b([A-Z]{2,6})\s*\(((?:[A-Z][A-Za-z]+\s+){1,4}[A-Z][A-Za-z]+)\)"
)
SCHEME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
EXCLUDED_DIRS = {".git", "node_modules", "vendor", "third_party", ".venv", "venv",
                 "site-packages", "dist", "build", "__pycache__", ".next", ".cache",
                 "target", ".tox"}
DEFAULT_ENTRY = {"readme.md", "index.md", "agents.md", "claude.md", "contributing.md",
                 "changelog.md", "security.md", "license.md", "code_of_conduct.md"}
COMMON_ACRONYMS = {"API", "URL", "HTTP", "HTTPS", "JSON", "YAML", "HTML", "CSS", "SQL",
                   "CLI", "UI", "UX", "ID", "OK", "TODO", "FAQ", "PDF", "CSV", "MD",
                   "README", "SSH", "TLS", "DNS", "TCP", "UDP", "IP", "OS", "CI", "CD",
                   "PR", "AWS", "GCP", "JS", "TS", "UTC", "ISO", "MIT", "XML", "NOTE"}
MAX_FILES = 5000
MAX_BYTES = 2 * 1024 * 1024


@dataclass
class PageInfo:
    path: Path
    rel: str
    title: str = ""
    owner: str = ""
    last_reviewed: str = ""
    age_days: int = 0
    age_source: str = "mtime"
    outbound_links: list = field(default_factory=list)
    broken_links: list = field(default_factory=list)
    inbound_link_count: int = 0
    acronyms_used: list = field(default_factory=list)
    acronym_definitions: dict = field(default_factory=dict)
    word_count: int = 0
    is_entry: bool = False


def _parse_frontmatter(text: str) -> dict:
    m = YAML_FRONTMATTER_RE.match(text)
    if not m:
        return {}
    fm = {}
    for line in m.group(1).splitlines():
        if ":" in line and not line.startswith((" ", "\t", "-")):
            k, _, v = line.partition(":")
            fm[k.strip().lower()] = v.strip().strip('"').strip("'")
    return fm


def _strip_code(text: str) -> str:
    """Drop fenced code blocks and inline code so examples do not count as links."""
    kept, fenced, fence = [], False, ""
    for line in text.splitlines():
        s = line.lstrip()
        if s.startswith("```") or s.startswith("~~~"):
            marker = s[:3]
            if not fenced:
                fenced, fence = True, marker
            elif marker == fence:
                fenced = False
            continue
        if not fenced:
            kept.append(re.sub(r"`[^`]*`", " ", line))
    return "\n".join(kept)


def _extract_title(text: str, path: Path) -> str:
    for line in text.splitlines():
        m = re.match(r"^#\s+(.+)$", line)
        if m:
            return m.group(1).strip()
    return path.stem.replace("-", " ").replace("_", " ").title()


def _extract_links(text: str):
    links = []
    for m in MD_LINK_RE.finditer(text):
        links.append(("md", m.group(2).strip()))
    for m in IMG_LINK_RE.finditer(text):
        links.append(("asset", m.group(1).strip()))
    for m in WIKI_LINK_RE.finditer(text):
        links.append(("wiki", m.group(1).strip()))
    return links


def _extract_acronyms(text: str):
    acronyms = [a for a in ACRONYM_RE.findall(text) if a not in COMMON_ACRONYMS]
    defs = {}
    for m in ACRONYM_DEF_RE.finditer(text):
        if m.group(1) and m.group(2):
            defs[m.group(2)] = m.group(1).strip()
        elif m.group(3) and m.group(4):
            defs[m.group(3)] = m.group(4).strip()
    return acronyms, defs


def _iter_markdown(root: Path, excludes):
    count = 0
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in EXCLUDED_DIRS)
        for name in sorted(filenames):
            if not name.lower().endswith((".md", ".mdx")):
                continue
            full = Path(dirpath) / name
            rel = full.relative_to(root).as_posix()
            if any(fnmatch.fnmatch(rel, g) for g in excludes):
                continue
            yield full, rel
            count += 1
            if count >= MAX_FILES:
                return


def _git(args, cwd, timeout=20):
    try:
        proc = subprocess.run(["git", "-c", "core.quotePath=false", *args], cwd=cwd,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              timeout=timeout, env=dict(os.environ, GIT_OPTIONAL_LOCKS="0"))
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    return proc.stdout.decode("utf-8", "replace")


def git_dates(root: Path):
    """Return ({rel: last commit epoch}, {rel with uncommitted changes}) or (None, None)."""
    if _git(["rev-parse", "--is-inside-work-tree"], root) is None:
        return None, None
    out = _git(["log", "--no-renames", "--format=%x00%ct", "--name-only", "--relative",
                "--", "*.md", "*.mdx"], root, timeout=30)
    if out is None:
        return None, None
    dates, ts = {}, None
    for line in out.splitlines():
        if line.startswith("\0"):
            try:
                ts = int(line[1:])
            except ValueError:
                ts = None
        elif line.strip() and ts is not None and line not in dates:
            dates[line] = ts
    dirty = set()
    status = _git(["status", "--porcelain", "--untracked-files=all", "--", "."], root) or ""
    top = (_git(["rev-parse", "--show-toplevel"], root) or "").strip()
    for line in status.splitlines():
        p = line[3:].split(" -> ")[-1].strip().strip('"')
        if top:
            try:
                p = os.path.relpath(os.path.join(top, p), root).replace(os.sep, "/")
            except ValueError:
                continue
        dirty.add(p)
    return dates, dirty


def _resolve(target: str, source: Path, root: Path, site_root=None):
    """Return (kind, resolved) for a link target.

    kind is external, anchor, site (root-absolute route of a docs site, skipped unless
    site_root is given) or local.
    """
    if not target or target.startswith("#"):
        return "anchor", None
    if SCHEME_RE.match(target) or target.startswith("//"):
        return "external", None
    clean = target.split("#")[0].split("?")[0]
    if not clean:
        return "anchor", None
    if clean.startswith("/"):
        if site_root is None:
            return "site", None
        return "local", (site_root / clean.lstrip("/")).resolve()
    return "local", (source.parent / clean).resolve()


def walk_vault(root: Path, stale_days: int = 365, use_git: bool = True,
               entries=None, excludes=(), site_root=None, stats=None):
    """Walk a directory tree and return a list of PageInfo objects."""
    entries = {e.lower() for e in (entries or DEFAULT_ENTRY)}
    now = dt.datetime.now().timestamp()
    dates, dirty = (git_dates(root) if use_git else (None, None))
    pages = []
    for path, rel in _iter_markdown(root, excludes):
        try:
            if path.stat().st_size > MAX_BYTES:
                continue
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        fm = _parse_frontmatter(text)
        body = _strip_code(text)
        page = PageInfo(path=path, rel=rel)
        page.title = fm.get("title") or _extract_title(text, path)
        page.owner = fm.get("owner", "")
        page.last_reviewed = fm.get("last_reviewed", "") or fm.get("last-reviewed", "")
        if dates is not None and rel in dates and rel not in dirty:
            page.age_days, page.age_source = int((now - dates[rel]) // 86400), "git"
        elif dirty is not None and rel in dirty:
            page.age_days, page.age_source = 0, "uncommitted"
        else:
            try:
                page.age_days = int((now - path.stat().st_mtime) // 86400)
            except OSError:
                page.age_days = 0
        page.outbound_links = _extract_links(body)
        page.acronyms_used, page.acronym_definitions = _extract_acronyms(body)
        page.word_count = len(body.split())
        name = path.name.lower()
        page.is_entry = (name in entries and path.parent == root) or name in ("readme.md", "index.md")
        pages.append(page)

    by_path = {p.path.resolve(): p for p in pages}
    by_title = {p.title.lower(): p for p in pages}
    by_stem = {p.path.stem.lower(): p for p in pages}
    for src in pages:
        for kind, raw in src.outbound_links:
            if kind == "wiki":
                key = raw.lower()
                tgt = by_title.get(key) or by_stem.get(key) or by_stem.get(Path(key).stem)
                if tgt is not None and tgt is not src:
                    tgt.inbound_link_count += 1
                elif tgt is None:
                    src.broken_links.append(raw)
                continue
            how, resolved = _resolve(raw, src.path, root, site_root)
            if stats is not None:
                stats[how] = stats.get(how, 0) + 1
            if how != "local":
                continue
            target = by_path.get(resolved)
            if target is None and resolved.suffix == "":
                target = by_path.get(resolved.with_suffix(".md")) or by_path.get(resolved / "README.md") \
                    or by_path.get(resolved / "index.md")
            if target is not None:
                if target is not src:
                    target.inbound_link_count += 1
            elif not resolved.exists() and not resolved.with_suffix(".md").exists():
                src.broken_links.append(raw)
    return pages


def page_staleness(p: PageInfo, stale_days: int) -> int:
    """Days past the stale threshold (0 when fresh)."""
    if p.last_reviewed:
        try:
            lr = dt.datetime.strptime(p.last_reviewed[:10], "%Y-%m-%d")
            return max(0, (dt.datetime.now() - lr).days - stale_days)
        except ValueError:
            pass
    return max(0, p.age_days - stale_days)


def detect_orphans(pages):
    return [p for p in pages if p.inbound_link_count == 0 and not p.is_entry]


def detect_stale(pages, stale_days):
    return [p for p in pages if page_staleness(p, stale_days) > 0]


def detect_missing_owner(pages):
    return [p for p in pages if not p.owner]


def detect_broken(pages):
    return [(p, link) for p in pages for link in p.broken_links]


def detect_glossary_drift(pages):
    by_acronym = defaultdict(list)
    for p in pages:
        for ac, defin in p.acronym_definitions.items():
            by_acronym[ac].append((defin, p.rel))
    return {ac: defs for ac, defs in by_acronym.items()
            if len({d.lower() for d, _ in defs}) >= 2}


def detect_glossary_candidates(pages, min_docs: int = 3):
    """Acronyms used in >= min_docs pages with no definition page.

    An acronym counts as defined when a page whose title contains it defines it,
    or when a glossary page (file name or title contains 'glossary') defines it.
    """
    doc_count = Counter()
    defined = set()
    for p in pages:
        for ac in set(p.acronyms_used):
            doc_count[ac] += 1
        is_glossary = "glossary" in p.path.stem.lower() or "glossary" in p.title.lower()
        for ac in p.acronym_definitions:
            if is_glossary or ac in p.title:
                defined.add(ac)
    return sorted([(ac, c) for ac, c in doc_count.items() if c >= min_docs and ac not in defined],
                  key=lambda x: (-x[1], x[0]))


def cleanup_priority(pages, stale_days):
    scored = []
    for p in pages:
        staleness = page_staleness(p, stale_days)
        if staleness > 0:
            scored.append((staleness * (p.inbound_link_count + 1), staleness, p))
    scored.sort(key=lambda x: (-x[0], x[2].rel))
    return scored


def check_budgets(root: Path, pages, manifest: Path):
    """Return rows (path, words, ceiling, state) for a {path: ceiling} manifest."""
    data = json.loads(manifest.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("budget manifest must be a JSON object {path: ceiling}")
    by_rel = {p.rel: p for p in pages}
    rows = []
    for rel, ceiling in sorted(data.items()):
        if not isinstance(ceiling, int) or ceiling <= 0:
            continue
        page = by_rel.get(rel)
        if page is None:
            rows.append((rel, None, ceiling, "missing"))
            continue
        words = page.word_count
        if words > ceiling:
            state = "over"
        elif words > ceiling * 0.95:
            state = "under 5% headroom"
        else:
            state = "ok"
        rows.append((rel, words, ceiling, state))
    return rows


def _pct(n, total):
    return round(n / max(total, 1) * 100, 1)


def generate_report(root: Path, pages, stale_days: int, budgets=None, stats=None) -> str:
    orphans = detect_orphans(pages)
    stale = detect_stale(pages, stale_days)
    missing_owner = detect_missing_owner(pages)
    broken = detect_broken(pages)
    drift = detect_glossary_drift(pages)
    candidates = detect_glossary_candidates(pages)
    priority = cleanup_priority(pages, stale_days)
    sources = Counter(p.age_source for p in pages)
    lines = [
        f"# Docs hygiene report: `{root.name or root}`",
        "",
        f"Pages scanned: {len(pages)} | stale threshold: {stale_days} days | "
        f"age source: " + ", ".join(f"{k} {v}" for k, v in sorted(sources.items())),
        "",
        *([f"Root-absolute site links not checked: {stats['site']} (pass --site-root to check them)", ""]
          if stats and stats.get("site") else []),
        "| Metric | Count | % of pages |",
        "|---|---|---|",
        f"| Orphan pages (no inbound links, entry pages exempt) | {len(orphans)} | {_pct(len(orphans), len(pages))}% |",
        f"| Broken internal links | {len(broken)} | - |",
        f"| Stale pages (> {stale_days} days) | {len(stale)} | {_pct(len(stale), len(pages))}% |",
        f"| Missing-owner pages | {len(missing_owner)} | {_pct(len(missing_owner), len(pages))}% |",
        f"| Glossary drift (acronym with 2+ definitions) | {len(drift)} | - |",
        f"| Glossary candidates (acronym in 3+ pages, no definition page) | {len(candidates)} | - |",
        "",
        "## Top-20 cleanup priority (days stale x (inbound links + 1))",
        "",
    ]
    if priority:
        lines += ["| Rank | Score | Page | Inbound | Days stale | Owner |", "|---|---|---|---|---|---|"]
        for i, (score, staleness, p) in enumerate(priority[:20], start=1):
            lines.append(f"| {i} | {score} | `{p.rel}` | {p.inbound_link_count} | {staleness} | "
                         f"{p.owner or '(missing)'} |")
    else:
        lines.append("_(no stale pages)_")
    lines += ["", "## Broken internal links", ""]
    if broken:
        for p, link in broken[:50]:
            lines.append(f"- `{p.rel}` -> `{link}`")
        if len(broken) > 50:
            lines.append(f"- _(+{len(broken) - 50} more)_")
    else:
        lines.append("_(none)_")
    lines += ["", "## Orphan pages", ""]
    if orphans:
        for p in orphans[:30]:
            lines.append(f"- `{p.rel}`: {p.title}")
        if len(orphans) > 30:
            lines.append(f"- _(+{len(orphans) - 30} more)_")
    else:
        lines.append("_(none)_")
    lines += ["", "## Glossary drift", ""]
    if drift:
        for ac, defs in sorted(drift.items()):
            lines.append(f"- **{ac}**: " + "; ".join(f"`{d}` in `{s}`" for d, s in defs))
    else:
        lines.append("_(none)_")
    lines += ["", "## Glossary candidates", ""]
    if candidates:
        for ac, count in candidates[:20]:
            lines.append(f"- **{ac}**: used in {count} pages, no definition page")
    else:
        lines.append("_(none)_")
    lines += ["", "## Missing-owner pages", ""]
    if missing_owner:
        for p in missing_owner[:30]:
            lines.append(f"- `{p.rel}`")
        if len(missing_owner) > 30:
            lines.append(f"- _(+{len(missing_owner) - 30} more)_")
    else:
        lines.append("_(none)_")
    if budgets is not None:
        lines += ["", "## Word budgets", "", "| Doc | Words | Ceiling | State |", "|---|---|---|---|"]
        for rel, words, ceiling, state in budgets:
            lines.append(f"| `{rel}` | {words if words is not None else '-'} | {ceiling} | {state} |")
    lines += [
        "",
        "## Suggested order",
        "",
        "1. Fix broken links (cheap, and they hide real orphans).",
        "2. Assign owners; no other fix sticks without ownership.",
        "3. Resolve glossary drift: one canonical definition per acronym in a glossary page, linked from the others.",
        "4. Triage the top-20 list: refresh, rewrite, or archive with a reason. This is a review queue, not a delete list.",
        "5. Pair orphans with a navigation review; reference pages found through search may stay.",
        "6. Re-run this report and record the new counts.",
    ]
    return "\n".join(lines) + "\n"


def generate_json_report(root: Path, pages, stale_days: int, budgets=None) -> dict:
    priority = cleanup_priority(pages, stale_days)
    out = {
        "root": str(root),
        "page_count": len(pages),
        "stale_days_threshold": stale_days,
        "orphans": [p.rel for p in detect_orphans(pages)],
        "broken_links": [{"page": p.rel, "link": link} for p, link in detect_broken(pages)],
        "stale": [p.rel for p in detect_stale(pages, stale_days)],
        "missing_owner": [p.rel for p in detect_missing_owner(pages)],
        "glossary_drift": {ac: [{"definition": d, "page": s} for d, s in defs]
                           for ac, defs in detect_glossary_drift(pages).items()},
        "glossary_candidates": [{"acronym": ac, "pages": c} for ac, c in detect_glossary_candidates(pages)],
        "top_cleanup": [{"rank": i + 1, "score": score, "days_stale": staleness, "page": p.rel,
                         "inbound_links": p.inbound_link_count, "owner": p.owner or None}
                        for i, (score, staleness, p) in enumerate(priority[:20])],
    }
    if budgets is not None:
        out["budgets"] = [{"doc": r, "words": w, "ceiling": c, "state": s} for r, w, c, s in budgets]
    return out


SAMPLE_PAGES = {
    "index.md": "---\nowner: docs-team\nlast_reviewed: 2026-04-01\n---\n# Ops index\n\n"
                "Start with [Vendor offboarding](sops/vendor-offboarding.md) or "
                "[Incident comms](runbooks/incident-comms.md). The [Glossary](glossary.md) defines terms.\n",
    "glossary.md": "---\nowner: docs-team\nlast_reviewed: 2026-04-15\n---\n# Glossary\n\n"
                   "- Customer Success Manager (CSM): owns the post-sale relationship.\n"
                   "- Vendor Management Office (VMO): owns the vendor lifecycle.\n",
    "sops/vendor-offboarding.md": "---\nowner: ops-team\nlast_reviewed: 2026-02-01\n---\n"
                                  "# Vendor offboarding\n\nThe VMO runs this when a contract ends. "
                                  "See [Incident comms](../runbooks/incident-comms.md). The CSM is notified.\n",
    "sops/procurement-intake.md": "---\nowner: ops-team\nlast_reviewed: 2024-01-01\n---\n"
                                  "# Procurement intake\n\nThe CSM (Customer Solutions Manager) reviews it. "
                                  "See [the old form](forms/intake-v1.md).\n",
    "runbooks/incident-comms.md": "---\nlast_reviewed: 2026-03-01\n---\n# Incident comms\n\n"
                                  "Alert the on-call engineer. The CSM and VMO are informed.\n"
                                  "```\n[not a link](missing.md)\n```\n",
    "orphan-page.md": "---\nowner: acme-team\nlast_reviewed: 2026-04-01\n---\n# Orphan page\n\nNobody links here.\n",
    "old-stale-page.md": "# Old page\n\nNo frontmatter at all.\n",
    "sops/employee-onboarding.md": "---\nowner: people-team\nlast_reviewed: 2026-04-20\n---\n"
                                   "# Employee onboarding\n\nCoordinate with the CSM and VMO. "
                                   "Link: [Vendor offboarding](vendor-offboarding.md). "
                                   "Site route: [portal](/portal/access).\n",
}


def materialize_sample_vault(dest=None) -> Path:
    tmp = Path(dest) if dest else Path(tempfile.mkdtemp(prefix="kb-sample-"))
    for relpath, content in SAMPLE_PAGES.items():
        full = tmp / relpath
        full.parent.mkdir(parents=True, exist_ok=True)
        full.write_text(content, encoding="utf-8")
    old = tmp / "old-stale-page.md"
    old_ts = (dt.datetime.now() - dt.timedelta(days=720)).timestamp()
    os.utime(old, (old_ts, old_ts))
    return tmp


def self_test() -> int:
    results = []

    def check(name, cond):
        results.append(bool(cond))
        print(("PASS " if cond else "FAIL ") + name)

    with tempfile.TemporaryDirectory(prefix="kb-selftest-") as tmp:
        _self_test_body(materialize_sample_vault(tmp), check)
    failed = results.count(False)
    print(f"{len(results) - failed}/{len(results)} passed")
    return 0 if failed == 0 else 1


def _self_test_body(root: Path, check):
    pages = walk_vault(root, stale_days=365, use_git=False)
    by = {p.rel: p for p in pages}
    orphans = {p.rel for p in detect_orphans(pages)}
    check("8 pages scanned", len(pages) == 8)
    check("orphan page reported", "orphan-page.md" in orphans)
    check("root index.md exempt as entry page", "index.md" not in orphans)
    check("linked page not orphan", "glossary.md" not in orphans)
    broken = {(p.rel, link) for p, link in detect_broken(pages)}
    check("broken link reported", ("sops/procurement-intake.md", "forms/intake-v1.md") in broken)
    check("link inside code fence ignored", not any(p == "runbooks/incident-comms.md" for p, _ in broken))
    check("root-absolute site link skipped by default", not any(link == "/portal/access" for _, link in broken))
    stats = {}
    walk_vault(root, 365, use_git=False, site_root=root, stats=stats)
    check("site link checked with --site-root", stats.get("local", 0) > 0 and stats.get("site", 0) == 0)
    stale = {p.rel for p in detect_stale(pages, 365)}
    check("stale by last_reviewed", "sops/procurement-intake.md" in stale)
    check("stale by mtime fallback", "old-stale-page.md" in stale)
    check("fresh page not stale", "glossary.md" not in stale)
    check("missing owner reported", {"runbooks/incident-comms.md", "old-stale-page.md"}
          <= {p.rel for p in detect_missing_owner(pages)})
    check("glossary drift on CSM", "CSM" in detect_glossary_drift(pages))
    check("glossary page counts as definition", "VMO" not in dict(detect_glossary_candidates(pages)))
    check("inbound count", by["sops/vendor-offboarding.md"].inbound_link_count == 2)
    manifest = root / "budgets.json"
    manifest.write_text(json.dumps({"glossary.md": 10, "index.md": 500, "nope.md": 100}))
    rows = {r[0]: r[3] for r in check_budgets(root, pages, manifest)}
    check("budget over", rows.get("glossary.md") == "over")
    check("budget ok", rows.get("index.md") == "ok")
    check("budget missing doc", rows.get("nope.md") == "missing")
    report = generate_report(root, pages, 365, check_budgets(root, pages, manifest))
    check("markdown report renders", "Top-20 cleanup priority" in report and "Word budgets" in report)
    data = generate_json_report(root, pages, 365)
    check("json report has orphans", "orphan-page.md" in data["orphans"])
    bad = root / "bad.md"
    bad.write_text("---\nlast_reviewed: not-a-date\n---\n# Bad\n")
    pages2 = walk_vault(root, stale_days=365, use_git=False)
    try:
        generate_report(root, pages2, 365)
        check("invalid last_reviewed does not crash", True)
    except Exception:
        check("invalid last_reviewed does not crash", False)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Docs and KB hygiene report: orphans, broken links, "
                                             "stale, missing owner, glossary drift, word budgets.")
    ap.add_argument("--input", "-i", help="Docs or KB root directory.")
    ap.add_argument("--output", "-o", choices=["markdown", "json"], default="markdown")
    ap.add_argument("--stale-days", type=int, default=365, help="Days before a page counts as stale.")
    ap.add_argument("--budgets", help="JSON manifest {relative path: word ceiling}.")
    ap.add_argument("--entry", action="append", default=[],
                    help="Extra entry-page file name exempt from orphan checks (repeatable).")
    ap.add_argument("--exclude", action="append", default=[],
                    help="Glob of relative paths to skip, e.g. 'archive/*' (repeatable).")
    ap.add_argument("--site-root", help="Directory that root-absolute links (/x/y) resolve against; "
                                        "without it they are counted and skipped.")
    ap.add_argument("--no-git", action="store_true", help="Use file mtime instead of git commit dates.")
    ap.add_argument("--sample", action="store_true", help="Run on a synthetic vault in a temp dir.")
    ap.add_argument("--self-test", action="store_true", help="Run built-in checks.")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.sample:
        root = materialize_sample_vault()
    elif args.input:
        root = Path(args.input).resolve()
        if not root.is_dir():
            print(f"ERROR: input directory not found: {args.input}", file=sys.stderr)
            return 2
    else:
        print("ERROR: provide --input <dir>, --sample or --self-test", file=sys.stderr)
        return 2
    entries = DEFAULT_ENTRY | {e.lower() for e in args.entry}
    stats = {}
    site_root = Path(args.site_root).resolve() if args.site_root else None
    pages = walk_vault(root, args.stale_days, use_git=not args.no_git and not args.sample,
                       entries=entries, excludes=args.exclude, site_root=site_root, stats=stats)
    if not pages:
        print(f"WARNING: no Markdown files found under {root}", file=sys.stderr)
        return 1
    budgets = None
    if args.budgets:
        try:
            budgets = check_budgets(root, pages, Path(args.budgets))
        except (OSError, ValueError) as exc:
            print(f"ERROR: cannot read budget manifest: {exc}", file=sys.stderr)
            return 2
    if args.output == "json":
        print(json.dumps(generate_json_report(root, pages, args.stale_days, budgets), indent=2))
    else:
        print(generate_report(root, pages, args.stale_days, budgets, stats), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
