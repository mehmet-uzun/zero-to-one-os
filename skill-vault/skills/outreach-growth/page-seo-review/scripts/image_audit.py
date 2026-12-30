#!/usr/bin/env python3
"""Audit the images of one HTML page from its markup.

Checks alt text, dimensions, lazy-loading method, formats, file names and
(optionally) file sizes. File sizes are not in HTML; pass --sizes with a JSON
object mapping each src to bytes if you measured them, otherwise size checks
are skipped and reported as not measured.

Lazy-loading method per image: native (loading="lazy"), perfmatters, ewww,
js-generic (data-src style loaders) or none. Script-based loaders remove the
native attribute on purpose, so "not lazy" is never reported for them.

Usage:
  image_audit.py page.html [--sizes sizes.json] [--json]
  cat page.html | image_audit.py - --json
  image_audit.py --sample
Standard library only.
"""

import argparse
import json
import re
import sys
from html.parser import HTMLParser

GENERIC_ALT = {"image", "photo", "picture", "img", "graphic", "click here", "banner", "logo", "icon", "untitled"}
FILE_LIKE = re.compile(r"^(img|dsc|image|photo|picture|screenshot|untitled)[-_ ]?\d*$|\.(jpe?g|png|gif|webp|avif|svg)$", re.I)
CAMERA_NAME = re.compile(r"^(img|dsc|dscn|pxl|p)[-_]?\d{3,}", re.I)
LEGACY = {"jpg", "jpeg", "png", "gif"}
THRESHOLDS = {  # warning, critical in bytes
    "thumbnail": (100_000, 200_000),
    "content": (200_000, 500_000),
    "hero": (300_000, 700_000),
}
PERFMATTERS_ATTRS = ("data-perfmatters-src", "data-perfmatters-srcset")
EWWW_ATTRS = ("data-ewww-src", "data-eio")
GENERIC_ATTRS = ("data-src", "data-lazy-src", "data-original", "data-srcset")
PERFMATTERS_CLASSES = {"perfmatters-lazy", "perfmatters-lazy-loaded"}
EWWW_CLASSES = {"lazyload-eio", "lazyloaded-eio"}
GENERIC_CLASSES = {"lazyload", "lazyloaded", "lazy", "lazy-loaded"}


def lazy_method(attrs):
    if (attrs.get("loading") or "").lower() == "lazy":
        return "native"
    classes = set((attrs.get("class") or "").split())
    if any(attrs.get(a) for a in PERFMATTERS_ATTRS) or classes & PERFMATTERS_CLASSES:
        return "perfmatters"
    if any(attrs.get(a) for a in EWWW_ATTRS) or classes & EWWW_CLASSES:
        return "ewww"
    if any(attrs.get(a) for a in GENERIC_ATTRS) or classes & GENERIC_CLASSES:
        return "js-generic"
    return "none"


