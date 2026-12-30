#!/usr/bin/env python3
"""museum_search.py - find and download public-domain artwork from keyless open-access APIs.

Sources: met (The Met), cleveland (Cleveland Museum of Art), smk (National Gallery of Denmark),
wikimedia (Wikimedia Commons aggregator).

Subcommands:
  search QUERY [--source met|cleveland|smk|wikimedia|all] [--limit N] [--json]
      fresh query, public-domain filter applied in the query, license checked per result
  download --source S --id ID --out FILE [--size web|full] [--allow-attribution] [--force]
      re-fetches the live record, re-checks the license, downloads the image and writes
      FILE.credit.json with title, maker, date, license, URLs and a credit line

Standard library only. No API key. No local image pool: images are downloaded only on
`download`, into the path you give. Exit codes: 0 = ok, 1 = failure, 2 = usage error.

Examples:
  python3 museum_search.py search "lighthouse" --source met --limit 5
  python3 museum_search.py search "botanical engraving" --source all --limit 3 --json
  python3 museum_search.py download --source cleveland --id 94979 --out imgs/01-art-portrait.jpg
"""

from __future__ import annotations

import argparse
import datetime as _dt
import html
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Callable, Dict, List, Optional

TIMEOUT = 30
USER_AGENT = "article-visuals-museum-search/1.0 (open-access artwork lookup)"
MAX_BYTES = 80 * 1024 * 1024
MET = "https://collectionapi.metmuseum.org/public/collection/v1"
CLEVELAND = "https://openaccess-api.clevelandart.org/api/artworks/"
SMK = "https://api.smk.dk/api/v1"
COMMONS = "https://commons.wikimedia.org/w/api.php"
PD_MARK = "Public Domain Mark 1.0"
OPEN_LICENSES = ("public domain", "pd", "cc0", "cc-zero", "no restrictions")


class Fail(Exception):
    pass


# ---------- HTTP ----------

def http_get(url: str, accept: str = "application/json") -> bytes:
    if not url.startswith("https://"):
        raise Fail(f"refusing non-https URL: {url}")
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": accept})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            data = resp.read(MAX_BYTES + 1)
            if len(data) > MAX_BYTES:
                raise Fail(f"response larger than {MAX_BYTES // (1024 * 1024)} MB: {url}")
            ctype = resp.headers.get("Content-Type", "")
            if accept.startswith("image") and not ctype.startswith("image/"):
                raise Fail(f"expected an image, got '{ctype}' from {url}")
            return data
    except urllib.error.HTTPError as exc:
        hint = " (host may block scripted downloads; use another source)" if exc.code == 403 else ""
        raise Fail(f"HTTP {exc.code} for {url}{hint}")
    except urllib.error.URLError as exc:
        raise Fail(f"request failed for {url}: {exc.reason}")


def get_json(url: str) -> Dict:
    try:
        return json.loads(http_get(url))
    except json.JSONDecodeError as exc:
        raise Fail(f"invalid JSON from {url}: {exc}")


def strip_tags(value: Optional[str]) -> Optional[str]:
    if not value:
        return None
    text = html.unescape(re.sub(r"<[^>]+>", "", value)).strip()
    return text or None


def candidate(**kw) -> Dict:
    base = {"source": None, "id": None, "title": None, "maker": None, "date": None, "license": None,
            "license_ok": False, "attribution_required": False, "image_url": None,
            "image_url_full": None, "object_url": None, "institution": None}
    base.update(kw)
    return base


# ---------- URL builders ----------

def met_search_url(query: str) -> str:
    q = urllib.parse.urlencode({"q": query, "hasImages": "true", "isPublicDomain": "true"})
    return f"{MET}/search?{q}"


def met_object_url(object_id: str) -> str:
    return f"{MET}/objects/{urllib.parse.quote(str(object_id))}"


def cleveland_search_url(query: str, limit: int) -> str:
    q = urllib.parse.urlencode({"q": query, "cc0": "1", "has_image": "1", "limit": str(limit)})
    return f"{CLEVELAND}?{q}"


def cleveland_object_url(object_id: str) -> str:
    return f"{CLEVELAND}{urllib.parse.quote(str(object_id))}"


def smk_search_url(query: str, limit: int) -> str:
    # filters must be a repeated parameter; one concatenated value silently drops conditions
    params = [("keys", query), ("filters", "[public_domain:true]"), ("filters", "[has_image:true]"),
              ("offset", "0"), ("rows", str(limit))]
    return f"{SMK}/art/search?{urllib.parse.urlencode(params)}"


def smk_object_url(object_number: str) -> str:
    return f"{SMK}/art?{urllib.parse.urlencode({'object_number': object_number})}"


