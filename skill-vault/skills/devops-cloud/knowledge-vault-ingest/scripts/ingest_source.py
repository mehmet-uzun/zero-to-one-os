#!/usr/bin/env python3
"""Source-side helper for vault ingest. Reads only, except `manifest` which
writes manifest.json and MANIFEST.md into the folder you name.

Subcommands:
  brief    one raw file: hash, title guess, preview, word count, and whether it
           is new, unchanged since its last ingest, changed (re-ingest/merge),
           a duplicate of another raw file, or outside raw/
  pending  raw files with no source page yet, oldest first
  manifest durable state for a bulk run: every item, status derived from disk

Usage:
    python3 ingest_source.py brief --vault . raw/articles/2026-09-14-pricing.md [--json]
    python3 ingest_source.py pending --vault . [--scope raw/inbox] [--json]
    python3 ingest_source.py manifest --vault . --out ingest-runs/backfill-2026 \
        [--scope raw/articles] [--shards 3] [--note "trial 1-7 ok"]

Exit codes: 0 ok, 1 problem with the input, 2 usage error.
"""
from __future__ import annotations

import argparse
import datetime as dt
import html.parser
import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vaultlib  # noqa: E402

PREVIEW = 1200
TEXT_EXT = {".md", ".markdown", ".txt", ".html", ".htm", ".json", ".csv", ".srt", ".vtt"}
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".heic", ".bmp"}
PIPELINE = ["pending", "ingested", "linked"]


