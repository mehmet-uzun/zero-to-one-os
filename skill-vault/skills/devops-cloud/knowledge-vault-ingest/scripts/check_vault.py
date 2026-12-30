#!/usr/bin/env python3
"""Evidence and drift gate for a knowledge vault. Reads only.

Checks every current wiki page (or the pages you name):
  grounding   every number and every quotation of 8+ characters in claim prose
              appears verbatim in a raw file the same sentence cites. A
              sentence cites a raw file through a markdown link into raw/ or a
              [[wikilink]] to a source page (its `raw:` file counts). On a
              source page its own `raw:` file always counts.
  raw drift   a source page's raw_sha256 no longer matches its raw file
  code drift  pages with `> Monitored:` paths changed since `> Fingerprint: git:<sha>`
              (one git diff per distinct fingerprint)
  header      Status value, Monitored without Fingerprint, Raw links that do not resolve

Skipped on purpose: frontmatter, the header block and other `>` lines,
headings, fenced and inline code, list markers, link labels and paths.

Usage:
    python3 check_vault.py --vault .                 # report; exit 0
    python3 check_vault.py --vault . --strict        # unlinked claims are errors; exit 1 on any problem
    python3 check_vault.py --vault . --pages concepts/pricing-power sources/pricing-essay --json
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vaultlib  # noqa: E402

NUMBER = re.compile(r"(?<![\w.,])\d[\d.,]*%?(?![\w.,])")
QUOTE = re.compile(r"[\"“]([^\"”\n]{8,})[\"”]")
LIST_MARK = re.compile(r"^\s*(?:\d+[.)]|[-*+])\s+")
INLINE_CODE = re.compile(r"`[^`]*`")


META_SECTION = re.compile(r"^#{2,6}\s+how this changed\b", re.I)


def prose(body: str) -> str:
    """Claim prose only. The 'How this changed' section is page history, not claims."""
    kept, fenced, meta = [], False, False
    for line in body.splitlines():
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if not fenced and line.startswith("#"):
            meta = bool(META_SECTION.match(line))
            continue
        if fenced or meta or line.lstrip().startswith((">", "|---")):
            continue
        line = LIST_MARK.sub("", line)
        kept.append(INLINE_CODE.sub(" ", line))
    return "\n".join(kept)


def sentences(text: str):
    for para in re.split(r"\n\s*\n", text):
        para = " ".join(para.split())
        for s in re.split(r"(?<=[.!?])\s+(?=[A-Z\"“\[(])", para):
            if s.strip():
                yield s


def resolve_raw(vault: Path, page_path: Path, ref: str):
    ref = ref.split("#", 1)[0]
    cands = [(page_path.parent / ref), (vault / ref)]
    for c in cands:
        try:
            c = c.resolve()
            c.relative_to((vault / "raw").resolve())
        except (ValueError, OSError):
            continue
        if c.is_file():
            return c
    return None


def text_for(path: Path, cache: dict) -> str:
    if path not in cache:
        sib = path.with_name(path.name + ".txt")
        if path.suffix.lower() in (".pdf", ".docx", ".epub", ".mp3", ".m4a", ".wav", ".mp4") and sib.exists():
            path_text = sib.read_text(encoding="utf-8", errors="replace")
        else:
            path_text = path.read_text(encoding="utf-8", errors="replace")
        cache[path] = path_text
    return cache[path]


def check(vault: Path, only: set, strict: bool) -> dict:
    pages = vaultlib.load_pages(vault)
    resolver = vaultlib.Resolver(pages)
    by_key = {p.key: p for p in pages}
    cache = {}
    problems = defaultdict(list)
    unlinked = 0
    checked = 0
    fingerprints = defaultdict(list)

    def raw_of(p):
        r = str(p.fm.get("raw") or "").strip()
        return resolve_raw(vault, p.path, r) if r else None

    for p in pages:
        if only and p.key not in only:
            continue
        hdr = p.header
        status = hdr.get("Status", "Current")
        if status not in vaultlib.STATUSES:
            problems[p.key].append(f"header: Status {status!r} is not one of {', '.join(vaultlib.STATUSES)}")
        if status != "Current":
            continue
        checked += 1
        for ref in vaultlib.MDLINK.findall(hdr.get("Raw", "")):
            if resolve_raw(vault, p.path, ref[1]) is None:
                problems[p.key].append(f"header: Raw link {ref[1]} does not resolve inside raw/")
        mon = [m.strip() for m in hdr.get("Monitored", "").split(",") if m.strip()]
        fp = hdr.get("Fingerprint", "")
        if mon and not fp:
            problems[p.key].append("header: Monitored without Fingerprint")
        elif mon:
            fingerprints[fp.replace("git:", "", 1).strip()].append((p.key, mon))

        own = raw_of(p) if p.type == "source" else None
        if p.type == "source":
            if str(p.fm.get("raw") or "").strip() and own is None:
                problems[p.key].append(f"raw: {p.fm.get('raw')} not found inside raw/")
            sha = str(p.fm.get("raw_sha256") or "").strip()
            if own is not None and sha and vaultlib.sha256_file(own) != sha:
                problems[p.key].append(f"raw drift: {p.fm.get('raw')} changed since ingest (raw_sha256 mismatch)")

        for s in sentences(prose(p.body)):
            sources = []
            for _label, ref in vaultlib.MDLINK.findall(s):
                f = resolve_raw(vault, p.path, ref)
                if f:
                    sources.append(f)
            for target, _h, _l, _e, _m in vaultlib.iter_wikilinks(s):
                key, _c = resolver.resolve(target)
                if key and by_key[key].type == "source":
                    f = raw_of(by_key[key])
                    if f:
                        sources.append(f)
            if own is not None:
                sources.append(own)
            bare = vaultlib.MDLINK.sub(" ", vaultlib.WIKILINK.sub(" ", s))
            items = [(n, True) for n in NUMBER.findall(bare)] + [(q, False) for q in QUOTE.findall(bare)]
            for item, is_num in items:
                if not sources:
                    unlinked += 1
                    if strict:
                        problems[p.key].append(f"unlinked claim: {item!r} has no source in its sentence")
                    continue
                token = re.compile(r"(?<![\w.,])" + re.escape(item) + r"(?![\w.,])")
                ok = any((token.search(text_for(f, cache)) if is_num else item in text_for(f, cache)) for f in sources)
                if not ok:
                    names = ", ".join(sorted({str(f.relative_to(vault)) for f in sources}))
                    problems[p.key].append(f"grounding: {item!r} not found verbatim in {names}")

    for sha, entries in fingerprints.items():
        paths = sorted({m for _k, mon in entries for m in mon})
        res = subprocess.run(["git", "-C", str(vault), "diff", "--name-only", f"{sha}..HEAD", "--", *paths],
                             capture_output=True, text=True, check=False)
        if res.returncode != 0:
            for key, _mon in entries:
                problems[key].append(f"code drift: git cannot compare {sha}: {res.stderr.strip() or 'unknown fingerprint'}")
            continue
        changed = [c for c in res.stdout.splitlines() if c.strip()]
        for key, mon in entries:
            hit = [c for c in changed if any(c == m or c.startswith(m.rstrip("/") + "/") for m in mon)]
            if hit:
                problems[key].append(f"code drift since git:{sha}: {', '.join(hit[:5])}")

    return {"vault": str(vault), "pages_checked": checked, "unlinked_claims": unlinked,
            "problem_count": sum(len(v) for v in problems.values()), "problems": dict(problems)}


def main() -> int:
    ap = argparse.ArgumentParser(description="Grounding, raw drift and code drift checks")
    ap.add_argument("--vault", required=True)
    ap.add_argument("--pages", nargs="*", default=[], help="page keys such as concepts/pricing-power")
    ap.add_argument("--strict", action="store_true", help="unlinked claims count; exit 1 on any problem")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    vault = vaultlib.require_vault(args.vault)
    only = {k[:-3] if k.endswith(".md") else k for k in (x.replace(os.sep, "/").replace("wiki/", "", 1) for x in args.pages)}
    r = check(vault, only, args.strict)
    if args.json:
        print(json.dumps(r, indent=2, ensure_ascii=False))
    else:
        for key, items in sorted(r["problems"].items()):
            for it in items:
                print(f"{key}: {it}")
        print(f"{r['pages_checked']} page(s) checked, {r['problem_count']} problem(s), "
              f"{r['unlinked_claims']} claim(s) without a source in their sentence"
              + ("" if args.strict else " (not errors without --strict)"))
    return 1 if (args.strict and r["problem_count"]) else 0


if __name__ == "__main__":
    sys.exit(main())
