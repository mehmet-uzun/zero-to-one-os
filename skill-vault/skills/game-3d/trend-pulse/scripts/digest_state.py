#!/usr/bin/env python3
"""digest_state.py - state and deterministic checks for a recurring news or release digest.

Stdlib only, no network. One JSON state file per digest.

  init      create the state file
  check     run the candidate verifier: freshness window (mechanical date
            check), independent sources, source tier, and dedup against the
            last N delivered runs (URL first, title similarity as fallback).
            Covered stories pass only as material updates, marked "Update:".
  sections  split a changelog page (plain text) on date headings, hash each
            section, report new or changed dates; hashes are staged, not saved
  commit    after a successful delivery only: store delivered URLs and titles
            and apply staged section hashes. A failed delivery never commits,
            so the same items are retried next run.

Candidates file (JSON list):
  [{"title": "...", "url": "https://...", "published": "2026-05-14",
    "material_update": false,
    "sources": [{"url": "https://...", "tier": 1}, {"url": "https://...", "tier": 2}]}]
  tier 1 = official or primary record, 2 = established publication,
  3 = community post or unverified account

Usage:
  python3 digest_state.py init --state digest.json --name acme-releases
  python3 digest_state.py check --state digest.json --candidates cand.json --today 2026-05-15 [--fresh-days 7] [--min-sources 2] [--allow-primary-single]
  python3 digest_state.py sections --state digest.json --page-url https://example.com/changelog --text page.txt
  python3 digest_state.py commit --state digest.json --delivered delivered.json --today 2026-05-15
  python3 digest_state.py --selftest
"""

import argparse
import hashlib
import json
import re
import sys
import tempfile
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

DATE_LINE = re.compile(r"^\s*(?:#+\s*)?(\d{4}-\d{2}-\d{2})\s*$")
STOP = {"a", "an", "the", "of", "to", "in", "on", "for", "and", "or", "with", "is", "are", "new", "update"}


def norm_url(url):
    p = urlsplit((url or "").strip())
    host = p.netloc.lower()
    host = host[4:] if host.startswith("www.") else host
    q = "&".join(x for x in p.query.split("&") if x and not x.lower().startswith("utm_"))
    return urlunsplit(("https", host, p.path.rstrip("/") or "/", q, ""))


def host_of(url):
    return urlsplit(norm_url(url)).netloc


def title_tokens(title):
    return {t for t in re.findall(r"[a-z0-9]+", (title or "").lower()) if t not in STOP and len(t) > 1}


def similar(a, b, threshold=0.6):
    ta, tb = title_tokens(a), title_tokens(b)
    if not ta or not tb:
        return False
    return len(ta & tb) / len(ta | tb) >= threshold


