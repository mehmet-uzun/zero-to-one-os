#!/usr/bin/env python3
"""
Hreflang audit for one cluster (the same page in each language or region).

Collects annotations from the HTML head, the HTTP Link header and (optionally)
an XML sitemap, flags disagreement between those sources, then fetches every
alternate once to build the matrix: self-reference, return tag, valid code,
HTTP 200, indexable, canonical points to itself.

Usage:
    python3 hreflang_check.py https://example.com/page --json
    python3 hreflang_check.py https://example.com/page --sitemap https://example.com/sitemap.xml
    python3 hreflang_check.py https://example.com/page --max-alternates 20

Codes are checked by pattern and against the ISO 639-1 language list. Region
codes are checked by pattern and against known wrong values (UK, EU, UN); an
unlisted but well-formed region is reported as "verify", not as an error.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from urllib.parse import urldefrag

_SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)
from lxml import etree  # noqa: E402
from parse_html import parse_html  # noqa: E402
from seo_http import fetch  # noqa: E402
from url_safety import validate_url  # noqa: E402

ISO_639_1 = set((
    "aa ab ae af ak am an ar as av ay az ba be bg bh bi bm bn bo br bs ca ce ch co cr cs cu cv cy da de dv dz ee el en "
    "eo es et eu fa ff fi fj fo fr fy ga gd gl gn gu gv ha he hi ho hr ht hu hy hz ia id ie ig ii ik io is it iu ja jv "
    "ka kg ki kj kk kl km kn ko kr ks ku kv kw ky la lb lg li ln lo lt lu lv mg mh mi mk ml mn mr ms mt my na nb nd ne "
    "ng nl nn no nr nv ny oc oj om or os pa pi pl ps pt qu rm rn ro ru rw sa sc sd se sg si sk sl sm sn so sq sr ss st "
    "su sv sw ta te tg th ti tk tl tn to tr ts tt tw ty ug uk ur uz ve vi vo wa wo xh yi yo za zh zu"
).split())
WRONG_REGIONS = {"UK": "GB", "EU": "a specific country (EU is not an ISO 3166-1 region)", "UN": "a specific country",
                 "LA": "specific countries (Latin America is not a country)"}
WRONG_LANGS = {"eng": "en", "jp": "ja", "iw": "he", "in": "id", "ji": "yi", "cn": "zh", "kr": "ko", "gr": "el"}
LINK_HDR = re.compile(r'<([^>]+)>\s*;\s*([^,]*?)(?=,\s*<|$)')


def canonical_case(code: str) -> str:
    """Usual spelling: en-GB, zh-Hant-TW. Values are case-insensitive, so another spelling is style, not an error."""
    if code == "x-default":
        return code
    lang, *subs = code.split("-")
    return "-".join([lang.lower(), *(s.upper() if len(s) == 2 else s.title() if len(s) == 4 else s for s in subs)])


def check_code(code: str) -> list:
    """Return a list of problem strings for one hreflang value; letter case is not a problem."""
    code = canonical_case(code)
    if code == "x-default":
        return []
    if "_" in code:
        return [f"underscore in {code!r}: use a hyphen (e.g. {code.replace('_', '-')})"]
    parts = code.split("-")
    lang = parts[0]
    problems = []
    if lang in WRONG_LANGS:
        problems.append(f"{lang!r} is not valid for hreflang: use {WRONG_LANGS[lang]!r}")
    elif lang not in ISO_639_1:
        problems.append(f"language {lang!r} is not an ISO 639-1 two-letter code")
    for sub in parts[1:]:
        if re.fullmatch(r"[A-Z][a-z]{3}", sub):
            continue  # ISO 15924 script, e.g. Hant
        if re.fullmatch(r"[A-Z]{2}", sub):
            if sub in WRONG_REGIONS:
                problems.append(f"region {sub!r} is wrong: use {WRONG_REGIONS[sub]}")
            continue
        if re.fullmatch(r"\d{3}", sub):
            problems.append(f"numeric region {sub!r} (UN M.49) is not a valid hreflang region: list the specific countries")
        else:
            problems.append(f"unrecognised subtag {sub!r}")
    return problems


def norm(u: str) -> str:
    return urldefrag(u)[0]


def from_head(html: str, base: str) -> dict:
    p = parse_html(html, base)
    return {h["lang"]: norm(h["href"] or "") for h in p["hreflang"]}, p


def from_link_header(value: str) -> dict:
    out = {}
    for url, params in LINK_HDR.findall(value or ""):
        if "alternate" in params.lower():
            m = re.search(r'hreflang\s*=\s*"?([A-Za-z0-9_-]+)"?', params)
            if m:
                out[m.group(1)] = norm(url)
    return out


def from_sitemap(sitemap_url: str, page: str) -> dict:
    r = fetch(sitemap_url, follow=True, max_bytes=50 * 1024 * 1024)
    if r["error"] or r["status"] != 200:
        return {}
    try:
        root = etree.fromstring(r["text"].encode("utf-8"), etree.XMLParser(resolve_entities=False, no_network=True))
    except etree.XMLSyntaxError:
        return {}
    for u in root.iter("{*}url"):
        loc = u.find("{*}loc")
        if loc is not None and norm((loc.text or "").strip()).rstrip("/") == norm(page).rstrip("/"):
            return {x.get("hreflang"): norm(x.get("href", "")) for x in u.findall("{http://www.w3.org/1999/xhtml}link")
                    if x.get("rel") == "alternate" and x.get("hreflang")}
    return {}


def inspect(url: str) -> dict:
    r = fetch(url, follow=False)
    info = {"url": url, "status": r["status"], "error": r["error"], "head": {}, "header": {}, "canonical": None,
            "noindex": False, "redirect": None}
    if r["status"] and 300 <= r["status"] < 400:
        info["redirect"] = r["headers"].get("location")
    if r["status"] == 200:
        info["head"], p = from_head(r["text"], url)
        info["header"] = from_link_header(r["headers"].get("link", ""))
        info["canonical"] = norm(p["canonical"]) if p.get("canonical") else None
        robots = ((p.get("meta_robots") or "") + " " + r["headers"].get("x-robots-tag", "")).lower()
        info["noindex"] = "noindex" in robots
    return info


def main() -> int:
    ap = argparse.ArgumentParser(description="Hreflang cluster audit")
    ap.add_argument("url")
    ap.add_argument("--sitemap", help="XML sitemap to read hreflang from as a third signal")
    ap.add_argument("--max-alternates", type=int, default=30)
    ap.add_argument("--delay", type=float, default=0.3)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if not validate_url(a.url):
        print("Error: URL must be a public http(s) address", file=sys.stderr)
        return 2

    findings, matrix = [], []

    def add(sev, msg, where=None):
        findings.append({"severity": sev, "issue": msg, "where": where})

    page = inspect(a.url)
    if page["status"] != 200:
        print(json.dumps({"error": f"start URL returned {page['status'] or page['error']}"}))
        return 1
    sig = {"html_head": page["head"], "http_header": page["header"]}
    if a.sitemap:
        sig["sitemap"] = from_sitemap(a.sitemap, a.url)
    used = {k: v for k, v in sig.items() if v}
    if not used:
        print(json.dumps({"url": a.url, "verdict": "no hreflang found", "signals": sig}, indent=2))
        return 0
    if len(used) > 1:
        names = list(used)
        base = used[names[0]]
        for other in names[1:]:
            if used[other] != base:
                add("high", f"hreflang differs between {names[0]} and {other}: use one method consistently", a.url)
    cluster = next(iter(used.values()))

    codes = list(cluster)
    for c in codes:
        for prob in check_code(c):
            add("high", prob, c)
        if "_" not in c and c != canonical_case(c):
            add("info", f"letter case only: {canonical_case(c)!r} is the usual spelling, no fix needed", c)
    if "x-default" not in cluster:
        add("medium", "no x-default (recommended when a selector or fallback page exists)", a.url)
    if sum(1 for c in codes if c == "x-default") > 1:
        add("medium", "more than one x-default")
    if norm(a.url).rstrip("/") not in {v.rstrip("/") for v in cluster.values()}:
        add("critical", "page does not reference itself in its own hreflang set: Google asks every version to list itself", a.url)
    if page["canonical"] and page["canonical"].rstrip("/") != norm(a.url).rstrip("/"):
        add("critical", f"canonical points elsewhere ({page['canonical']}): hreflang on a non-canonical URL is ignored", a.url)
    protos = {v.split(":")[0] for v in cluster.values()}
    if len(protos) > 1:
        add("medium", "http and https mixed inside one hreflang set")

    for code, href in list(cluster.items())[: a.max_alternates]:
        time.sleep(a.delay)
        alt = page if norm(href).rstrip("/") == norm(a.url).rstrip("/") else inspect(href)
        returns = None
        if alt is not page and alt["status"] == 200:
            back = {norm(v).rstrip("/") for v in (alt["head"] or alt["header"]).values()}
            returns = norm(a.url).rstrip("/") in back
        row = {"code": code, "url": href, "status": alt["status"], "return_tag": returns,
               "canonical_self": (alt["canonical"] or href).rstrip("/") == href.rstrip("/"),
               "noindex": alt["noindex"], "code_ok": not check_code(code)}
        matrix.append(row)
        if alt["status"] != 200:
            add("high", f"alternate does not return 200 ({alt['status'] or alt['error']}"
                        f"{', redirects to ' + alt['redirect'] if alt['redirect'] else ''})", href)
        if returns is False:
            add("critical", "missing return tag: alternate does not link back to this page", href)
        if alt["status"] == 200 and not row["canonical_self"]:
            add("critical", f"alternate canonicalises to {alt['canonical']}: cross-language canonical cancels hreflang", href)
        if row["noindex"]:
            add("high", "alternate is noindex", href)

    if len(cluster) > a.max_alternates:
        add("info", f"only the first {a.max_alternates} of {len(cluster)} alternates were fetched")
    order = {"critical": 0, "high": 1, "medium": 2, "info": 3}
    findings.sort(key=lambda f: order[f["severity"]])
    out = {"url": a.url, "signals_found": {k: len(v) for k, v in used.items()}, "matrix": matrix, "findings": findings,
           "verdict": "BROKEN" if any(f["severity"] == "critical" for f in findings) else
                      ("needs work" if any(f["severity"] != "info" for f in findings) else "pass")}
    if a.json:
        print(json.dumps(out, indent=2))
    else:
        print(f"{a.url}: {out['verdict']}  signals: {out['signals_found']}")
        for r in matrix:
            print(f"  {r['code']:10} {r['status']}  return={r['return_tag']}  canonical_self={r['canonical_self']}  {r['url']}")
        for f in findings:
            print(f"  [{f['severity']}] {f['issue']} ({f['where']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
