#!/usr/bin/env python3
"""open_image_search.py - find openly licensed images in public archives and keep the credit.

Sources (keyless public APIs):
  commons    Wikimedia Commons            photographs, maps, scans, places as they look now
  openverse  Openverse                    one index over Flickr, Commons, museums, libraries
  met        The Met (Open Access)        public-domain objects, prints, photographs
  aic        Art Institute of Chicago     public-domain paintings, prints, photographs
  archive    Internet Archive (images)    scans and photographs; licences stated by uploaders
  nasa       NASA Image and Video Library Earth, space, aircraft, launches, laboratories

Only public domain, CC0, CC BY and CC BY-SA are kept. Non-commercial (NC), no-derivatives
(ND), other licences and records without a usable licence statement are rejected and
counted, never offered.

Subcommands:
  search QUERY [--source all|<list>] [--license safe|pd|<list>] [--limit N]
         [--min-width PX] [--orientation landscape|portrait|square] [--width PX] [--json]
      search only; nothing is downloaded
  get REF [REF ...] --out DIR [--download] [--width PX] [--name STEM] [--max-mb N] [--json]
      re-reads the live record and re-checks the licence; without --download it only
      prints what would be saved; with --download it saves the image into DIR with
      DIR/<file>.credit.json and an entry in DIR/credits.json
  credits --out DIR [--changed REF=NOTE ...] [--format text|html|md|json]
      credit lines for every file recorded in DIR/credits.json (offline); --changed
      records an alteration ("cropped", "recoloured"), which CC BY and BY-SA require you
      to state

Every network command prints one notice line on stderr naming the third-party hosts that
receive the request. Set OPEN_IMAGE_CONTACT (an email address or URL) to put contact
details in the User-Agent, as the Wikimedia policy asks.

Standard library only. Exit codes: 0 ok, 1 nothing usable or a request failed, 2 bad input.

Examples:
  python3 open_image_search.py search "harbour 1920" --source commons,openverse --limit 4
  python3 open_image_search.py search "fig engraving" --license pd --json
  python3 open_image_search.py get commons:46794124 --out assets/img --download
  python3 open_image_search.py credits --out assets/img --changed commons:46794124=cropped
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

VERSION = "1.0"
TIMEOUT = 30
ALLOWED = ("cc0", "pd", "by", "by-sa")
KNOWN = ALLOWED + ("by-nc", "by-nd", "by-nc-sa", "by-nc-nd", "nkcr", "unknown")
WEB_IMAGE_TYPES = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp", "image/gif": "gif"}
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
OPENVERSE_API = "https://api.openverse.org/v1/images/"
MET_API = "https://collectionapi.metmuseum.org/public/collection/v1"
MET_SEARCH = "https://collectionapi.metmuseum.org/public/collection/v1.1/search"  # v1 search retired 2026-10-01
AIC_API = "https://api.artic.edu/api/v1/artworks"
AIC_FIELDS = "id,title,artist_title,artist_display,date_display,image_id,thumbnail,is_public_domain"
ARCHIVE = "https://archive.org"
NASA_API = "https://images-api.nasa.gov"
NASA_GUIDE = "https://www.nasa.gov/nasa-brand-center/images-and-media/"

SOURCES = {
    "commons": {"name": "Wikimedia Commons", "hosts": ["commons.wikimedia.org", "upload.wikimedia.org"], "interval": 0.5},
    "openverse": {"name": "Openverse", "hosts": ["api.openverse.org"], "interval": 1.0},
    "met": {"name": "The Metropolitan Museum of Art", "hosts": ["collectionapi.metmuseum.org", "images.metmuseum.org"], "interval": 0.1},
    "aic": {"name": "Art Institute of Chicago", "hosts": ["api.artic.edu", "www.artic.edu"], "interval": 1.0},
    "archive": {"name": "Internet Archive", "hosts": ["archive.org"], "interval": 0.5},
    "nasa": {"name": "NASA Image and Video Library", "hosts": ["images-api.nasa.gov", "images-assets.nasa.gov"], "interval": 0.3},
}
SOURCE_ALIAS = {"museums": ["met", "aic"], "wikimedia": ["commons"], "ia": ["archive"]}
PROVIDERS = {"flickr": "Flickr", "wikimedia": "Wikimedia Commons", "met": "The Metropolitan Museum of Art",
             "nypl": "New York Public Library", "smithsonian": "Smithsonian", "europeana": "Europeana",
             "clevelandmuseum": "Cleveland Museum of Art", "brooklynmuseum": "Brooklyn Museum",
             "sciencemuseum": "Science Museum Group", "geographorguk": "Geograph Britain and Ireland",
             "inaturalist": "iNaturalist", "wordpress": "WordPress Photo Directory", "rawpixel": "rawpixel"}
# Lucene patterns for the archive's licenseurl field (slashes escaped).
ARCHIVE_LICENSE = {"cc0": r"*publicdomain\/zero*", "pd": r"*publicdomain\/mark*", "by": r"*licenses\/by\/*", "by-sa": r"*licenses\/by-sa\/*"}


class Fail(Exception):
    pass


class UsageError(Exception):
    pass


# --------------------------------------------------------------------------- HTTP

def user_agent() -> str:
    contact = os.environ.get("OPEN_IMAGE_CONTACT", "").strip()
    if contact and re.match(r"^[\w.+@:/%?=&#~-]{3,200}$", contact):
        return f"licensed-image-sourcing/{VERSION} (+{contact})"
    return f"licensed-image-sourcing/{VERSION} (open-licence image search)"


class Http:
    """GET-only client: https only, one polite interval per host, one retry on 429 or 503."""

    def __init__(self, ua: Optional[str] = None, opener: Optional[Callable] = None,
                 sleep: Callable = time.sleep, clock: Callable = time.monotonic):
        self.ua = ua or user_agent()
        self.opener = opener or (lambda req, timeout: urllib.request.urlopen(req, timeout=timeout))
        self.sleep, self.clock = sleep, clock
        self.last: Dict[str, float] = {}
        self.calls: List[str] = []

    def get(self, url: str, accept: str = "application/json", headers: Optional[Dict[str, str]] = None,
            interval: float = 0.5, max_bytes: int = 20 * 1024 * 1024) -> Tuple[bytes, str]:
        if not url.startswith("https://"):
            raise Fail(f"refusing non-https URL: {url}")
        host = urllib.parse.urlparse(url).hostname or ""
        hdrs = {"User-Agent": self.ua, "Accept": accept}
        hdrs.update(headers or {})
        for attempt in (1, 2):
            wait = self.last.get(host, -1e9) + interval - self.clock()
            if wait > 0:
                self.sleep(wait)
            self.calls.append(url)
            try:
                resp = self.opener(urllib.request.Request(url, headers=hdrs), TIMEOUT)
                try:
                    data = resp.read(max_bytes + 1)
                    ctype = (resp.headers.get("Content-Type") or "").split(";")[0].strip().lower()
                finally:
                    close = getattr(resp, "close", None)
                    if close:
                        close()
                self.last[host] = self.clock()
                if len(data) > max_bytes:
                    raise Fail(f"response larger than {max_bytes // (1024 * 1024)} MB: {strip_query(url)}")
                return data, ctype
            except urllib.error.HTTPError as exc:
                self.last[host] = self.clock()
                if exc.code in (429, 503) and attempt == 1:
                    retry = (exc.headers.get("Retry-After") if exc.headers else None) or "5"
                    secs = int(retry) if str(retry).isdigit() else 5
                    if secs <= 30:
                        self.sleep(secs)
                        continue
                    raise Fail(f"HTTP {exc.code} from {host}: rate limited, retry after {secs} s")
                hint = " (rate limited: wait, or search another source)" if exc.code == 429 else (
                    " (the host refuses scripted access; use another source)" if exc.code == 403 else "")
                raise Fail(f"HTTP {exc.code} from {host}{hint}")
            except urllib.error.URLError as exc:
                raise Fail(f"could not reach {host}: {exc.reason}")
            except OSError as exc:  # read timeout or reset after the connection opened
                raise Fail(f"no complete answer from {host}: {exc}")
        raise Fail(f"no answer from {host}")

    def json(self, url: str, **kw) -> Dict:
        data, _ = self.get(url, **kw)
        try:
            return json.loads(data.decode("utf-8"))
        except (ValueError, UnicodeDecodeError) as exc:
            raise Fail(f"the answer from {urllib.parse.urlparse(url).hostname} was not JSON: {exc}")


# --------------------------------------------------------------------------- helpers

def strip_query(url: Optional[str]) -> Optional[str]:
    return url.split("?")[0] if url else url


def clean(value) -> str:
    if value is None:
        return ""
    if isinstance(value, list):
        value = value[0] if value else ""
    text = re.sub(r"<(style|script)\b.*?</\1>", " ", str(value), flags=re.S | re.I)
    text = html.unescape(re.sub(r"<[^>]+>", " ", text))
    return re.sub(r"\s+", " ", text).strip()


def short(text: str, n: int) -> str:
    text = text or ""
    return text if len(text) <= n else text[: n - 3].rstrip(" ,;:.-") + "..."


def slug(text: str) -> str:
    import unicodedata
    s = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return "-".join(s.split("-")[:7])[:60].strip("-")


def shape(w, h) -> Optional[str]:
    if not w or not h:
        return None
    r = w / float(h)
    return "landscape" if r >= 1.15 else "portrait" if r <= 0.87 else "square"


def to_int(v) -> Optional[int]:
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return None


def image_size(b: bytes) -> Tuple[Optional[int], Optional[int]]:
    """Width and height from the first bytes of a PNG, GIF, WebP or JPEG file."""
    if len(b) >= 24 and b[:8] == b"\x89PNG\r\n\x1a\n":
        return int.from_bytes(b[16:20], "big"), int.from_bytes(b[20:24], "big")
    if len(b) >= 10 and b[:3] == b"GIF":
        return int.from_bytes(b[6:8], "little"), int.from_bytes(b[8:10], "little")
    if len(b) >= 30 and b[:4] == b"RIFF" and b[8:12] == b"WEBP":
        kind = b[12:16]
        if kind == b"VP8X":
            return 1 + int.from_bytes(b[24:27], "little"), 1 + int.from_bytes(b[27:30], "little")
        if kind == b"VP8L":
            bits = int.from_bytes(b[21:25], "little")
            return 1 + (bits & 0x3FFF), 1 + ((bits >> 14) & 0x3FFF)
        if kind == b"VP8 ":
            return int.from_bytes(b[26:28], "little") & 0x3FFF, int.from_bytes(b[28:30], "little") & 0x3FFF
    if len(b) >= 4 and b[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(b):
            if b[i] != 0xFF:
                i += 1
                continue
            m = b[i + 1]
            if m == 0xFF:
                i += 1
                continue
            if m == 0x01 or 0xD0 <= m <= 0xD8:
                i += 2
                continue
            if 0xC0 <= m <= 0xCF and m not in (0xC4, 0xC8, 0xCC):
                return int.from_bytes(b[i + 7:i + 9], "big"), int.from_bytes(b[i + 5:i + 7], "big")
            i += 2 + int.from_bytes(b[i + 2:i + 4], "big")
    return None, None


# --------------------------------------------------------------------------- licences

def license_from_url(url: Optional[str]) -> Tuple[str, Optional[str]]:
    s = (url or "").lower()
    if "publicdomain/zero" in s:
        return "cc0", "1.0"
    if "publicdomain/mark" in s:
        return "pd", None
    m = re.search(r"creativecommons\.org/licenses/(by(?:-nc)?(?:-sa|-nd)?)/(\d\.\d)", s)
    if m:
        return m.group(1), m.group(2)
    return "unknown", None


def commons_license(license_code: str, short_name: str) -> Tuple[str, Optional[str], List[str]]:
    lic, name = (license_code or "").lower().strip(), (short_name or "").lower().strip()
    ver_m = re.search(r"(\d\.\d)", short_name or "") or re.search(r"(\d\.\d)", license_code or "")
    ver = ver_m.group(1) if ver_m else None
    if lic.startswith(("cc0", "cc-zero")) or name.startswith("cc0"):
        return "cc0", "1.0", []
    if lic.startswith("pd") or "public domain" in name:
        notes = []
        if lic.startswith("pd-us") or "united states" in name:
            notes.append("public domain in the United States; check the source page before use elsewhere")
        return "pd", None, notes
    if name.startswith("no restrictions") or "no known copyright" in name or lic.startswith("no restrictions"):
        return "nkcr", None, ["no formal licence: the publishing archive only states it knows of no copyright restrictions"]
    m = re.match(r"cc-(by(?:-nc)?(?:-sa|-nd)?)(?:-|$)", lic) or re.match(r"cc (by(?:-nc)?(?:-sa|-nd)?)\b", name)
    if m:
        return m.group(1), ver, []
    return "unknown", None, []


def license_label(rec: Dict) -> str:
    code, ver = rec.get("license"), rec.get("license_version")
    if code == "cc0":
        return "CC0 1.0"
    if code == "pd":
        return "Public domain"
    if code in KNOWN and code.startswith("by"):
        return f"CC {code.upper()}{' ' + ver if ver else ''}"
    return rec.get("license_name") or "no usable licence"


def license_link(rec: Dict) -> Optional[str]:
    code, ver = rec.get("license"), rec.get("license_version")
    if code == "cc0":
        return "https://creativecommons.org/publicdomain/zero/1.0/"
    if code == "pd":
        given = rec.get("license_url") or ""
        return given.replace("http://", "https://", 1) if given else "https://creativecommons.org/publicdomain/mark/1.0/"
    if code in KNOWN and code.startswith("by"):
        return f"https://creativecommons.org/licenses/{code}/{ver or '4.0'}/"
    return None


def credit_required(rec: Dict) -> bool:
    return rec.get("license") in ("by", "by-sa")


def obligations(rec: Dict) -> List[str]:
    code = rec.get("license")
    if code in ("cc0", "pd"):
        return ["no credit legally required; credit anyway"]
    out = ["credit the creator and the source, link the licence, and say if you changed the image"]
    if code == "by-sa":
        out.append("share-alike: an adapted version (crop, recolour, composite) must be shared under the same licence")
    return out


def credit_line(rec: Dict, changes: Optional[str] = None) -> str:
    creator = rec.get("creator") or ""
    by = "" if not creator or re.match(r"^(unknown|anonymous)\b", creator, re.I) else f" by {short(creator, 60)}"
    date = f", {short(rec['date'], 30)}" if rec.get("source") in ("met", "aic") and rec.get("date") else ""
    line = f"\"{short(rec.get('title') or 'Untitled', 90)}\"{by}{date}, {license_label(rec)}, via {rec.get('via')}"
    return line + (f"; {changes}" if changes else "")


def credit_html(rec: Dict, changes: Optional[str] = None) -> str:
    esc = lambda s: html.escape(s or "", quote=True)
    creator = rec.get("creator") or ""
    by = "" if not creator or re.match(r"^(unknown|anonymous)\b", creator, re.I) else f" by {esc(short(creator, 60))}"
    date = f", {esc(short(rec['date'], 30))}" if rec.get("source") in ("met", "aic") and rec.get("date") else ""
    lic_url = license_link(rec)
    lic = f"<a href=\"{esc(lic_url)}\">{esc(license_label(rec))}</a>" if lic_url else esc(license_label(rec))
    title = f"<a href=\"{esc(rec.get('page_url'))}\">&ldquo;{esc(short(rec.get('title') or 'Untitled', 90))}&rdquo;</a>"
    return f"{title}{by}{date}, {lic}, via {esc(rec.get('via'))}" + (f"; {esc(changes)}" if changes else "")


def credit_md(rec: Dict, changes: Optional[str] = None) -> str:
    md = lambda s: (s or "").replace("[", "(").replace("]", ")")
    creator = rec.get("creator") or ""
    by = "" if not creator or re.match(r"^(unknown|anonymous)\b", creator, re.I) else f" by {md(short(creator, 60))}"
    date = f", {md(short(rec['date'], 30))}" if rec.get("source") in ("met", "aic") and rec.get("date") else ""
    lic_url = license_link(rec)
    lic = f"[{license_label(rec)}]({lic_url})" if lic_url else license_label(rec)
    return f"[\"{md(short(rec.get('title') or 'Untitled', 90))}\"]({rec.get('page_url')}){by}{date}, {lic}, via {md(rec.get('via'))}" + (
        f"; {md(changes)}" if changes else "")


# --------------------------------------------------------------------------- normalisation

def blank(source: str, rid) -> Dict:
    return {"ref": f"{source}:{rid}", "source": source, "via": SOURCES[source]["name"], "title": "", "creator": "",
            "date": None, "license": "unknown", "license_version": None, "license_name": None, "license_url": None,
            "page_url": None, "image_url": None, "original_url": None, "preview_url": None, "width": None,
            "height": None, "image_width": None, "image_height": None, "notes": []}


def normalize_commons(page: Dict) -> Optional[Dict]:
    info = (page.get("imageinfo") or [None])[0]
    if not info:
        return None
    meta = info.get("extmetadata") or {}
    m = lambda k: clean((meta.get(k) or {}).get("value"))
    code, ver, notes = commons_license(m("License"), m("LicenseShortName"))
    rec = blank("commons", page.get("pageid"))
    title = m("ObjectName") or re.sub(r"\.[A-Za-z0-9]{2,5}$", "", re.sub(r"^File:", "", page.get("title") or ""))
    w, h = to_int(info.get("width")), to_int(info.get("height"))
    original, thumb = strip_query(info.get("url")), strip_query(info.get("thumburl"))
    tw_m = re.search(r"/(\d+)px-[^/]*$", thumb or "")
    tw = int(tw_m.group(1)) if tw_m else to_int(info.get("thumbwidth"))
    use_thumb = bool(thumb and tw and w and (tw < w or (info.get("mime") or "") not in WEB_IMAGE_TYPES))
    rec.update(title=title or "Untitled", creator=m("Artist"), date=(m("DateTimeOriginal")[:10] or None),
               license=code, license_version=ver, license_name=m("LicenseShortName") or None,
               license_url=m("LicenseUrl") or None, page_url=info.get("descriptionurl"), original_url=original,
               image_url=thumb if use_thumb else original, preview_url=thumb or original, width=w, height=h,
               image_width=min(tw, w) if use_thumb else w,
               image_height=(round(h * min(tw, w) / float(w)) if use_thumb and h else h))
    restrictions = m("Restrictions")
    if restrictions:
        notes.append(f"restrictions named on the source page ({short(restrictions, 80)}): personality rights, trademark or similar; read it before use")
    rec["notes"] = notes
    return rec


def normalize_openverse(r: Dict) -> Optional[Dict]:
    if not r or not r.get("id"):
        return None
    rec = blank("openverse", r["id"])
    lic = str(r.get("license") or "").lower()
    code = "pd" if lic == "pdm" else lic if lic in KNOWN else "unknown"
    provider = str(r.get("source") or r.get("provider") or "")
    via = PROVIDERS.get(provider) or ("Smithsonian" if provider.startswith("smithsonian") else provider.replace("_", " ") or "Openverse")
    title = re.sub(r"\.(jpe?g|png|tiff?|gif|webp)$", "", re.sub(r"^File:", "", clean(r.get("title"))), flags=re.I)
    rec.update(via=via, title=title or "Untitled", creator=clean(r.get("creator")), license=code,
               license_version=r.get("license_version"), license_url=r.get("license_url"),
               page_url=r.get("foreign_landing_url") or r.get("detail_url"), image_url=r.get("url"),
               original_url=r.get("url"), preview_url=r.get("thumbnail") or r.get("url"),
               width=to_int(r.get("width")), height=to_int(r.get("height")))
    rec["image_width"], rec["image_height"] = rec["width"], rec["height"]
    rec["notes"].append("found through Openverse; the licence is the one the hosting site states")
    return rec


def normalize_met(obj: Dict) -> Optional[Dict]:
    if not obj or not obj.get("objectID") or not obj.get("primaryImage"):
        return None
    rec = blank("met", obj["objectID"])
    creator = clean(obj.get("artistDisplayName")) or (f"{clean(obj.get('culture'))} maker" if obj.get("culture") else "")
    rec.update(title=clean(obj.get("title")) or clean(obj.get("objectName")) or "Untitled", creator=creator,
               date=clean(obj.get("objectDate")) or None,
               page_url=obj.get("objectURL") or f"https://www.metmuseum.org/art/collection/search/{obj['objectID']}",
               image_url=obj.get("primaryImage"), original_url=obj.get("primaryImage"),
               preview_url=obj.get("primaryImageSmall") or obj.get("primaryImage"))
    if obj.get("isPublicDomain"):
        rec.update(license="cc0", license_version="1.0", license_name="CC0 (Open Access)")
    else:
        rec["notes"].append("not in the museum's Open Access set")
    rec["notes"].append("pixel size is known after download")
    return rec


def normalize_aic(d: Dict, iiif: str, width: int) -> Optional[Dict]:
    if not d or not d.get("id") or not d.get("image_id"):
        return None
    rec = blank("aic", d["id"])
    th = d.get("thumbnail") or {}
    W, H = to_int(th.get("width")), to_int(th.get("height"))
    w = min(width, W) if W else width
    base = f"{iiif.rstrip('/')}/{d['image_id']}"
    rec.update(title=clean(d.get("title")) or "Untitled",
               creator=clean(d.get("artist_title")) or clean(str(d.get("artist_display") or "").split("\n")[0]),
               date=clean(d.get("date_display")) or None, page_url=f"https://www.artic.edu/artworks/{d['id']}",
               image_url=f"{base}/full/{w},/0/default.jpg", original_url=f"{base}/full/{W or w},/0/default.jpg",
               preview_url=f"{base}/full/400,/0/default.jpg", width=W, height=H, image_width=w,
               image_height=round(H * w / float(W)) if W and H else None)
    if d.get("is_public_domain"):
        rec.update(license="cc0", license_version="1.0", license_name="CC0 (public domain)")
    rec["notes"].append("the image server expects the AIC-User-Agent header; download with this script's get")
    return rec


def normalize_archive(doc: Dict) -> Optional[Dict]:
    ident = clean(doc.get("identifier"))
    if not ident:
        return None
    rec = blank("archive", ident)
    lic_url = clean(doc.get("licenseurl"))
    code, ver = license_from_url(lic_url)
    rec.update(title=clean(doc.get("title")) or ident, creator=clean(doc.get("creator")),
               date=(clean(doc.get("date"))[:10] or None), license=code, license_version=ver,
               license_url=lic_url or None, page_url=f"{ARCHIVE}/details/{ident}",
               preview_url=f"{ARCHIVE}/services/img/{urllib.parse.quote(ident)}")
    rec["notes"].append("licence stated by the uploader and not checked by the archive: confirm it on the item page")
    return rec


def archive_best_file(rec: Dict, meta: Dict) -> Dict:
    """Pick the largest web image file of an item (originals first) and fill URL and size."""
    ident = rec["ref"].split(":", 1)[1]
    files = [f for f in (meta.get("files") or []) if re.search(r"\.(jpe?g|png|webp|gif)$", str(f.get("name") or ""), re.I)]
    if not files:
        rec["notes"].append("no web image file in the item")
        return rec
    files.sort(key=lambda f: (f.get("source") != "original", -(to_int(f.get("width")) or 0), -(to_int(f.get("size")) or 0)))
    best = files[0]
    url = f"{ARCHIVE}/download/{urllib.parse.quote(ident)}/" + "/".join(urllib.parse.quote(p) for p in str(best["name"]).split("/"))
    rec.update(image_url=url, original_url=url, width=to_int(best.get("width")), height=to_int(best.get("height")))
    rec["image_width"], rec["image_height"] = rec["width"], rec["height"]
    md = meta.get("metadata") or {}
    if md.get("licenseurl"):
        code, ver = license_from_url(clean(md.get("licenseurl")))
        rec.update(license=code, license_version=ver, license_url=clean(md.get("licenseurl")))
    return rec


def normalize_nasa(item: Dict) -> Optional[Dict]:
    data = (item.get("data") or [None])[0]
    if not data or not data.get("nasa_id"):
        return None
    links = item.get("links") or []
    pick = lambda rel: next((l for l in links if l.get("rel") == rel and l.get("render") == "image"), None)
    canon, alt, prev = pick("canonical"), pick("alternate"), pick("preview")
    best = canon or alt or prev
    nid = data["nasa_id"]
    rec = blank("nasa", urllib.parse.quote(nid))
    credited = clean(data.get("photographer")) or clean(data.get("secondary_creator"))
    rec.update(title=clean(data.get("title")) or nid, creator=credited or ("NASA" + (f" {clean(data.get('center'))}" if data.get("center") else "")),
               date=str(data.get("date_created") or "")[:10] or None,
               page_url=f"https://images.nasa.gov/details/{urllib.parse.quote(nid)}",
               image_url=best.get("href") if best else None, original_url=canon.get("href") if canon else None,
               preview_url=(prev or best or {}).get("href"),
               width=to_int(best.get("width")) if best else None, height=to_int(best.get("height")) if best else None)
    rec["image_width"], rec["image_height"] = rec["width"], rec["height"]
    if credited and "nasa" not in credited.lower():
        rec["license_name"] = f"credited to {credited}"
        rec["notes"].append(f"credited to {credited}, not NASA: that party's terms apply")
    else:
        rec.update(license="pd", license_name="Public domain (NASA media)", license_url=NASA_GUIDE)
        rec["notes"].append("NASA media is generally not copyrighted in the United States; never use NASA insignia or imply endorsement")
    return rec


# --------------------------------------------------------------------------- search

def archive_words(query: str) -> str:
    words = [w for w in re.split(r"[^\w]+", query, flags=re.U) if w]
    return " AND ".join(words) if words else '""'


def search_source(http: Http, key: str, query: str, opts) -> Tuple[List[Dict], Optional[int]]:
    iv = SOURCES[key]["interval"]
    want = min(50, max(opts.limit * 3, opts.limit + 4))
    if key == "commons":
        s = f"{query} filetype:bitmap" + (f" filew:>{opts.min_width - 1}" if opts.min_width > 1 else "")
        params = {"action": "query", "format": "json", "formatversion": "2", "generator": "search", "gsrnamespace": "6",
                  "gsrsearch": s, "gsrlimit": str(want), "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata",
                  "iiurlwidth": str(opts.width), "iiextmetadatalanguage": "en",
                  "iiextmetadatafilter": "ObjectName|Artist|LicenseShortName|License|LicenseUrl|Restrictions|DateTimeOriginal"}
        j = http.json(f"{COMMONS_API}?{urllib.parse.urlencode(params)}", interval=iv)
        if j.get("error"):
            raise Fail(clean((j["error"] or {}).get("info")) or "the search failed")
        pages = sorted((j.get("query") or {}).get("pages") or [], key=lambda p: p.get("index", 0))
        return [r for r in map(normalize_commons, pages) if r], None
    if key == "openverse":
        lic = ["pdm" if l == "pd" else l for l in opts.licenses]
        params = {"q": query, "license": ",".join(lic), "page_size": str(min(20, want))}
        if opts.orientation:
            params["aspect_ratio"] = {"landscape": "wide", "portrait": "tall", "square": "square"}[opts.orientation]
        j = http.json(f"{OPENVERSE_API}?{urllib.parse.urlencode(params)}", interval=iv)
        return [r for r in map(normalize_openverse, j.get("results") or []) if r], j.get("result_count")
    if key == "met":
        params = {"q": query, "hasImages": "true", "limit": str(min(20, want)), "offset": "0"}
        j = http.json(f"{MET_SEARCH}?{urllib.parse.urlencode(params)}", interval=iv)
        ids = (j.get("objectIDs") or [])[: min(20, want)]
        out = []
        for oid in ids:
            try:
                rec = normalize_met(http.json(f"{MET_API}/objects/{int(oid)}", interval=iv))
            except Fail:
                continue
            if rec:
                out.append(rec)
        return out, j.get("total")
    if key == "aic":
        params = {"q": query, "query[term][is_public_domain]": "true", "fields": AIC_FIELDS, "limit": str(min(30, want))}
        j = http.json(f"{AIC_API}/search?{urllib.parse.urlencode(params)}", interval=iv, headers={"AIC-User-Agent": http.ua})
        iiif = (j.get("config") or {}).get("iiif_url") or "https://www.artic.edu/iiif/2"
        return [r for r in (normalize_aic(d, iiif, opts.width) for d in j.get("data") or []) if r], (j.get("pagination") or {}).get("total")
    if key == "archive":
        lic = " OR ".join(ARCHIVE_LICENSE[l] for l in opts.licenses)
        params = [("q", f"({archive_words(query)}) AND mediatype:(image) AND licenseurl:({lic})"), ("rows", str(min(30, want))),
                  ("output", "json")] + [("fl[]", f) for f in ("identifier", "title", "creator", "licenseurl", "date")]
        j = http.json(f"{ARCHIVE}/advancedsearch.php?{urllib.parse.urlencode(params)}", interval=iv)
        resp = j.get("response") or {}
        recs = [r for r in map(normalize_archive, resp.get("docs") or []) if r]
        resolved = 0
        for rec in recs:
            if rec["license"] in opts.licenses and resolved < opts.limit:
                try:
                    archive_best_file(rec, http.json(f"{ARCHIVE}/metadata/{urllib.parse.quote(rec['ref'].split(':', 1)[1])}", interval=iv))
                    resolved += 1
                except Fail as exc:
                    rec["notes"].append(f"file list not read ({exc})")
        return recs, resp.get("numFound")
    if key == "nasa":
        params = {"q": query, "media_type": "image", "page_size": str(min(100, want))}
        j = http.json(f"{NASA_API}/search?{urllib.parse.urlencode(params)}", interval=iv)
        coll = j.get("collection") or {}
        return [r for r in map(normalize_nasa, coll.get("items") or []) if r], (coll.get("metadata") or {}).get("total_hits")
    raise UsageError(f"unknown source {key}")


def filter_records(records: List[Dict], opts, seen: set) -> Tuple[List[Dict], Dict[str, int]]:
    kept, rejected = [], {}
    bump = lambda k: rejected.__setitem__(k, rejected.get(k, 0) + 1)
    for rec in records:
        if rec["license"] not in opts.licenses:
            bump(f"licence {rec['license']}" if rec["license"] in ALLOWED else f"licence {rec['license']} (not usable)")
            continue
        key = (strip_query(rec.get("original_url") or rec.get("image_url") or rec["ref"]) or "").lower()
        if key in seen:
            bump("duplicate")
            continue
        if opts.min_width and rec.get("width") and rec["width"] < opts.min_width:
            bump(f"narrower than {opts.min_width} px")
            continue
        if opts.orientation and shape(rec.get("width"), rec.get("height")) not in (None, opts.orientation):
            bump(f"not {opts.orientation}")
            continue
        seen.add(key)
        kept.append(rec)
    return kept[: opts.limit], rejected


def enrich(rec: Dict) -> Dict:
    out = dict(rec)
    out.update(license_label=license_label(rec), license_link=license_link(rec), credit_required=credit_required(rec),
               credit=credit_line(rec), obligations=obligations(rec))
    return out


def notice(hosts: List[str], what: str) -> None:
    hint = "" if os.environ.get("OPEN_IMAGE_CONTACT") else "; set OPEN_IMAGE_CONTACT to identify yourself"
    sys.stderr.write(f"notice: third-party request: {what} goes to {', '.join(hosts)} (public APIs; their terms and rate limits apply{hint})\n")


def cmd_search(args, http: Http, out=sys.stdout) -> int:
    hosts = [SOURCES[k]["hosts"][0] for k in args.sources]
    notice(hosts, f"the query \"{args.query}\"")
    results, seen = [], set()
    for key in args.sources:
        entry = {"source": key, "name": SOURCES[key]["name"], "error": None, "total": None, "items": [], "rejected": {}}
        try:
            records, entry["total"] = search_source(http, key, args.query, args)
            kept, entry["rejected"] = filter_records(records, args, seen)
            entry["items"] = [enrich(r) for r in kept]
        except Fail as exc:
            entry["error"] = str(exc)
        results.append(entry)
    usable = sum(len(e["items"]) for e in results)
    if args.json:
        out.write(json.dumps({"query": args.query, "options": {"sources": args.sources, "licenses": args.licenses,
                                                                 "limit": args.limit, "min_width": args.min_width,
                                                                 "orientation": args.orientation, "width": args.width},
                              "sources": results}, indent=1, ensure_ascii=False) + "\n")
    else:
        out.write(f"SEARCH \"{args.query}\" · licences {', '.join(args.licenses)} · at least {args.min_width} px wide"
                  f"{' · ' + args.orientation if args.orientation else ''}\n")
        for e in results:
            out.write("\n")
            if e["error"]:
                out.write(f"## {e['name']}: not searched ({e['error']})\n")
                continue
            dropped = ", ".join(f"{n} {k}" for k, n in sorted(e["rejected"].items()))
            out.write(f"## {e['name']}: {len(e['items'])} usable{' (rejected: ' + dropped + ')' if dropped else ''}\n")
            for r in e["items"]:
                size = f"{r['image_width']} x {r['image_height']}" if r.get("image_width") and r.get("image_height") else "size unknown"
                largest = f"; largest {r['width']} x {r['height']}" if r.get("width") and r.get("width") != r.get("image_width") else ""
                out.write(f"\n{r['ref']}  {short(r['title'], 100)}{' (' + short(r['date'], 30) + ')' if r.get('date') else ''}\n")
                out.write(f"  image    {r.get('image_url') or 'resolved on get'}  ({size}{largest})\n")
                out.write(f"  page     {r.get('page_url')}\n")
                out.write(f"  licence  {r['license_label']}  {r['license_link'] or ''}  {'credit required' if r['credit_required'] else 'no credit required, credit anyway'}\n")
                out.write(f"  credit   {r['credit']}\n")
                for n in r["notes"] + [o for o in r["obligations"] if "share-alike" in o]:
                    out.write(f"  note     {n}\n")
        out.write("\n")
        if usable:
            out.write("Next: look at each picture, then save the chosen ones with credits:\n")
            out.write("  python3 open_image_search.py get <ref> [<ref> ...] --out <folder> --download\n")
            out.write("These pictures show the subject's world. Never present one as the client's own product, place, person or team.\n")
        else:
            out.write("Nothing usable. Try fewer words, the subject's own word for it, a place plus a medium (\"harbour postcard\"), a decade, or another --source.\n")
    if all(e["error"] for e in results):
        return 1
    return 0 if usable else 1


# --------------------------------------------------------------------------- get

def fetch_record(http: Http, ref: str, width: int) -> Dict:
    m = re.match(r"^(commons|openverse|met|aic|archive|nasa):(.+)$", ref)
    if not m:
        raise UsageError(f"bad ref '{ref}': expected <source>:<id> as printed by search")
    key, rid = m.group(1), m.group(2)
    iv = SOURCES[key]["interval"]
    if key == "commons":
        if not rid.isdigit():
            raise UsageError(f"bad commons id '{rid}'")
        params = {"action": "query", "format": "json", "formatversion": "2", "pageids": rid, "prop": "imageinfo",
                  "iiprop": "url|size|mime|extmetadata", "iiurlwidth": str(width), "iiextmetadatalanguage": "en",
                  "iiextmetadatafilter": "ObjectName|Artist|LicenseShortName|License|LicenseUrl|Restrictions|DateTimeOriginal"}
        pages = ((http.json(f"{COMMONS_API}?{urllib.parse.urlencode(params)}", interval=iv).get("query") or {}).get("pages") or [{}])
        rec = normalize_commons(pages[0])
    elif key == "openverse":
        if not re.match(r"^[0-9a-fA-F-]{8,64}$", rid):
            raise UsageError(f"bad openverse id '{rid}'")
        rec = normalize_openverse(http.json(f"{OPENVERSE_API}{rid}/", interval=iv))
    elif key == "met":
        if not rid.isdigit():
            raise UsageError(f"bad met id '{rid}'")
        rec = normalize_met(http.json(f"{MET_API}/objects/{rid}", interval=iv))
    elif key == "aic":
        if not rid.isdigit():
            raise UsageError(f"bad aic id '{rid}'")
        j = http.json(f"{AIC_API}/{rid}?{urllib.parse.urlencode({'fields': AIC_FIELDS})}", interval=iv, headers={"AIC-User-Agent": http.ua})
        rec = normalize_aic(j.get("data") or {}, (j.get("config") or {}).get("iiif_url") or "https://www.artic.edu/iiif/2", width)
    elif key == "archive":
        if not re.match(r"^[\w.-]{1,120}$", rid):
            raise UsageError(f"bad archive identifier '{rid}'")
        meta = http.json(f"{ARCHIVE}/metadata/{rid}", interval=iv)
        md = meta.get("metadata") or {}
        rec = normalize_archive({"identifier": rid, "title": md.get("title"), "creator": md.get("creator"),
                                 "date": md.get("date"), "licenseurl": md.get("licenseurl")})
        if rec:
            archive_best_file(rec, meta)
    else:
        nid = urllib.parse.unquote(rid)
        if not re.match(r"^[\w .,()-]{1,120}$", nid):
            raise UsageError(f"bad nasa id '{rid}'")
        j = http.json(f"{NASA_API}/search?{urllib.parse.urlencode({'nasa_id': nid, 'media_type': 'image'})}", interval=iv)
        items = (j.get("collection") or {}).get("items") or []
        rec = normalize_nasa(items[0]) if items else None
    if not rec or not rec.get("image_url"):
        raise Fail(f"{ref}: the record has no usable image now")
    return rec


def read_credits(folder: Path) -> List[Dict]:
    try:
        data = json.loads((folder / "credits.json").read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except (OSError, ValueError):
        return []


def write_credits(folder: Path, entries: List[Dict]) -> None:
    (folder / "credits.json").write_text(json.dumps(entries, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def cmd_get(args, http: Http, out=sys.stdout, today: Optional[str] = None) -> int:
    folder = Path(args.out)
    hosts = sorted({SOURCES[r.split(":", 1)[0]]["hosts"][0] for r in args.refs if r.split(":", 1)[0] in SOURCES})
    notice(hosts or ["the source archives"], f"the record lookup for {', '.join(args.refs)}")
    failed, report = 0, []
    for ref in args.refs:
        try:
            rec = fetch_record(http, ref, args.width)
            if rec["license"] not in ALLOWED:
                raise Fail(f"{ref}: the live record's licence is {license_label(rec)}; not usable (only public domain, CC0, CC BY, CC BY-SA)")
            if not args.download:
                report.append({"ref": ref, "status": "would-download", "image_url": rec["image_url"], **enrich(rec)})
                out.write(f"{ref}: would save {rec['image_url']} into {folder} ({license_label(rec)}). Add --download to save it.\n")
                continue
            extra = {"AIC-User-Agent": http.ua} if rec["source"] == "aic" else None
            data, ctype = http.get(rec["image_url"], accept="image/*", headers=extra, interval=SOURCES[rec["source"]]["interval"],
                                   max_bytes=args.max_mb * 1024 * 1024)
            ext = WEB_IMAGE_TYPES.get(ctype)
            if not ext:
                raise Fail(f"{ref}: the file is {ctype or 'of no stated type'}, not a web image")
            if not data:
                raise Fail(f"{ref}: the image was empty")
            w, h = image_size(data)
            folder.mkdir(parents=True, exist_ok=True)
            credits = read_credits(folder)
            stem = slug(args.name if (args.name and len(args.refs) == 1) else rec["title"]) or slug(rec["ref"].replace(":", "-"))
            target, k = folder / f"{stem}.{ext}", 2
            while target.exists() and not any(c.get("file") == target.name and c.get("ref") == ref for c in credits):
                target, k = folder / f"{stem}-{k}.{ext}", k + 1
            target.write_bytes(data)
            entry = {"file": target.name, "ref": ref, "title": rec["title"], "maker": rec["creator"] or None, "date": rec["date"],
                     "institution": rec["via"], "license": license_label(rec), "license_code": rec["license"],
                     "license_url": license_link(rec), "credit_required": credit_required(rec), "object_url": rec["page_url"],
                     "downloaded_from": rec["image_url"], "width": w or rec.get("image_width"), "height": h or rec.get("image_height"),
                     "bytes": len(data), "retrieved": today or time.strftime("%Y-%m-%d"), "changes": None,
                     "credit": credit_line(rec), "notes": rec["notes"] + obligations(rec), "source": rec["source"], "via": rec["via"],
                     "creator": rec["creator"], "page_url": rec["page_url"], "license_version": rec["license_version"]}
            (folder / f"{target.name}.credit.json").write_text(json.dumps(entry, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
            write_credits(folder, [c for c in credits if c.get("file") != target.name] + [entry])
            report.append({"ref": ref, "status": "saved", "file": str(target), "width": entry["width"], "height": entry["height"],
                           "credit": entry["credit"], "credit_required": entry["credit_required"]})
            out.write(f"saved {target} ({entry['width'] or '?'} x {entry['height'] or '?'}, {len(data) // 1024} KB)\n")
            out.write(f"  credit  {entry['credit']}\n  page    {rec['page_url']}\n")
            for n in entry["notes"]:
                out.write(f"  note    {n}\n")
        except Fail as exc:
            failed += 1
            report.append({"ref": ref, "status": "failed", "error": str(exc)})
            sys.stderr.write(f"error: {exc}\n")
    if args.json:
        out.write(json.dumps({"results": report}, indent=1, ensure_ascii=False) + "\n")
    return 1 if failed else 0


# --------------------------------------------------------------------------- credits

def cmd_credits(args, out=sys.stdout) -> int:
    folder = Path(args.out)
    entries = read_credits(folder)
    changed = {}
    for item in args.changed or []:
        if "=" not in item:
            raise UsageError(f"--changed needs REF=NOTE, got '{item}'")
        ref, note = item.split("=", 1)
        changed[ref.strip()] = note.strip()[:120] or None
    if changed:
        unknown = [r for r in changed if not any(e.get("ref") == r for e in entries)]
        if unknown:
            raise UsageError(f"not in credits.json: {', '.join(unknown)}")
        for e in entries:
            if e.get("ref") in changed:
                e["changes"] = changed[e["ref"]]
        write_credits(folder, entries)
    live = [e for e in entries if (folder / str(e.get("file"))).is_file()]
    if not live:
        sys.stderr.write(f"no saved images recorded in {folder / 'credits.json'}\n")
        return 1
    recs = [(dict(e, title=e.get("title"), creator=e.get("creator") or e.get("maker") or "", license=e.get("license_code"),
                  via=e.get("via") or e.get("institution"), page_url=e.get("page_url") or e.get("object_url")), e.get("changes")) for e in live]
    if args.format == "json":
        out.write(json.dumps([{"file": r["file"], "credit": credit_line(r, c), "html": credit_html(r, c), "md": credit_md(r, c),
                               "page": r["page_url"], "credit_required": credit_required(r)} for r, c in recs], indent=1, ensure_ascii=False) + "\n")
    elif args.format == "html":
        out.write("<p class=\"credits\">Images: " + "; ".join(credit_html(r, c) for r, c in recs) + ".</p>\n")
    elif args.format == "md":
        out.write("\n".join(f"- {r['file']}: {credit_md(r, c)}" for r, c in recs) + "\n")
    else:
        for r, c in recs:
            out.write(f"{r['file']}: {credit_line(r, c)}. {r['page_url']}{'' if credit_required(r) else ' (no credit required)'}\n")
    return 0


# --------------------------------------------------------------------------- CLI

def parse_sources(value: str) -> List[str]:
    out = []
    for s in [x.strip().lower() for x in value.split(",") if x.strip()]:
        found = list(SOURCES) if s == "all" else SOURCE_ALIAS.get(s) or ([s] if s in SOURCES else None)
        if not found:
            raise UsageError(f"unknown source '{s}'; use all, museums or a list of: {', '.join(SOURCES)}")
        out += [x for x in found if x not in out]
    if not out:
        raise UsageError("no source given")
    return out


def parse_licenses(value: str) -> List[str]:
    v = value.lower().strip()
    if v == "safe":
        return list(ALLOWED)
    if v == "pd":
        return ["cc0", "pd"]
    alias = {"pdm": "pd", "public-domain": "pd", "cc-by": "by", "cc-by-sa": "by-sa", "cc-zero": "cc0"}
    out = [alias.get(x.strip(), x.strip()) for x in v.split(",") if x.strip()]
    bad = [x for x in out if x not in ALLOWED]
    if bad or not out:
        raise UsageError(f"licence '{', '.join(bad) or value}' is not accepted; use safe, pd or a list of: {', '.join(ALLOWED)} "
                         "(NC, ND and unknown licences are never offered)")
    return out


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter,
                                epilog="Run a subcommand with --help for its options.")
    sub = p.add_subparsers(dest="cmd")
    s = sub.add_parser("search", help="search, never download")
    s.add_argument("query")
    s.add_argument("--source", default="all")
    s.add_argument("--license", default="safe")
    s.add_argument("--limit", type=int, default=5)
    s.add_argument("--min-width", type=int, default=1000)
    s.add_argument("--orientation", choices=["landscape", "portrait", "square"])
    s.add_argument("--width", type=int, default=1600, help="width of the image URL where the source can size it")
    s.add_argument("--json", action="store_true")
    g = sub.add_parser("get", help="re-check and (with --download) save chosen images")
    g.add_argument("refs", nargs="+")
    g.add_argument("--out", required=True)
    g.add_argument("--download", action="store_true", help="actually save; without it nothing is written")
    g.add_argument("--width", type=int, default=1600)
    g.add_argument("--name", help="file name stem (one ref only)")
    g.add_argument("--max-mb", type=int, default=25)
    g.add_argument("--json", action="store_true")
    c = sub.add_parser("credits", help="print credit lines for saved images (offline)")
    c.add_argument("--out", required=True)
    c.add_argument("--changed", action="append", metavar="REF=NOTE")
    c.add_argument("--format", choices=["text", "html", "md", "json"], default="text")
    return p


def validate(args) -> None:
    if args.cmd == "search":
        if not args.query.strip() or len(args.query) > 200:
            raise UsageError("the query must be 1-200 characters")
        args.query = args.query.strip()
        args.sources = parse_sources(args.source)
        args.licenses = parse_licenses(args.license)
        if not 1 <= args.limit <= 20:
            raise UsageError("--limit must be 1-20")
        if not 0 <= args.min_width <= 20000:
            raise UsageError("--min-width must be 0-20000")
    if args.cmd in ("search", "get") and not 200 <= args.width <= 4000:
        raise UsageError("--width must be 200-4000")
    if args.cmd == "get":
        if not 1 <= args.max_mb <= 200:
            raise UsageError("--max-mb must be 1-200")
        if len(args.refs) > 20:
            raise UsageError("at most 20 refs per get")
        if args.name and len(args.refs) > 1:
            raise UsageError("--name works with one ref only")


def main(argv=None, http: Optional[Http] = None, out=sys.stdout) -> int:
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return 0 if exc.code == 0 else 2
    if not args.cmd:
        parser.print_help(sys.stderr)
        return 2
    try:
        validate(args)
        if args.cmd == "credits":
            return cmd_credits(args, out)
        http = http or Http()
        return cmd_search(args, http, out) if args.cmd == "search" else cmd_get(args, http, out)
    except UsageError as exc:
        sys.stderr.write(f"error: {exc}\n")
        return 2
    except Fail as exc:
        sys.stderr.write(f"error: {exc}\n")
        return 1


if __name__ == "__main__":
    sys.exit(main())