def commons_search_url(query: str, limit: int) -> str:
    params = {"action": "query", "format": "json", "generator": "search", "gsrsearch": query,
              "gsrnamespace": "6", "gsrlimit": str(limit), "prop": "imageinfo",
              "iiprop": "url|extmetadata", "iiurlwidth": "1600"}
    return f"{COMMONS}?{urllib.parse.urlencode(params)}"


def commons_file_url(title: str) -> str:
    params = {"action": "query", "format": "json", "titles": title, "prop": "imageinfo",
              "iiprop": "url|extmetadata", "iiurlwidth": "1600"}
    return f"{COMMONS}?{urllib.parse.urlencode(params)}"


# ---------- normalizers (pure) ----------

def normalize_met(obj: Dict) -> Dict:
    ok = obj.get("isPublicDomain") is True and bool(obj.get("primaryImage"))
    return candidate(
        source="met", id=str(obj.get("objectID")), title=obj.get("title") or None,
        maker=obj.get("artistDisplayName") or obj.get("culture") or None,
        date=obj.get("objectDate") or None, license="CC0" if obj.get("isPublicDomain") else "not open",
        license_ok=ok, image_url=obj.get("primaryImageSmall") or obj.get("primaryImage") or None,
        image_url_full=obj.get("primaryImage") or None, object_url=obj.get("objectURL") or None,
        institution="The Metropolitan Museum of Art")


def normalize_cleveland(item: Dict) -> Dict:
    images = item.get("images") or {}
    web = (images.get("web") or {}).get("url")
    full = (images.get("print") or {}).get("url") or (images.get("full") or {}).get("url") or web
    creators = item.get("creators") or []
    maker = creators[0].get("description") if creators and isinstance(creators[0], dict) else None
    status = item.get("share_license_status")
    return candidate(
        source="cleveland", id=str(item.get("id")), title=item.get("title") or None, maker=maker,
        date=item.get("creation_date") or None, license=status or None,
        license_ok=status == "CC0" and bool(web or full), image_url=web or full, image_url_full=full,
        object_url=item.get("url") or None, institution="Cleveland Museum of Art")


def normalize_smk(item: Dict) -> Dict:
    titles = item.get("titles") or []
    title = titles[0].get("title") if titles and isinstance(titles[0], dict) else None
    production = item.get("production") or []
    maker = production[0].get("creator") if production and isinstance(production[0], dict) else None
    dates = item.get("production_date") or []
    date = dates[0].get("period") if dates and isinstance(dates[0], dict) else None
    pd = item.get("public_domain") is True
    native = item.get("image_native")
    return candidate(
        source="smk", id=item.get("object_number"), title=title, maker=maker, date=date,
        license=PD_MARK if pd else (item.get("rights") or "not open"), license_ok=pd and bool(native),
        image_url=item.get("image_thumbnail") or native, image_url_full=native,
        object_url=item.get("frontend_url") or item.get("object_url"),
        institution="SMK, National Gallery of Denmark")


def commons_license(short_name: Optional[str]):
    name = (short_name or "").strip()
    low = name.lower()
    if any(low == lic or low.startswith(lic + " ") for lic in OPEN_LICENSES) or low.startswith("pd-"):
        return name, True, False
    if low.startswith("cc by"):
        return name, False, True
    return name or "unknown", False, False


def normalize_commons(page: Dict) -> Dict:
    info = (page.get("imageinfo") or [{}])[0]
    meta = info.get("extmetadata") or {}
    value = lambda key: (meta.get(key) or {}).get("value")  # noqa: E731
    lic, ok, attribution = commons_license(value("LicenseShortName"))
    return candidate(
        source="wikimedia", id=page.get("title"),
        title=strip_tags(value("ObjectName")) or strip_tags(value("ImageDescription")) or page.get("title"),
        maker=strip_tags(value("Artist")), date=strip_tags(value("DateTimeOriginal")), license=lic,
        license_ok=ok, attribution_required=attribution,
        image_url=info.get("thumburl") or info.get("url"), image_url_full=info.get("url"),
        object_url=info.get("descriptionurl"), institution="Wikimedia Commons")


def credit_line(c: Dict) -> str:
    parts = [p for p in (c.get("title"), c.get("maker"), c.get("date")) if p]
    head = ", ".join(parts) if parts else "Untitled"
    return f"{head}. {c.get('institution')}. {c.get('license') or 'license unknown'}."


# ---------- sources ----------

def search_met(query: str, limit: int) -> List[Dict]:
    ids = get_json(met_search_url(query)).get("objectIDs") or []
    out: List[Dict] = []
    for object_id in ids[: limit * 3]:
        c = normalize_met(get_json(met_object_url(object_id)))
        if c["license_ok"]:
            out.append(c)
        if len(out) >= limit:
            break
        time.sleep(0.05)
    return out


def search_cleveland(query: str, limit: int) -> List[Dict]:
    data = get_json(cleveland_search_url(query, limit)).get("data") or []
    return [c for c in (normalize_cleveland(i) for i in data) if c["license_ok"]][:limit]