def load_state(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def save_state(path, state):
    Path(path).write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")


def memory(state, runs):
    recent = state.get("runs", [])[-runs:] if runs > 0 else []
    urls, titles = {}, []
    for r in recent:
        for item in r.get("items", []):
            urls.setdefault(norm_url(item["url"]), r["date"])
            titles.append((item.get("title", ""), r["date"]))
    return urls, titles


def check(state, candidates, today, fresh_days, min_sources, allow_primary_single, runs):
    urls, titles = memory(state, runs)
    kept, rejected = [], []
    batch_urls, batch_titles = set(), []
    for c in candidates:
        title, url = c.get("title", ""), c.get("url", "")
        reasons = []
        try:
            pub = date.fromisoformat(str(c.get("published", ""))[:10])
            age = (today - pub).days
            if age < 0:
                reasons.append(f"published date {pub} is in the future")
            elif age > fresh_days:
                reasons.append(f"older than {fresh_days} days ({pub})")
        except ValueError:
            reasons.append("no verifiable publication date")
        srcs = c.get("sources") or ([{"url": url, "tier": c.get("tier")}] if url else [])
        hosts = {host_of(s.get("url", "")) for s in srcs if s.get("url")}
        tiers = [s.get("tier") for s in srcs]
        if any(t not in (1, 2, 3) for t in tiers):
            reasons.append("every source needs a tier 1, 2 or 3")
        elif tiers and min(tiers) == 3:
            reasons.append("only tier 3 sources: cross-reference with a tier 1 or 2 source")
        primary_ok = allow_primary_single and 1 in tiers
        if len(hosts) < min_sources and not primary_ok:
            reasons.append(f"{len(hosts)} independent source(s), need {min_sources}")
        nu = norm_url(url)
        prior = urls.get(nu)
        if prior is None:
            prior = next((d for t, d in titles if similar(title, t)), None)
        if nu in batch_urls or any(similar(title, t) for t in batch_titles):
            reasons.append("duplicate inside this batch")
        label = title
        if prior is not None:
            if c.get("material_update"):
                label = f"Update: {title} (first covered {prior})"
            else:
                reasons.append(f"already covered on {prior}; not a material update")
        if reasons:
            rejected.append({"title": title, "url": url, "reasons": reasons})
        else:
            kept.append({"title": label, "url": url, "published": c.get("published"),
                         "sources": len(hosts), "best_tier": min(tiers) if tiers else None})
            batch_urls.add(nu)
            batch_titles.append(title)
    return {"today": today.isoformat(), "kept": kept, "rejected": rejected,
            "rules": {"fresh_days": fresh_days, "min_sources": min_sources,
                      "allow_primary_single": allow_primary_single, "dedup_runs": runs}}


def split_sections(text):
    sections, current, buf = {}, None, []
    for line in text.splitlines():
        m = DATE_LINE.match(line)
        if m:
            if current:
                sections[current] = "\n".join(buf)
            current, buf = m.group(1), []
        elif current and line.strip():
            buf.append(" ".join(line.split()))
    if current:
        sections[current] = "\n".join(buf)
    return {d: hashlib.sha256(body.encode("utf-8")).hexdigest() for d, body in sections.items()}


def cmd_sections(state, page_url, text):
    hashes = split_sections(text)
    known = state.setdefault("sections", {}).get(page_url, {})
    new = sorted(d for d in hashes if d not in known)
    changed = sorted(d for d in hashes if d in known and known[d] != hashes[d])
    state.setdefault("pending_sections", {})[page_url] = hashes
    return {"page": page_url, "sections": len(hashes), "new": new, "changed": changed,
            "note": "report only new and changed dates; hashes apply on commit"}


def cmd_commit(state, delivered, today):
    items = [{"title": d.get("title", ""), "url": d.get("url", "")} for d in delivered if d.get("url")]
    state.setdefault("runs", []).append({"date": today.isoformat(), "items": items})
    for page, hashes in state.pop("pending_sections", {}).items():
        state.setdefault("sections", {})[page] = hashes
    state["last_success"] = today.isoformat()
    return {"committed_items": len(items), "runs_stored": len(state["runs"])}


def selftest():
    with tempfile.TemporaryDirectory() as d:
        sp = Path(d) / "s.json"
        save_state(sp, {"name": "t", "runs": [], "sections": {}})
        st = load_state(sp)
        today = date(2026, 5, 15)
        cands = [
            {"title": "Acme 2.0 released with plugin API", "url": "https://acme.example/blog/2-0",
             "published": "2026-05-14", "sources": [{"url": "https://acme.example/blog/2-0", "tier": 1},
                                                    {"url": "https://news.example/acme-2", "tier": 2}]},
            {"title": "Old story", "url": "https://news.example/old", "published": "2026-04-01",
             "sources": [{"url": "https://a.example/x", "tier": 2}, {"url": "https://b.example/y", "tier": 2}]},
            {"title": "Rumour about Acme", "url": "https://forum.example/t/1", "published": "2026-05-14",
             "sources": [{"url": "https://forum.example/t/1", "tier": 3}]},
        ]
        r = check(st, cands, today, 7, 2, False, 3)
        assert [k["url"] for k in r["kept"]] == ["https://acme.example/blog/2-0"], r
        assert len(r["rejected"]) == 2, r
        cmd_commit(st, r["kept"], today)
        again = [dict(cands[0], url="https://www.acme.example/blog/2-0/?utm_source=x")]
        r2 = check(st, again, date(2026, 5, 16), 7, 2, False, 3)
        assert not r2["kept"] and "already covered" in r2["rejected"][0]["reasons"][0], r2
        upd = [dict(cands[0], title="Acme 2.0 plugin API released, security fix", material_update=True,
                    url="https://acme.example/blog/2-0-1")]
        r3 = check(st, upd, date(2026, 5, 16), 7, 2, False, 3)
        assert r3["kept"] and r3["kept"][0]["title"].startswith("Update:"), r3
        page = "2026-05-14\n- Added X\n\n## 2026-05-01\n- Fixed Y\n"
        s1 = cmd_sections(st, "https://acme.example/changelog", page)
        assert s1["new"] == ["2026-05-01", "2026-05-14"], s1
        assert "https://acme.example/changelog" not in st["sections"], "hashes must wait for commit"
        cmd_commit(st, [], today)
        s2 = cmd_sections(st, "https://acme.example/changelog", page.replace("Added X", "Added X and Z"))
        assert s2["changed"] == ["2026-05-14"] and not s2["new"], s2
    return "selftest OK"


def main(argv):
    ap = argparse.ArgumentParser(description="State and checks for a recurring digest.")
    ap.add_argument("command", nargs="?", choices=["init", "check", "sections", "commit"])
    ap.add_argument("--state")
    ap.add_argument("--name", default="digest")
    ap.add_argument("--candidates")
    ap.add_argument("--delivered")
    ap.add_argument("--page-url")
    ap.add_argument("--text", help="plain-text copy of the changelog page")
    ap.add_argument("--today", help="YYYY-MM-DD from the system clock (default: today)")
    ap.add_argument("--fresh-days", type=int, default=7)
    ap.add_argument("--min-sources", type=int, default=2)
    ap.add_argument("--allow-primary-single", action="store_true",
                    help="a single tier-1 primary source is enough (release notes, official changelogs)")
    ap.add_argument("--dedup-runs", type=int, default=3, help="compare against the last N delivered runs")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)
    if args.selftest:
        print(selftest())
        return 0
    if not args.command or not args.state:
        ap.print_help()
        return 2
    try:
        today = date.fromisoformat(args.today) if args.today else date.today()
        if args.command == "init":
            if Path(args.state).exists():
                raise ValueError(f"state file exists: {args.state}")
            save_state(args.state, {"name": args.name, "runs": [], "sections": {}, "last_success": None})
            out = {"created": args.state}
        else:
            state = load_state(args.state)
            if args.command == "check":
                cands = json.loads(Path(args.candidates).read_text(encoding="utf-8"))
                out = check(state, cands, today, args.fresh_days, args.min_sources,
                            args.allow_primary_single, args.dedup_runs)
            elif args.command == "sections":
                out = cmd_sections(state, args.page_url, Path(args.text).read_text(encoding="utf-8"))
                save_state(args.state, state)
            else:
                delivered = json.loads(Path(args.delivered).read_text(encoding="utf-8"))
                out = cmd_commit(state, delivered, today)
                save_state(args.state, state)
    except (OSError, ValueError, TypeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