class Collector(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.images = []
        self.noscript = 0
        self.picture_sources = []
        self.in_picture = False

    def handle_starttag(self, tag, attrs):
        a = {k: (v if v is not None else "") for k, v in attrs}
        if tag == "noscript":
            self.noscript += 1
        elif tag == "picture":
            self.in_picture = True
            self.picture_sources = []
        elif tag == "source" and self.in_picture:
            self.picture_sources.append((a.get("type") or "").lower())
        elif tag == "img" and not self.noscript:
            a["_in_picture"] = self.in_picture
            a["_source_types"] = list(self.picture_sources)
            self.images.append(a)

    def handle_endtag(self, tag):
        if tag == "noscript" and self.noscript:
            self.noscript -= 1
        elif tag == "picture":
            self.in_picture = False
            self.picture_sources = []


def src_of(a):
    for key in ("src", "data-src", "data-lazy-src", "data-original", "data-perfmatters-src", "data-ewww-src"):
        if a.get(key):
            return a[key]
    srcset = a.get("srcset") or a.get("data-srcset") or ""
    return srcset.split(",")[0].strip().split(" ")[0] if srcset else ""


def ext_of(src):
    path = src.split("?")[0].split("#")[0]
    return path.rsplit(".", 1)[-1].lower() if "." in path.rsplit("/", 1)[-1] else ""


def stem_of(src):
    name = src.split("?")[0].rsplit("/", 1)[-1]
    return name.rsplit(".", 1)[0]


def category(index, a):
    try:
        width = int(re.sub(r"\D", "", a.get("width") or "") or 0)
    except ValueError:
        width = 0
    if index == 0:
        return "hero"
    if 0 < width <= 300:
        return "thumbnail"
    return "content"


def audit(html, sizes=None):
    c = Collector()
    c.feed(html)
    rows, flags_total = [], {}
    for i, a in enumerate(c.images):
        src = src_of(a)
        ext = ext_of(src)
        alt = a.get("alt") if "alt" in a else None
        decorative = (a.get("role") or "").lower() in ("presentation", "none")
        lm = lazy_method(a)
        flags = []
        if alt is None and not decorative:
            flags.append("missing-alt")
        elif alt is not None and alt.strip() == "" and not decorative:
            flags.append("empty-alt (fine only if the image is decorative)")
        elif alt:
            low = alt.strip().lower()
            if low in GENERIC_ALT or FILE_LIKE.search(low):
                flags.append("generic-or-filename-alt")
            if len(alt) > 125:
                flags.append("alt-over-125-chars")
            elif len(alt.strip()) < 10 and low not in GENERIC_ALT and not FILE_LIKE.search(low):
                flags.append("alt-very-short")
        if not (a.get("width") and a.get("height")) and "aspect-ratio" not in (a.get("style") or ""):
            flags.append("no-dimensions (layout shift risk)")
        if i == 0 and lm == "native":
            flags.append("first-image-lazy (likely LCP element, do not lazy-load)")
        if i == 0 and (a.get("fetchpriority") or "").lower() != "high":
            flags.append("first-image-without-fetchpriority-high (check it is the LCP element)")
        if i >= 3 and lm == "none":
            flags.append("below-fold-candidate-not-lazy")
        if ext in LEGACY and not any(t in ("image/webp", "image/avif") for t in a["_source_types"]):
            flags.append("legacy-format (consider webp or avif)")
        stem = stem_of(src)
        if src and (CAMERA_NAME.match(stem) or FILE_LIKE.match(stem)):
            flags.append("non-descriptive-file-name")
        size = None
        cat = category(i, a)
        if sizes is not None and src in sizes:
            size = int(sizes[src])
            warn, crit = THRESHOLDS[cat]
            if size > crit:
                flags.append(f"oversized-critical ({size // 1000} KB, {cat})")
            elif size > warn:
                flags.append(f"oversized-warning ({size // 1000} KB, {cat})")
        for f in flags:
            key = f.split(" ")[0]
            flags_total[key] = flags_total.get(key, 0) + 1
        rows.append({"index": i, "src": src, "format": ext or "unknown", "alt": alt, "category": cat,
                     "width": a.get("width") or None, "height": a.get("height") or None,
                     "loading": a.get("loading") or None, "lazy_method": lm,
                     "fetchpriority": a.get("fetchpriority") or None, "bytes": size, "flags": flags})
    return {"images": len(rows), "sizes_measured": sizes is not None, "flag_counts": flags_total, "items": rows}


SAMPLE = """<html><body>
<img src="/img/IMG_1234.jpg" loading="lazy" alt="photo">
<picture><source srcset="a.avif" type="image/avif"><img src="/img/team-meeting-office.jpg" width="800" height="600" alt="Team meeting in a modern office conference room" decoding="async"></picture>
<img src="/img/x.png" alt="">
<img data-src="/img/product-blue-shoes.webp" class="lazyload" width="400" height="300" alt="Blue running shoes, side view">
<img src="/img/chart.png" width="600" height="300" alt="Bar chart of monthly signups">
<noscript><img src="/img/ignored.jpg"></noscript>
</body></html>"""


def render(r):
    print(f"Images: {r['images']}  (sizes {'measured' if r['sizes_measured'] else 'not measured'})")
    for k, v in sorted(r["flag_counts"].items()):
        print(f"  {k}: {v}")
    for it in r["items"]:
        print(f"[{it['index']}] {it['src'] or '(no src)'}  format={it['format']}  lazy={it['lazy_method']}  alt={it['alt']!r}")
        for f in it["flags"]:
            print(f"      - {f}")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("file", nargs="?", help="HTML file, or - for stdin")
    p.add_argument("--sizes", help="JSON file mapping src to bytes")
    p.add_argument("--json", action="store_true")
    p.add_argument("--sample", action="store_true")
    a = p.parse_args(argv)
    if a.sample:
        html = SAMPLE
    elif a.file:
        try:
            html = sys.stdin.read() if a.file == "-" else open(a.file, encoding="utf-8", errors="replace").read()
        except OSError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
    else:
        p.error("a file is required (or use --sample)")
    sizes = None
    if a.sizes:
        try:
            sizes = json.load(open(a.sizes, encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            print(f"error: cannot read sizes file: {exc}", file=sys.stderr)
            return 2
    r = audit(html, sizes)
    print(json.dumps(r, indent=2)) if a.json else render(r)
    return 0


if __name__ == "__main__":
    sys.exit(main())