def search_smk(query: str, limit: int) -> List[Dict]:
    items = get_json(smk_search_url(query, limit)).get("items") or []
    return [c for c in (normalize_smk(i) for i in items) if c["license_ok"]][:limit]


def search_commons(query: str, limit: int, allow_attribution: bool = False) -> List[Dict]:
    pages = (get_json(commons_search_url(query, limit * 2)).get("query") or {}).get("pages") or {}
    ordered = sorted(pages.values(), key=lambda p: p.get("index", 0))
    out = []
    for page in ordered:
        c = normalize_commons(page)
        if c["license_ok"] or (allow_attribution and c["attribution_required"]):
            out.append(c)
    return out[:limit]


def fetch_one(source: str, object_id: str) -> Dict:
    if source == "met":
        return normalize_met(get_json(met_object_url(object_id)))
    if source == "cleveland":
        return normalize_cleveland(get_json(cleveland_object_url(object_id)).get("data") or {})
    if source == "smk":
        items = get_json(smk_object_url(object_id)).get("items") or []
        if not items:
            raise Fail(f"SMK object {object_id} not found")
        return normalize_smk(items[0])
    if source == "wikimedia":
        pages = (get_json(commons_file_url(object_id)).get("query") or {}).get("pages") or {}
        page = next(iter(pages.values()), {})
        if not page or "missing" in page:
            raise Fail(f"Commons file {object_id} not found")
        return normalize_commons(page)
    raise Fail(f"unknown source '{source}'")


SEARCHERS: Dict[str, Callable[[str, int], List[Dict]]] = {
    "met": search_met, "cleveland": search_cleveland, "smk": search_smk, "wikimedia": search_commons,
}


# ---------- commands ----------

def cmd_search(args, out=sys.stdout) -> int:
    sources = list(SEARCHERS) if args.source == "all" else [args.source]
    total = 0
    for source in sources:
        try:
            if source == "wikimedia":
                results = search_commons(args.query, args.limit, args.allow_attribution)
            else:
                results = SEARCHERS[source](args.query, args.limit)
        except Fail as exc:
            print(f"WARN {source}: {exc}", file=out)
            continue
        for c in results:
            total += 1
            if args.json:
                print(json.dumps(c, ensure_ascii=False), file=out)
            else:
                print(f"{c['source']:9s} {str(c['id']):>12s}  {str(c['license']):<22s} {c['title'] or '-'}"
                      f" | {c['maker'] or '-'} | {c['date'] or '-'}", file=out)
    if not args.json:
        print(f"{total} candidate(s); download one with: download --source <s> --id <id> --out <file>",
              file=out)
    return 0 if total else 1


def cmd_download(args, fetch=fetch_one, getter=http_get, today=None) -> int:
    out = Path(args.out)
    sidecar = out.with_name(out.name + ".credit.json")
    if (out.exists() or sidecar.exists()) and not args.force:
        raise Fail(f"{out} or its credit file exists; pass --force or choose a new name")
    c = fetch(args.source, args.id)
    if not c["license_ok"] and not (args.allow_attribution and c["attribution_required"]):
        raise Fail(f"{args.source} {args.id} is not public domain on the live record (license: {c['license']})")
    url = c["image_url_full"] if args.size == "full" else (c["image_url"] or c["image_url_full"])
    if not url:
        raise Fail(f"{args.source} {args.id} has no image URL")
    data = getter(url, accept="image/*")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)
    record = dict(c)
    record.update({
        "downloaded_from": url, "size": args.size, "bytes": len(data),
        "retrieved": (today or _dt.date.today()).isoformat(), "credit": credit_line(c),
    })
    sidecar.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"OK {out} ({len(data) // 1024} KB)")
    print(f"OK {sidecar}")
    print(f"Credit: {record['credit']}")
    if c["attribution_required"]:
        print("WARN attribution is REQUIRED for this file; keep the credit line next to the image")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search")
    s.add_argument("query")
    s.add_argument("--source", choices=list(SEARCHERS) + ["all"], default="met")
    s.add_argument("--limit", type=int, default=5)
    s.add_argument("--json", action="store_true")
    s.add_argument("--allow-attribution", action="store_true", help="include CC BY files from Commons")
    s.set_defaults(func=cmd_search)
    s = sub.add_parser("download")
    s.add_argument("--source", choices=list(SEARCHERS), required=True)
    s.add_argument("--id", required=True, help="object id, SMK object number or Commons 'File:...' title")
    s.add_argument("--out", required=True)
    s.add_argument("--size", choices=("web", "full"), default="web")
    s.add_argument("--allow-attribution", action="store_true")
    s.add_argument("--force", action="store_true")
    s.set_defaults(func=cmd_download)
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except Fail as exc:
        print(f"FAIL {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
