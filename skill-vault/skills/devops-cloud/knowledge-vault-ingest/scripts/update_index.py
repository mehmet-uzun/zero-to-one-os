#!/usr/bin/env python3
"""Regenerate wiki/index.md from the frontmatter of every wiki page.

Pages are grouped by type (synthesis, comparison, concept, entity, source),
alphabetical by title, one line each. Sections with more than 50 entries are
grouped by first letter. A Gaps section lists link targets that no page
resolves yet, with how many pages point at them.

Usage:
    python3 update_index.py --vault .
    python3 update_index.py --vault . --dry-run
    python3 update_index.py --vault . --json
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vaultlib  # noqa: E402

ORDER = ["synthesis", "comparison", "concept", "entity", "source"]
SPLIT_AT = 50


def _line(p) -> str:
    summary = str(p.fm.get("summary") or "").strip()
    upd = vaultlib.page_date(p)
    meta = f" _(upd {upd})_" if upd else ""
    status = p.status
    flag = f" **{status}**" if status != "Current" else ""
    contested = " **contested**" if p.fm.get("contested") is True else ""
    return f"- [[{p.key}|{p.title}]]" + (f": {summary}" if summary else "") + flag + contested + meta


def render(vault: Path, pages: list, date: str) -> str:
    groups = defaultdict(list)
    for p in pages:
        t = p.type if p.type in ORDER else "unknown"
        groups[t].append(p)
    lines = [
        f"# Index: {vault.name}",
        "",
        f"_Generated {date} by update_index.py, {len(pages)} pages. Do not edit by hand._",
        "",
        "> Read this first, open only the pages a question needs, follow links one hop at a time.",
        "",
    ]
    for t in ORDER + ["unknown"]:
        entries = sorted(groups.get(t, []), key=lambda p: p.title.lower())
        if not entries:
            continue
        heading = "Unknown type (fix frontmatter)" if t == "unknown" else t.capitalize()
        lines += [f"## {heading} ({len(entries)})", ""]
        if len(entries) > SPLIT_AT:
            by_letter = defaultdict(list)
            for p in entries:
                first = p.title[:1].upper()
                by_letter[first if first.isalpha() else "#"].append(p)
            for letter in sorted(by_letter):
                lines += [f"### {letter}", ""]
                lines += [_line(p) for p in by_letter[letter]]
                lines.append("")
        else:
            lines += [_line(p) for p in entries]
            lines.append("")
    _out, _inb, broken, _amb = vaultlib.build_graph(pages)
    gaps = defaultdict(set)
    for src, target in broken:
        gaps[target.strip()].add(src)
    lines += [f"## Gaps ({len(gaps)})", ""]
    if gaps:
        lines.append("Linked but not written yet. Create the page in a run that has a source for it, or remove the link.")
        lines.append("")
        for target in sorted(gaps, key=str.lower):
            refs = sorted(gaps[target])
            lines.append(f"- `{target}`: linked from {len(refs)} page(s): " + ", ".join(f"[[{r}]]" for r in refs[:5]))
    else:
        lines.append("_None._")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description="Regenerate wiki/index.md from page frontmatter.")
    ap.add_argument("--vault", required=True)
    ap.add_argument("--dry-run", action="store_true", help="print instead of writing")
    ap.add_argument("--date", help="override today's date (YYYY-MM-DD)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    vault = vaultlib.require_vault(args.vault)
    pages = vaultlib.load_pages(vault)
    content = render(vault, pages, vaultlib.today(args.date))
    by_type = defaultdict(int)
    for p in pages:
        by_type[p.type or "unknown"] += 1
    summary = {"status": "ok", "total_pages": len(pages), "by_type": dict(by_type), "dry_run": args.dry_run}
    if args.dry_run:
        print(json.dumps(summary, indent=2) if args.json else content)
        return 0
    path = vault / "wiki" / "index.md"
    path.write_text(content, encoding="utf-8")
    summary["index"] = str(path)
    print(json.dumps(summary, indent=2) if args.json else f"[ok] wrote {path} ({len(pages)} pages)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
