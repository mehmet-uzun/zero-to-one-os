#!/usr/bin/env python3
"""Mechanical page operations for a knowledge vault. Dry run by default; --apply writes.

Subcommands:
  rename   one atomic unit: move the file to the new slug, set the new title
           (and H1), keep the old title as an alias, rewrite every inbound link
           (pages and index; never log.md), append a log entry
  relink   point every link that resolves to page A at page B instead (the
           link half of a merge); the content merge is a judgment call done by
           hand before archiving A
  archive  set Status and Reason, optionally merged_into, turn inbound links
           into plain text marked "(archived)", move the page to archive/,
           regenerate the index, append a log entry. Nothing is deleted.
  fixfm    repair the mechanical frontmatter classes (NULL_BYTES,
           NESTED_QUOTES, MISSING_CLOSE, missing `updated` when `created`
           exists); keeps <file>.bak; never touches MISSING_OPEN or
           EMPTY_FRONTMATTER pages (usually an unfinished draft) or
           maintained_by: human pages without --owner-confirmed

Needs vaultlib.py and update_index.py from the sibling knowledge-vault-ingest skill.

Usage:
    python3 page_ops.py rename  --vault . --page concepts/price-power --to "Pricing power" [--apply]
    python3 page_ops.py relink  --vault . --page concepts/pricing-leverage --into concepts/pricing-power [--apply]
    python3 page_ops.py archive --vault . --page concepts/pricing-leverage --status Outdated \
        --reason "merged into [[concepts/pricing-power]]" --merged-into concepts/pricing-power [--apply]
    python3 page_ops.py fixfm   --vault . [--page concepts/x] [--apply]
Exit codes: 0 ok (plan printed or applied), 1 refused (collision, unknown page), 2 usage error.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

INGEST = Path(__file__).resolve().parents[2] / "knowledge-vault-ingest" / "scripts"
sys.path.insert(0, str(INGEST))
try:
    import vaultlib  # noqa: E402
    import update_index  # noqa: E402
except ImportError:
    sys.exit(f"[error] vaultlib.py not found in {INGEST}; install the knowledge-vault-ingest skill next to this one")


def yaml_str(s: str) -> str:
    if re.search(r"[:#\[\]{},&*!|>'\"%@`]", s) or s != s.strip():
        return "'" + s.replace("'", "''") + "'"
    return s


def link_files(vault: Path, pages: list, skip_key: str | None = None) -> list:
    files = [p.path for p in pages if p.key != skip_key]
    idx = vault / "wiki" / "index.md"
    if idx.exists():
        files.append(idx)
    return files


def rewrite(text: str, should, replacement):
    """Rewrite [[...]] links for which should(target) is true. Returns (text, count)."""
    count = [0]

    def sub(m):
        embed, target, heading, label = m.group(1), (m.group(2) or "").strip(), m.group(3), m.group(4)
        ext = os.path.splitext(target)[1].lower()
        if not target or (ext and ext != ".md") or not should(target):
            return m.group(0)
        count[0] += 1
        return replacement(embed, target, heading, label)
    return vaultlib.WIKILINK.sub(sub, text), count[0]


def build(embed, target, heading, label) -> str:
    return f"{embed}[[{target}" + (f"#{heading}" if heading else "") + (f"|{label}" if label else "") + "]]"


def set_frontmatter(text: str, key: str, value: str) -> str:
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return text
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if end is None:
        return text
    for i in range(1, end):
        if re.match(rf"^{re.escape(key)}:", lines[i]):
            lines[i] = f"{key}: {value}"
            return "\n".join(lines)
    lines.insert(end, f"{key}: {value}")
    return "\n".join(lines)


def add_alias(text: str, alias: str) -> str:
    lines = text.split("\n")
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if not lines or lines[0].strip() != "---" or end is None:
        return text
    for i in range(1, end):
        m = re.match(r"^aliases:\s*(.*)$", lines[i])
        if not m:
            continue
        val = m.group(1).strip()
        if val.startswith("["):
            items = vaultlib._flow_list(val) if val.endswith("]") else []
            if alias.lower() not in [str(x).lower() for x in items]:
                items.append(alias)
            lines[i] = "aliases: [" + ", ".join(yaml_str(str(x)) for x in items) + "]"
            return "\n".join(lines)
        j = i + 1
        existing = []
        while j < end and re.match(r"^\s+-\s+", lines[j]):
            existing.append(lines[j].split("-", 1)[1].strip().strip("'\"").lower())
            j += 1
        if alias.lower() not in existing:
            lines.insert(j, f"  - {yaml_str(alias)}")
        return "\n".join(lines)
    lines.insert(end, f"aliases: [{yaml_str(alias)}]")
    return "\n".join(lines)


def set_header(text: str, status: str, reason: str) -> str:
    lines = text.split("\n")
    s_idx = next((i for i, l in enumerate(lines) if l.startswith("> Status:")), None)
    if s_idx is None:
        h1 = next((i for i, l in enumerate(lines) if l.startswith("# ")), None)
        insert_at = (h1 + 1) if h1 is not None else len(lines)
        lines[insert_at:insert_at] = ["", f"> Status: {status}"]
        s_idx = insert_at + 1
    else:
        lines[s_idx] = f"> Status: {status}"
    if s_idx + 1 < len(lines) and lines[s_idx + 1].startswith("> Reason:"):
        lines[s_idx + 1] = f"> Reason: {reason}"
    else:
        lines.insert(s_idx + 1, f"> Reason: {reason}")
    return "\n".join(lines)


def resolve_page(resolver, by_key, name: str):
    key, cands = resolver.resolve(name)
    if key is None:
        raise SystemExit(f"[refused] {name!r} " + (f"is ambiguous: {cands}" if cands else "matches no page"))
    return by_key[key]


def report(plan: dict, as_json: bool) -> None:
    if as_json:
        print(json.dumps(plan, indent=2, ensure_ascii=False))
        return
    print(("APPLIED" if plan["applied"] else "DRY RUN (add --apply to write)") + f": {plan['op']}")
    for k, v in plan.items():
        if k in ("op", "applied", "files"):
            continue
        print(f"  {k}: {v}")
    for f, n in plan.get("files", {}).items():
        print(f"  links rewritten in {f}: {n}")


def cmd_rename(vault, pages, resolver, by_key, args) -> int:
    old = resolve_page(resolver, by_key, args.page)
    folder = old.key.rsplit("/", 1)[0] + "/" if "/" in old.key else ""
    new_stem = vaultlib.slugify(args.to)
    new_key = folder + new_stem
    for name in (args.to, new_stem):
        hit, cands = resolver.resolve(name)
        if (hit and hit != old.key) or (cands and set(cands) != {old.key}):
            print(f"[refused] {name!r} already names {hit or cands}; pick another name or merge instead")
            return 1
    new_path = vault / "wiki" / (new_key + ".md")
    if new_path.exists() and new_key != old.key:
        print(f"[refused] {new_path} exists")
        return 1
    old_forms = {vaultlib.norm(old.key), vaultlib.norm(old.stem), vaultlib.norm(old.title)}

    def should(target):
        t = vaultlib.norm(target)
        t = t[5:] if t.startswith("wiki/") else t
        return t in old_forms and resolver.resolve(target)[0] == old.key

    def repl(embed, target, heading, label):
        new_t = new_key if "/" in target else new_stem
        if not label and vaultlib.norm(target) not in (vaultlib.norm(old.stem), vaultlib.norm(old.key)):
            label = target
        return build(embed, new_t, heading, label)

    changes, texts = {}, {}
    for f in link_files(vault, pages):
        text = f.read_text(encoding="utf-8")
        new, n = rewrite(text, should, repl)
        if n:
            changes[str(f.relative_to(vault))] = n
            texts[f] = new
    page_text = texts.get(old.path, old.path.read_text(encoding="utf-8"))
    page_text = set_frontmatter(page_text, "title", yaml_str(args.to))
    if old.title.strip().lower() != args.to.strip().lower():
        page_text = add_alias(page_text, old.title)
    page_text = re.sub(rf"^# {re.escape(old.title)}\s*$", f"# {args.to}", page_text, count=1, flags=re.M)
    plan = {"op": "rename", "from": old.key, "to": new_key, "title": args.to, "alias_kept": old.title,
            "links_rewritten": sum(changes.values()), "files": changes, "applied": False}
    if args.apply:
        for f, t in texts.items():
            if f != old.path:
                f.write_text(t, encoding="utf-8")
        new_path.parent.mkdir(parents=True, exist_ok=True)
        old.path.rename(new_path)
        new_path.write_text(page_text, encoding="utf-8")
        vaultlib.append_log(vault, "rename", f"{old.title} -> {args.to}",
                            f"{old.key} -> {new_key}; {plan['links_rewritten']} links in {len(changes)} files; "
                            f"old title kept as alias.", args.date)
        plan["applied"] = True
    report(plan, args.json)
    return 0


def cmd_relink(vault, pages, resolver, by_key, args) -> int:
    old = resolve_page(resolver, by_key, args.page)
    into = resolve_page(resolver, by_key, args.into)
    if old.key == into.key:
        print("[refused] page and target are the same")
        return 1

    def should(target):
        return resolver.resolve(target)[0] == old.key

    def repl(embed, target, heading, label):
        new_t = into.key if "/" in target else into.stem
        if not label and vaultlib.norm(target) != vaultlib.norm(into.stem):
            label = target
        return build(embed, new_t, None, label)

    def plain(embed, target, heading, label):
        # Inside the survivor a link to the absorbed page would become a self-link: keep the words only.
        return label or target.rsplit("/", 1)[-1].replace("-", " ")

    changes, texts = {}, {}
    for f in link_files(vault, pages, skip_key=old.key):
        text = f.read_text(encoding="utf-8")
        new, n = rewrite(text, should, plain if f == into.path else repl)
        if n:
            changes[str(f.relative_to(vault))] = n
            texts[f] = new
    plan = {"op": "relink", "from": old.key, "into": into.key, "links_rewritten": sum(changes.values()),
            "files": changes, "applied": False,
            "next": f"merge distinct claims into {into.key} by hand, add '{old.title}' to its aliases, then archive {old.key}"}
    if args.apply:
        for f, t in texts.items():
            f.write_text(t, encoding="utf-8")
        plan["applied"] = True
    report(plan, args.json)
    return 0


def cmd_archive(vault, pages, resolver, by_key, args) -> int:
    page = resolve_page(resolver, by_key, args.page)
    if page.fm.get("maintained_by") == "human" and not args.owner_confirmed:
        print(f"[refused] {page.key} is maintained_by: human; rerun with --owner-confirmed only after the owner named it")
        return 1
    dest = vault / "archive" / page.rel
    if dest.exists():
        print(f"[refused] {dest} exists")
        return 1
    date = vaultlib.today(args.date)

    def should(target):
        return resolver.resolve(target)[0] == page.key

    def repl(embed, target, heading, label):
        return f"{label or page.title} (archived)"

    changes, texts = {}, {}
    for f in link_files(vault, pages, skip_key=page.key):
        text = f.read_text(encoding="utf-8")
        new, n = rewrite(text, should, repl)
        if n:
            changes[str(f.relative_to(vault))] = n
            texts[f] = new
    text = set_header(page.path.read_text(encoding="utf-8"), args.status, f"{args.reason} ({date})")
    if args.merged_into:
        into = resolve_page(resolver, by_key, args.merged_into)
        text = set_frontmatter(text, "merged_into", into.key)
    plan = {"op": "archive", "page": page.key, "to": str(dest.relative_to(vault)), "status": args.status,
            "reason": args.reason, "inbound_links_unlinked": sum(changes.values()), "files": changes,
            "applied": False}
    if args.apply:
        for f, t in texts.items():
            f.write_text(t, encoding="utf-8")
        dest.parent.mkdir(parents=True, exist_ok=True)
        page.path.rename(dest)
        dest.write_text(text, encoding="utf-8")
        remaining = vaultlib.load_pages(vault)
        (vault / "wiki" / "index.md").write_text(update_index.render(vault, remaining, date), encoding="utf-8")
        vaultlib.append_log(vault, "archive", page.title,
                            f"{page.key} -> archive/{page.rel}; Status {args.status}; {args.reason}; "
                            f"{plan['inbound_links_unlinked']} inbound links made plain text.", args.date)
        plan["applied"] = True
    report(plan, args.json)
    return 0


FM_KEY = re.compile(r"^[A-Za-z0-9_-]+:")
FM_ITEM = re.compile(r"^\s+-\s+")
NESTED = re.compile(r'^([A-Za-z0-9_-]+):\s*"(.*)"\s*$')


def fix_frontmatter_text(text: str, log_dates: dict, key: str):
    """Repair the mechanical frontmatter classes. Returns (new_text, fixes)."""
    fixes = []
    if "\x00" in text:
        text = text.replace("\x00", "")
        fixes.append("NULL_BYTES")
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return text, fixes
    close = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            close = i
            break
        if lines[i].startswith("# "):
            break
    if close is None:
        last = 0
        for i in range(1, len(lines)):
            line = lines[i]
            if FM_KEY.match(line) or FM_ITEM.match(line) or not line.strip():
                if line.strip():
                    last = i
                continue
            break
        if last == 0:
            return text, fixes
        lines.insert(last + 1, "---")
        close = last + 1
        fixes.append("MISSING_CLOSE")
    for i in range(1, close):
        m = NESTED.match(lines[i])
        if m and m.group(2).count('"') > 0 and '\\"' not in m.group(2):
            lines[i] = f"{m.group(1)}: '" + m.group(2).replace("'", "''") + "'"
            fixes.append("NESTED_QUOTES")
    fm_keys = {FM_KEY.match(l).group(0)[:-1] for l in lines[1:close] if FM_KEY.match(l)}
    if "updated" not in fm_keys and "created" in fm_keys:
        created = next(l.split(":", 1)[1].strip().strip("'\"") for l in lines[1:close] if l.startswith("created:"))
        date = log_dates.get(key) or created
        lines.insert(close, f"updated: {date}")
        fixes.append("missing:updated")
    return "\n".join(lines), fixes


def last_log_dates(vault: Path) -> dict:
    """page key -> date of the last log entry whose header or detail names it."""
    log = vault / "wiki" / "log.md"
    if not log.exists():
        return {}
    out, date = {}, None
    for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
        m = vaultlib.LOG_HEADER.match(line)
        if m:
            date = m.group(1)
        if date:
            for k in re.findall(r"(?:sources|entities|concepts|comparisons|synthesis)/[\w./-]+", line):
                out[k.rstrip(".,;:)")] = date
    return out


def cmd_fixfm(vault, pages, resolver, by_key, args) -> int:
    targets = [resolve_page(resolver, by_key, args.page)] if args.page else pages
    dates = last_log_dates(vault)
    plan = {"op": "fixfm", "fixed": {}, "skipped_protected": [], "needs_owner": [], "backups": [], "applied": False}
    for p in targets:
        if "MISSING_OPEN" in p.problems or "EMPTY_FRONTMATTER" in p.problems:
            plan["needs_owner"].append(p.key)
            continue
        raw = p.path.read_text(encoding="utf-8", errors="replace")
        if re.search(r"^maintained_by:\s*['\"]?human", raw, flags=re.M) and not args.owner_confirmed:
            plan["skipped_protected"].append(p.key)
            continue
        new, fixes = fix_frontmatter_text(raw, dates, p.key)
        if not fixes:
            continue
        plan["fixed"][p.key] = fixes
        if args.apply:
            bak = p.path.with_name(p.path.name + ".bak")
            if not bak.exists():
                bak.write_text(raw, encoding="utf-8")
                plan["backups"].append(str(bak.relative_to(vault)))
            p.path.write_text(new, encoding="utf-8")
    if args.apply:
        plan["applied"] = True
        if plan["fixed"]:
            vaultlib.append_log(vault, "update", "Frontmatter repair",
                                f"{len(plan['fixed'])} page(s): " + "; ".join(
                                    f"{k} ({', '.join(v)})" for k, v in sorted(plan["fixed"].items())[:20]), args.date)
    report(plan, args.json)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Rename, relink, archive or repair vault pages (dry run unless --apply)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fixfm", help="repair NULL_BYTES, NESTED_QUOTES, MISSING_CLOSE, missing updated (.bak kept)")
    f.add_argument("--vault", required=True)
    f.add_argument("--page", help="one page; default all pages")
    f.add_argument("--apply", action="store_true")
    f.add_argument("--owner-confirmed", action="store_true", help="also touch maintained_by: human pages")
    f.add_argument("--date", help="override today's date (YYYY-MM-DD)")
    f.add_argument("--json", action="store_true")
    for name in ("rename", "relink", "archive"):
        s = sub.add_parser(name)
        s.add_argument("--vault", required=True)
        s.add_argument("--page", required=True, help="page key, file stem, title or alias")
        s.add_argument("--apply", action="store_true")
        s.add_argument("--date", help="override today's date (YYYY-MM-DD)")
        s.add_argument("--json", action="store_true")
        if name == "rename":
            s.add_argument("--to", required=True, help="new canonical title")
        if name == "relink":
            s.add_argument("--into", required=True, help="surviving page")
        if name == "archive":
            s.add_argument("--status", choices=["Outdated", "Disputed"], required=True)
            s.add_argument("--reason", required=True)
            s.add_argument("--merged-into", help="survivor key when archiving after a merge")
            s.add_argument("--owner-confirmed", action="store_true",
                           help="required for maintained_by: human pages")
    args = ap.parse_args()
    vault = vaultlib.require_vault(args.vault)
    pages = vaultlib.load_pages(vault)
    resolver = vaultlib.Resolver(pages)
    by_key = {p.key: p for p in pages}
    fn = {"rename": cmd_rename, "relink": cmd_relink, "archive": cmd_archive, "fixfm": cmd_fixfm}[args.cmd]
    return fn(vault, pages, resolver, by_key, args)


if __name__ == "__main__":
    sys.exit(main())