class _HTMLText(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts, self.title, self._in_title, self._skip = [], None, False, 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript"):
            self._skip += 1
        if tag == "title":
            self._in_title = True

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript") and self._skip:
            self._skip -= 1
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._skip:
            return
        if self._in_title and self.title is None and data.strip():
            self.title = data.strip()
        elif data.strip():
            self.parts.append(data.strip())


def extract(path: Path):
    """Return (text, title_guess, note)."""
    ext = path.suffix.lower()
    if ext in (".html", ".htm"):
        p = _HTMLText()
        try:
            p.feed(path.read_text(encoding="utf-8", errors="replace"))
        except Exception:
            pass
        return "\n".join(p.parts), p.title, None
    if ext == ".json":
        raw = path.read_text(encoding="utf-8", errors="replace")
        try:
            return json.dumps(json.loads(raw), indent=2, ensure_ascii=False)[:200000], None, None
        except ValueError:
            return raw, None, "json did not parse"
    if ext == ".csv":
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        return "\n".join(lines[:50]), None, f"csv preview: first 50 of {len(lines)} lines"
    if ext in TEXT_EXT or not ext:
        text = path.read_text(encoding="utf-8", errors="replace")
        fm, body, _ = vaultlib.parse_frontmatter(text)
        title = fm.get("title") if isinstance(fm.get("title"), str) else None
        if not title:
            m = re.search(r"^# (.+)$", body, flags=re.M)
            title = m.group(1).strip() if m else None
        return text, title, None
    sibling = path.with_name(path.name + ".txt")
    if sibling.exists():
        return sibling.read_text(encoding="utf-8", errors="replace"), None, f"text from {sibling.name}"
    hint = (f"binary source: write a deterministic text extraction to {sibling.name} "
            "(for PDF: pdftotext -layout <file> <file>.txt; scanned PDF: OCR first) and check its quality")
    return "", None, hint


def rel(vault: Path, path: Path) -> str:
    return str(path.resolve().relative_to(vault)).replace(os.sep, "/")


def source_pages(vault: Path):
    """raw path -> list of source pages; sha -> list of source pages."""
    pages = vaultlib.load_pages(vault)
    by_raw, by_sha = defaultdict(list), defaultdict(list)
    for p in pages:
        if p.type != "source":
            continue
        raw = str(p.fm.get("raw") or "").strip()
        if raw:
            raw = raw.lstrip("./")
            by_raw[raw].append(p)
            if raw.endswith(".txt"):
                by_raw[raw[:-4]].append(p)
        sha = str(p.fm.get("raw_sha256") or "").strip()
        if sha:
            by_sha[sha].append(p)
    return pages, by_raw, by_sha


def candidates(vault: Path, scope: str):
    base = (vault / scope).resolve()
    if not base.exists():
        raise SystemExit(f"[error] scope not found: {base}")
    out = []
    for f in sorted(base.rglob("*")):
        if not f.is_file():
            continue
        r = f.relative_to(vault).parts
        if any(part.startswith(".") for part in r):
            continue
        if f.suffix.lower() in IMAGE_EXT:
            continue
        if f.suffix.lower() == ".txt" and f.with_suffix("").exists() and f.with_suffix("").suffix:
            continue  # extraction sibling of a binary; the binary is the item
        out.append(f)
    return out


def item_date(f: Path) -> str:
    m = vaultlib.DATE_PREFIX.match(f.name)
    if m:
        return m.group(1)
    return dt.date.fromtimestamp(f.stat().st_mtime).isoformat()


def cmd_brief(args) -> int:
    vault = vaultlib.require_vault(args.vault)
    src = Path(args.file).expanduser()
    if not src.is_absolute():
        src = (Path.cwd() / src)
    src = src.resolve()
    if not src.is_file():
        print(f"[error] not a file: {src}", file=sys.stderr)
        return 1
    try:
        r = rel(vault, src)
    except ValueError:
        r = None
    sha = vaultlib.sha256_file(src)
    text, title, note = extract(src)
    title = title or re.sub(r"^\d{4}-\d{2}-\d{2}-", "", src.stem).replace("-", " ").replace("_", " ").strip().capitalize()
    pages, by_raw, by_sha = source_pages(vault)
    brief = {
        "file": str(src), "raw_path": r, "bytes": src.stat().st_size, "ext": src.suffix.lower(),
        "sha256": sha, "title_guess": title, "words": len(text.split()), "note": note,
        "preview": text[:PREVIEW],
    }
    existing = by_raw.get(r or "", [])
    dupes = [p.key for p in by_sha.get(sha, []) if str(p.fm.get("raw") or "").lstrip("./") != r]
    same_bytes = []
    raw_root = vault / "raw"
    if raw_root.exists() and r:
        for f in raw_root.rglob("*"):
            if f.is_file() and f.resolve() != src and f.stat().st_size == brief["bytes"]:
                if vaultlib.sha256_file(f) == sha:
                    same_bytes.append(rel(vault, f))
    if r is None or not r.startswith("raw/"):
        mode = "outside-raw"
        advice = ("Copy the file into raw/<kind>/ with a YYYY-MM-DD- prefix (redact first if it holds "
                  "secrets), then brief the copy. The copy is the immutable record.")
    elif existing:
        old = str(existing[0].fm.get("raw_sha256") or "")
        if old and old == sha:
            mode, advice = "unchanged", f"Already ingested as [[{existing[0].key}]] with the same hash: skip."
        else:
            mode = "changed"
            advice = (f"Re-ingest into [[{existing[0].key}]]: add a dated 'Re-ingest' section, update raw_sha256, "
                      "flag what changed; do not rewrite earlier claims.")
    elif dupes or same_bytes:
        mode = "duplicate"
        advice = "Same bytes already in the vault: stop and ask before ingesting a second copy."
    else:
        mode, advice = "new", "Ingest as a new source page."
    slug = vaultlib.slugify(title)
    suggested = f"wiki/sources/{slug}.md"
    if (vault / suggested).exists() and not existing:
        suggested = f"wiki/sources/{slug}-{sha[:6]}.md"
    brief.update({
        "mode": mode, "advice": advice,
        "existing_source_pages": [p.key for p in existing],
        "duplicate_source_pages": dupes, "identical_raw_files": same_bytes,
        "suggested_source_page": existing[0].rel if existing else suggested,
        "source_page_count": sum(1 for p in pages if p.type == "source"),
    })
    if args.json:
        print(json.dumps(brief, indent=2, ensure_ascii=False))
    else:
        for k in ("raw_path", "mode", "advice", "title_guess", "words", "sha256", "suggested_source_page", "note"):
            if brief.get(k) not in (None, ""):
                print(f"{k:22} {brief[k]}")
        for k in ("existing_source_pages", "duplicate_source_pages", "identical_raw_files"):
            if brief[k]:
                print(f"{k:22} {', '.join(brief[k])}")
        print("--- preview ---")
        print(brief["preview"])
        print("--- end preview ---")
    return 0


def _status(vault: Path, item: str, by_raw, graph):
    pages = by_raw.get(item, [])
    if not pages:
        return "pending", {}
    p = pages[0]
    out, inb = graph
    o, i = len(out.get(p.key, ())), len(inb.get(p.key, ()))
    return ("linked" if o >= 1 and i >= 1 else "ingested"), {"source_page": p.key, "out_links": o, "in_links": i}


def cmd_pending(args) -> int:
    vault = vaultlib.require_vault(args.vault)
    _pages, by_raw, _ = source_pages(vault)
    items = [f for f in candidates(vault, args.scope) if rel(vault, f) not in by_raw]
    items.sort(key=lambda f: (item_date(f), f.name))
    rows = [{"raw": rel(vault, f), "date": item_date(f), "bytes": f.stat().st_size} for f in items]
    bulk = len(rows) > args.max
    if args.json:
        print(json.dumps({"pending": len(rows), "bulk_mode_advised": bulk, "items": rows}, indent=2))
    else:
        print(f"pending: {len(rows)} (oldest first)")
        for r in rows[: args.max]:
            print(f"  {r['date']}  {r['raw']}")
        if bulk:
            print(f"[stop] more than {args.max} pending: switch to bulk mode (manifest, trial, ladder) "
                  "instead of ingesting them one by one.")
    return 0


def render_manifest(m: dict) -> str:
    s = m["summary"]
    total = s["total"] or 1
    lines = [f"# Manifest: {m['project']}", "",
             f"_Rendered from manifest.json on {m['updated']}. Do not edit by hand._", "",
             f"Scope: `{m['scope']}`", "", "| Status | Items | % |", "|---|---|---|"]
    for st in PIPELINE:
        lines.append(f"| {st} | {s.get(st, 0)} | {100 * s.get(st, 0) / total:.0f}% |")
    lines += ["", "## By group", "", "| Group | Total | " + " | ".join(PIPELINE) + " |",
              "|---|---|" + "---|" * len(PIPELINE)]
    groups = sorted(m["by_group"].items(), key=lambda kv: (kv[1].get("linked", 0) == kv[1]["total"], kv[0]))
    for g, c in groups:
        lines.append(f"| {g} | {c['total']} | " + " | ".join(str(c.get(st, 0)) for st in PIPELINE) + " |")
    marks = {"pending": "[todo]", "ingested": "[partial]", "linked": "[done]"}
    lines += ["", "## Items", ""]
    for it in m["items"]:
        extra = f" -> [[{it['outputs']['source_page']}]]" if it["outputs"].get("source_page") else ""
        lines.append(f"- {marks[it['status']]} `{it['id']}`{extra}")
    if m.get("shards"):
        lines += ["", "## Shards (disjoint; one worker each)", ""]
        for k, ids in m["shards"].items():
            lines.append(f"- shard {k}: {len(ids)} items")
    lines += ["", "## Runs", ""]
    for r in m.get("runs", []):
        lines.append(f"- {r['date']}: {r['note']}")
    return "\n".join(lines) + "\n"


def cmd_manifest(args) -> int:
    vault = vaultlib.require_vault(args.vault)
    out_dir = Path(args.out).expanduser()
    if not out_dir.is_absolute():
        out_dir = vault / out_dir
    if (vault / "wiki") in [out_dir.resolve(), *out_dir.resolve().parents]:
        print("[error] keep the manifest outside wiki/ so it is never indexed as a page", file=sys.stderr)
        return 2
    out_dir.mkdir(parents=True, exist_ok=True)
    mpath = out_dir / "manifest.json"
    old = json.loads(mpath.read_text(encoding="utf-8")) if mpath.exists() else {}
    pages, by_raw, _ = source_pages(vault)
    out, inb, _b, _a = vaultlib.build_graph(pages)
    items = []
    for f in sorted(candidates(vault, args.scope), key=lambda f: (item_date(f), f.name)):
        r = rel(vault, f)
        parts = r.split("/")
        group = parts[1] if len(parts) > 2 else "raw"
        status, outputs = _status(vault, r, by_raw, (out, inb))
        items.append({"id": r, "group": group, "date": item_date(f), "status": status, "outputs": outputs})
    summary = {"total": len(items)}
    by_group = {}
    for it in items:
        summary[it["status"]] = summary.get(it["status"], 0) + 1
        g = by_group.setdefault(it["group"], {"total": 0})
        g["total"] += 1
        g[it["status"]] = g.get(it["status"], 0) + 1
    runs = list(old.get("runs", []))
    date = vaultlib.today(args.date)
    if args.note:
        runs.append({"date": date, "note": args.note, "summary": dict(summary)})
    shards = old.get("shards", {})
    if args.shards:
        todo = [it["id"] for it in sorted(items, key=lambda i: (i["group"], i["date"], i["id"])) if it["status"] == "pending"]
        n = max(1, args.shards)
        size = (len(todo) + n - 1) // n if todo else 0
        shards = {str(k + 1): todo[k * size:(k + 1) * size] for k in range(n)} if size else {}
    m = {"version": 1, "project": out_dir.name, "vault": str(vault), "scope": args.scope,
         "updated": date, "pipeline": PIPELINE, "summary": summary, "by_group": by_group,
         "items": items, "shards": shards, "runs": runs}
    mpath.write_text(json.dumps(m, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (out_dir / "MANIFEST.md").write_text(render_manifest(m), encoding="utf-8")
    if args.json:
        print(json.dumps({"manifest": str(mpath), "summary": summary, "shards": {k: len(v) for k, v in shards.items()}}, indent=2))
    else:
        print(f"[ok] {mpath}")
        print("     " + "  ".join(f"{k}={v}" for k, v in summary.items()))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Source-side helper for vault ingest")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("brief", help="describe one raw file before ingesting it")
    b.add_argument("--vault", required=True)
    b.add_argument("file")
    b.add_argument("--json", action="store_true")
    p = sub.add_parser("pending", help="raw files without a source page, oldest first")
    p.add_argument("--vault", required=True)
    p.add_argument("--scope", default="raw")
    p.add_argument("--max", type=int, default=20, help="above this, advise bulk mode")
    p.add_argument("--json", action="store_true")
    m = sub.add_parser("manifest", help="write manifest.json + MANIFEST.md for a bulk run")
    m.add_argument("--vault", required=True)
    m.add_argument("--out", required=True, help="folder for the manifest, outside wiki/")
    m.add_argument("--scope", default="raw")
    m.add_argument("--shards", type=int, default=0, help="split pending items into N disjoint shards")
    m.add_argument("--note", help="append a run record, e.g. 'trial 7 items ok'")
    m.add_argument("--date", help="override today's date (YYYY-MM-DD)")
    m.add_argument("--json", action="store_true")
    args = ap.parse_args()
    return {"brief": cmd_brief, "pending": cmd_pending, "manifest": cmd_manifest}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
