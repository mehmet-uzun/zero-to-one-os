#!/usr/bin/env python3
"""Polite, resumable, idempotent crawler for a blog, feed, sitemap or archive (stdlib only).

Subcommands (all take --out DIR, the crawl workspace):
  discover URL   find feeds, sitemaps (nested) or archive links; write DIR/candidates.json; print the count
  fetch          fetch candidates not yet done (--limit N new pages per run: the test-before-bulk ramp)
  repair         re-fetch pages recorded as empty husks, slowly; delete the ones confirmed gated
  verify         re-read every written page and compare counts with the index
  status         print DIR/_runs/STATUS.json

Safety: every request goes through safe_fetch (public addresses only, redirects re-validated, size and time
caps, TLS verified). robots.txt is obeyed (Disallow and Crawl-delay). One request at a time per host, default
1.5 s apart; 429 backs off 5 s doubling to 30 s and honors Retry-After; three 429s on one host stop the run
and keep the position. Public content only: paywall, login and challenge pages are skipped and logged, never
worked around. Fetched text is untrusted: lines that read like instructions are fenced by clean_html.py.

Exit codes: 0 ok, 1 finished with errors or an early stop, 2 usage or policy refusal.
Requirements: Python 3.10+, stdlib only; clean_html.py, safe_fetch.py and robots_rules.py in the same folder.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import re
import subprocess
import sys
import time
import types
import urllib.robotparser
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit, urlunsplit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import safe_fetch as sf  # noqa: E402
from robots_rules import RobotsRules  # noqa: E402

TRACKING = re.compile(r"^(utm_|mc_|fbclid$|gclid$|ref$|source$|igshid$|yclid$|_hsenc$|_hsmi$|spm$)", re.I)
AVOID = re.compile(r"[?&](s|replytocom|share|print|sessionid|sid|phpsessid)=|/(wp-admin|wp-json|wp-login|cart|checkout|login|logout|signin|"
                   r"account|search|tag|tags|category|categories|author|feed|comments)(/|$)|\.(jpe?g|png|gif|webp|svg|css|js|ico|zip|mp4|mp3|xml|gz)(\?|$)", re.I)
FEED_PATHS = ["/feed", "/rss", "/rss.xml", "/atom.xml", "/feed.xml", "/index.xml"]
MIN_WORDS = 50


class StopCrawl(Exception):
    pass


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def read_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def canonical(url: str) -> str:
    p = urlsplit(url.strip())
    q = [(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True) if not TRACKING.match(k)]
    path = p.path or "/"
    if len(path) > 1 and path.endswith("/"):
        path = path.rstrip("/")
    host = (p.hostname or "").lower()
    if p.port and p.port not in (80, 443):
        host += f":{p.port}"
    return urlunsplit((p.scheme.lower(), host, path, urlencode(sorted(q)), ""))


def same_site(url: str, seed: str) -> bool:
    a, b = (urlsplit(url).hostname or "").lower(), (urlsplit(seed).hostname or "").lower()
    return a.removeprefix("www.") == b.removeprefix("www.")


# ---------- polite network layer ----------

class Net:
    def __init__(self, a):
        self.delay, self.ua, self.priv = a.delay, a.user_agent, a.allow_private
        self.timeout, self.max_bytes = a.timeout, a.max_bytes
        self.last: dict[str, float] = {}
        self.c429: dict[str, int] = {}
        self.robots: dict[str, urllib.robotparser.RobotFileParser | None] = {}
        self.rules: dict[str, RobotsRules] = {}
        self.crawl_delay: dict[str, float] = {}
        self.requests = 0

    def _wait(self, host: str) -> None:
        gap = max(self.delay, self.crawl_delay.get(host, 0))
        dt = self.last.get(host, 0) + gap - time.monotonic()
        if dt > 0:
            time.sleep(dt)
        self.last[host] = time.monotonic()

    def get(self, url: str, headers: dict | None = None) -> dict:
        host = (urlsplit(url).hostname or "").lower()
        ns = types.SimpleNamespace(timeout=self.timeout, max_bytes=self.max_bytes, user_agent=self.ua,
                                   allow_private=self.priv, extra_headers=headers or {})
        for attempt in range(4):
            self._wait(host)
            self.requests += 1
            r = sf.fetch(url, ns)
            if r["status"] != 429:
                self.c429[host] = 0
                return r
            self.c429[host] = self.c429.get(host, 0) + 1
            if self.c429[host] >= 3:
                raise StopCrawl(f"3 consecutive 429 responses from {host}")
            ra = r["headers"].get("retry-after", "")
            wait = float(ra) if ra.replace(".", "", 1).isdigit() else min(5 * 2 ** attempt, 30)
            time.sleep(min(wait, 30))
        raise StopCrawl(f"rate limited by {host}")

    def allowed(self, url: str) -> bool:
        p = urlsplit(url)
        base = f"{p.scheme}://{p.netloc}"
        if base not in self.robots:
            rp = None
            try:
                r = self.get(base + "/robots.txt")
                if r["status"] == 200:
                    rp = urllib.robotparser.RobotFileParser()
                    text = r["body"].decode("utf-8", "ignore")
                    rp.parse(text.splitlines())  # Crawl-delay and Sitemap only; it knows no wildcards
                    self.rules[base] = RobotsRules(text)
                    cd = rp.crawl_delay(self.ua) or rp.crawl_delay("*")
                    if cd:
                        self.crawl_delay[(p.hostname or "").lower()] = float(cd)
            except sf.Refused:
                raise
            except (OSError, TimeoutError):
                rp = None
            self.robots[base] = rp
        rules = self.rules.get(base)
        return True if rules is None else rules.can_fetch(self.ua, url)

    def robots_sitemaps(self, base: str) -> list[str]:
        self.allowed(base + "/")
        rp = self.robots.get(base)
        return list(rp.site_maps() or []) if rp else []


# ---------- parsing ----------

def safe_xml(data: bytes):
    head = data[:4096].lower()
    if b"<!doctype" in head or b"<!entity" in head:
        raise ValueError("DTD or entity declarations refused")
    return ET.fromstring(data)


def strip_ns(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def maybe_gunzip(data: bytes, limit: int) -> bytes:
    if data[:2] == b"\x1f\x8b":
        out = gzip.GzipFile(fileobj=io.BytesIO(data)).read(limit + 1)
        if len(out) > limit:
            raise ValueError("gzip body exceeds limit")
        return out
    return data


class Links(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.alt, self.links, self.canon, self.next = [], [], None, None
        self._a = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "link":
            rel = (a.get("rel") or "").lower()
            if "alternate" in rel and (a.get("type") or "").lower() in ("application/rss+xml", "application/atom+xml") and a.get("href"):
                self.alt.append(a["href"])
            elif rel == "canonical" and a.get("href"):
                self.canon = a["href"]
            elif rel == "next" and a.get("href"):
                self.next = a["href"]
        elif tag == "a" and a.get("href"):
            self._a = [a["href"], ""]

    def handle_data(self, data):
        if self._a is not None:
            self._a[1] += data

    def handle_endtag(self, tag):
        if tag == "a" and self._a is not None:
            self.links.append((self._a[0], self._a[1].strip()))
            self._a = None


def parse_feed(data: bytes, base: str) -> tuple[list[dict], str | None]:
    root = safe_xml(maybe_gunzip(data, 20_000_000))
    items, nxt = [], None
    for el in root.iter():
        t = strip_ns(el.tag)
        if t == "link" and el.get("rel") == "next" and el.get("href"):
            nxt = urljoin(base, el.get("href"))
        if t not in ("item", "entry"):
            continue
        d = {}
        for c in el:
            ct = strip_ns(c.tag)
            if ct == "link":
                if c.get("href") and (c.get("rel") in (None, "alternate")):
                    d.setdefault("url", urljoin(base, c.get("href")))
                elif c.text and c.text.strip():
                    d.setdefault("url", urljoin(base, c.text.strip()))
            elif ct in ("title",):
                d["title"] = (c.text or "").strip()
            elif ct in ("pubDate", "published", "updated", "date"):
                d.setdefault("published", (c.text or "").strip())
            elif ct in ("encoded", "content"):
                if c.text and c.text.strip():
                    d["content"] = c.text
            elif ct in ("creator", "author"):
                d.setdefault("author", "".join(c.itertext()).strip())
        if d.get("url"):
            items.append(d)
    return items, nxt


def parse_sitemap(data: bytes, base: str) -> tuple[list[dict], list[str]]:
    root = safe_xml(maybe_gunzip(data, 50_000_000))
    urls, subs = [], []
    kind = strip_ns(root.tag)
    for el in root:
        loc = lastmod = None
        for c in el:
            if strip_ns(c.tag) == "loc":
                loc = (c.text or "").strip()
            elif strip_ns(c.tag) == "lastmod":
                lastmod = (c.text or "").strip()
        if not loc:
            continue
        (subs if kind == "sitemapindex" else urls).append(urljoin(base, loc) if kind == "sitemapindex" else {"url": urljoin(base, loc), "lastmod": lastmod})
    return urls, subs


# ---------- discovery ----------

def discover(seed: str, net: Net, a) -> dict:
    mech, cands, seen = [], {}, set()
    include = re.compile(a.include) if a.include else None
    exclude = re.compile(a.exclude) if a.exclude else None
    p = urlsplit(seed)
    base = f"{p.scheme}://{p.netloc}"

    def keep(u: str) -> bool:
        if not same_site(u, seed) or AVOID.search(u):
            return False
        if a.path_prefix and not urlsplit(u).path.startswith(a.path_prefix):
            return False
        if include and not include.search(u):
            return False
        return not (exclude and exclude.search(u))

    def add(item: dict, source: str):
        if not keep(item["url"]):
            return
        c = canonical(item["url"])
        if c in cands:
            return
        item.update(canonical=c, source=source)
        cands[c] = item

    if not net.allowed(seed):
        raise sf.Refused("robots.txt disallows the seed URL")
    home = net.get(seed)
    head = Links()
    head.feed(home["body"].decode("utf-8", "replace"))

    feed_urls = [urljoin(seed, h) for h in head.alt]
    if not feed_urls:
        feed_urls = [base + fp for fp in FEED_PATHS]
    for fu in feed_urls:
        try:
            pages = 0
            while fu and pages < a.max_archive_pages:
                r = net.get(fu)
                if r["status"] != 200:
                    break
                items, nxt = parse_feed(r["body"], fu)
                if not items:
                    break
                if pages == 0:
                    mech.append(f"feed:{fu}")
                for it in items:
                    add(it, "feed")
                pages += 1
                fu = nxt if nxt and nxt not in seen else None
                seen.add(fu)
            if pages:
                break
        except (ValueError, ET.ParseError):
            continue

    sm_urls = net.robots_sitemaps(base) or [base + "/sitemap.xml"]
    queue, done_sm = list(sm_urls), set()
    while queue and len(done_sm) < 50:
        su = queue.pop(0)
        if su in done_sm:
            continue
        done_sm.add(su)
        try:
            r = net.get(su)
            if r["status"] != 200:
                continue
            urls, subs = parse_sitemap(r["body"], su)
        except (ValueError, ET.ParseError):
            continue
        if urls or subs:
            if f"sitemap:{sm_urls[0]}" not in mech:
                mech.append(f"sitemap:{sm_urls[0]}")
        queue.extend(subs)
        for u in urls:
            add(u, "sitemap")

    if not cands:  # last resort: readability-style link extraction from the archive page, bounded
        mech.append("html-archive")
        page, walked = seed, 0
        while page and walked < a.max_archive_pages:
            r = net.get(page) if walked else home
            lk = Links()
            lk.feed(r["body"].decode("utf-8", "replace"))
            before = len(cands)
            for href, text in lk.links:
                u = urljoin(page, href)
                if len(text) >= 15 and urlsplit(u).path.count("/") >= 1:
                    add({"url": u, "title": text}, "html")
            walked += 1
            nxt = urljoin(page, lk.next) if lk.next else None
            if len(cands) == before or not nxt:
                break
            page = nxt

    out = sorted(cands.values(), key=lambda c: c.get("published") or c.get("lastmod") or "", reverse=True)
    return {"seed": seed, "discovered_at": now(), "mechanisms": mech, "count": len(out), "candidates": out}


# ---------- page processing ----------

def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return (s or "page")[:80].strip("-")


def clean(html: bytes, base_url: str, tmp: Path) -> tuple[str, dict]:
    tmp.parent.mkdir(parents=True, exist_ok=True)
    tmp.write_bytes(html)
    r = subprocess.run([sys.executable, str(HERE / "clean_html.py"), str(tmp), "--base-url", base_url],
                       capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        raise ValueError("cleaning failed (nothing from the page was used)")
    info = json.loads(r.stderr.strip().splitlines()[-1]) if r.stderr.strip() else {}
    return r.stdout, info


def process(c: dict, net: Net, out: Path, idx: dict, st: dict, a, mode: str) -> str:
    """Return outcome: written | existing | gated | blocked | robots | husk | notfound | error."""
    url, canon = c["url"], c["canonical"]
    rec = idx.get(canon)
    headers = {}
    if mode == "fetch" and rec and rec.get("status") in ("gated", "notfound", "alias", "robots", "thin", "blocked", "husk", "skipped-type"):
        return "known"
    if rec and rec.get("status") == "written" and mode == "fetch":
        if not a.incremental:
            return "existing"
        if c.get("lastmod") and rec.get("lastmod") == c.get("lastmod"):
            return "existing"
        if rec.get("etag"):
            headers["If-None-Match"] = rec["etag"]
        if rec.get("last_modified"):
            headers["If-Modified-Since"] = rec["last_modified"]
    if not net.allowed(url):
        idx[canon] = {**(rec or {}), "status": "robots", "url": url}
        return "robots"
    body, ctype, resp_headers, mechanism = None, "text/html", {}, c.get("source", "")
    if c.get("content") and len(c["content"]) > 500 and mode == "fetch" and not a.refetch:
        body, mechanism = c["content"].encode("utf-8"), "feed-content"
    else:
        r = net.get(url, headers)
        if r["status"] == 304:
            return "existing"
        resp_headers, ctype = r["headers"], r["content_type"]
        cls, detail = sf.classify(r["status"], ctype, r["body"], r["headers"])
        if cls in ("paywall", "login-wall"):
            idx[canon] = {"status": "gated", "url": url, "reason": cls}
            return "gated"
        if cls in ("challenge", "captcha"):
            idx[canon] = {"status": "blocked", "url": url, "reason": cls}
            return "blocked"
        if cls in ("not-found",):
            idx[canon] = {"status": "notfound", "url": url}
            return "notfound"
        if cls in ("http-error", "html-error-page"):
            idx[canon] = {"status": "error", "url": url, "reason": detail}
            return "error"
        if ctype and not (ctype.startswith("text/") or "xml" in ctype):
            idx[canon] = {"status": "skipped-type", "url": url, "reason": ctype}
            return "known"
        body = r["body"]
    text, info = clean(body, url, out / "_runs" / "tmp.html")
    words = info.get("words", 0)
    lk = Links()
    lk.feed(body.decode("utf-8", "replace"))
    final_canon = canonical(urljoin(url, lk.canon)) if lk.canon and same_site(urljoin(url, lk.canon), url) else canon
    if final_canon != canon:
        idx[canon] = {"status": "alias", "url": url, "of": final_canon}
        if idx.get(final_canon, {}).get("status") == "written" or final_canon in a.cand_set:
            return "known"  # the canonical page is, or will be, handled as its own candidate
        canon = final_canon  # canonical target is not a candidate: this fetch is its only copy
    if words < MIN_WORDS:
        idx[canon] = {"status": "husk", "url": url, "words": words}
        return "husk"
    title = info.get("title") or c.get("title") or urlsplit(url).path.rsplit("/", 1)[-1]
    prev = idx.get(canon, {})
    taken = {v.get("slug"): k for k, v in idx.items() if v.get("slug") and v.get("status") == "written"}
    slug = prev.get("slug") if prev.get("status") == "written" and prev.get("slug") else slugify(title)
    if slug in taken and taken[slug] != canon:  # same title, different canonical URL: disambiguate with a stable hash
        slug = f"{slug[:70]}-{hashlib.sha1(canon.encode()).hexdigest()[:6]}"
    fm = ["---", f"title: {json.dumps(title, ensure_ascii=False)}", f"url: {canon}", f"source_url: {url}",
          f"published: {c.get('published') or c.get('lastmod') or 'null'}", f"fetched_at: {now()}", f"word_count: {words}",
          f"mechanism: {mechanism}", f"untrusted_directives: {'true' if info.get('injection_lines_quoted') else 'false'}", "---", ""]
    page = out / "pages" / f"{slug}.md"
    page.parent.mkdir(parents=True, exist_ok=True)
    page.write_text("\n".join(fm) + text, encoding="utf-8")
    idx[canon] = {"status": "written", "url": url, "slug": slug, "file": f"pages/{slug}.md", "words": words,
                  "sha256": hashlib.sha256(text.encode()).hexdigest(), "lastmod": c.get("lastmod"),
                  "etag": resp_headers.get("etag"), "last_modified": resp_headers.get("last-modified"),
                  "untrusted": bool(info.get("injection_lines_quoted"))}
    return "written"


def totals(idx: dict) -> dict:
    t: dict[str, int] = {}
    for v in idx.values():
        t[v["status"]] = t.get(v["status"], 0) + 1
    return t


# ---------- commands ----------

def cmd_discover(a) -> int:
    out = Path(a.out)
    net = Net(a)
    try:
        res = discover(a.url, net, a)
    except sf.Refused as exc:
        print(f"crawl: refused: {exc}", file=sys.stderr)
        return 2
    except (StopCrawl, OSError, TimeoutError) as exc:
        print(f"crawl: stopped: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    write_json(out / "candidates.json", res)
    st = read_json(out / "_runs" / "STATUS.json", {})
    st.update(seed=a.url, mechanisms=res["mechanisms"], enumerated=res["count"], updated_at=now())
    write_json(out / "_runs" / "STATUS.json", st)
    print(f"discovered {res['count']} candidate URLs via {', '.join(res['mechanisms']) or 'nothing'} -> {out / 'candidates.json'}")
    print("report this count to the user, then ramp: fetch --limit 5, check output, --limit 10, then all")
    return 0 if res["count"] else 1


def run_loop(a, mode: str) -> int:
    out = Path(a.out)
    cand = read_json(out / "candidates.json", None)
    if not cand:
        print("crawl: run discover first (no candidates.json)", file=sys.stderr)
        return 2
    idx = read_json(out / "index.json", {})
    a.cand_set = {c["canonical"] for c in cand["candidates"]}
    st = read_json(out / "_runs" / "STATUS.json", {})
    st.setdefault("started_at", now())
    net = Net(a)
    if mode == "repair":
        todo = [{"url": v["url"], "canonical": k, "source": "repair"} for k, v in idx.items() if v.get("status") == "husk"]
    else:
        todo = cand["candidates"]
    new, stopped = 0, None
    try:
        for c in todo:
            if a.max_pages and st.get("fetched_total", 0) >= a.max_pages:
                stopped = "max-pages reached"
                break
            try:
                outcome = process(c, net, out, idx, st, a, mode)
            except StopCrawl:
                raise
            except (sf.Refused, OSError, TimeoutError, ValueError, ET.ParseError) as exc:
                idx[c["canonical"]] = {"status": "error", "url": c["url"], "reason": f"{type(exc).__name__}: {exc}"[:200]}
                outcome = "error"
            if mode == "repair" and outcome == "husk":
                idx[c["canonical"]] = {"status": "thin", "url": c["url"], "reason": "still under the word floor after a slow re-fetch"}
                outcome = "thin"
            if outcome not in ("existing", "known"):
                st["fetched_total"] = st.get("fetched_total", 0) + 1
            st["last_url"] = c["url"]
            st["totals"] = totals(idx)
            write_json(out / "index.json", idx)
            write_json(out / "_runs" / "STATUS.json", {**st, "updated_at": now()})
            print(f"{outcome:9} {c['url']}")
            if outcome == "written":
                new += 1
                if a.limit and new >= a.limit:
                    stopped = f"--limit {a.limit} reached (ramp step)"
                    break
    except StopCrawl as exc:
        stopped = f"stopped: {exc}; position kept in STATUS.json"
    st["stopped_reason"] = stopped
    st["totals"] = totals(idx)
    write_json(out / "index.json", idx)
    write_json(out / "_runs" / "STATUS.json", {**st, "updated_at": now()})
    print(summary(st, cand, stopped, new))
    return 1 if (stopped and stopped.startswith("stopped")) or st["totals"].get("error") else 0


def summary(st: dict, cand: dict, stopped, new: int) -> str:
    t = st.get("totals", {})
    return (f"SUMMARY enumerated={cand['count']} new_this_run={new} written_total={t.get('written', 0)} gated={t.get('gated', 0)} "
            f"blocked={t.get('blocked', 0)} robots={t.get('robots', 0)} husks={t.get('husk', 0)} thin={t.get('thin', 0)} "
            f"not_found={t.get('notfound', 0)} errors={t.get('error', 0)}" + (f" | {stopped}" if stopped else ""))


def cmd_verify(a) -> int:
    out = Path(a.out)
    idx = read_json(out / "index.json", {})
    written = {k: v for k, v in idx.items() if v.get("status") == "written"}
    bad = []
    for k, v in written.items():
        f = out / v["file"]
        if not f.is_file() or f.stat().st_size == 0:
            bad.append(f"missing or empty: {v['file']}")
    files = {p.name for p in (out / "pages").glob("*.md")} if (out / "pages").is_dir() else set()
    extra = files - {Path(v["file"]).name for v in written.values()}
    print(f"index written={len(written)} files={len(files)} problems={len(bad)} unindexed_files={len(extra)}")
    for b in bad[:20]:
        print("  ", b)
    return 0 if not bad and not extra else 1


def cmd_status(a) -> int:
    print(json.dumps(read_json(Path(a.out) / "_runs" / "STATUS.json", {}), indent=2))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p):
        p.add_argument("--out", required=True, help="crawl workspace directory")
        p.add_argument("--delay", type=float, default=1.5, help="seconds between requests to a host")
        p.add_argument("--timeout", type=float, default=20.0)
        p.add_argument("--max-bytes", type=int, default=5_000_000)
        p.add_argument("--user-agent", default="agentic-crawl/1.0 (polite; honors robots.txt)")
        p.add_argument("--allow-private", action="store_true", help="authorized intranet or localhost only")

    d = sub.add_parser("discover")
    d.add_argument("url")
    d.add_argument("--include", help="regex a candidate URL must match")
    d.add_argument("--exclude", help="regex that removes candidate URLs")
    d.add_argument("--path-prefix", help="keep only URLs under this path")
    d.add_argument("--max-archive-pages", type=int, default=20, help="feed pages or archive pages to walk")
    common(d)
    for name in ("fetch", "repair"):
        f = sub.add_parser(name)
        f.add_argument("--limit", type=int, default=0, help="stop after N newly written pages (ramp: 5, 10, all)")
        f.add_argument("--max-pages", type=int, default=0, help="hard cap on pages fetched in the whole crawl")
        f.add_argument("--incremental", action="store_true", help="re-fetch only changed pages (lastmod, ETag, Last-Modified)")
        f.add_argument("--refetch", action="store_true", help="ignore full content found in feeds")
        common(f)
    for name in ("verify", "status"):
        v = sub.add_parser(name)
        v.add_argument("--out", required=True)
    a = ap.parse_args()
    if a.cmd == "discover":
        return cmd_discover(a)
    if a.cmd in ("fetch", "repair"):
        return run_loop(a, a.cmd)
    return cmd_verify(a) if a.cmd == "verify" else cmd_status(a)


if __name__ == "__main__":
    sys.exit(main())
