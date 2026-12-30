#!/usr/bin/env python3
"""NAP (name, address, phone) consistency checker, offline and stdlib only.

Modes:
  compare  python3 nap_check.py compare --canonical canonical.json --listings listings.json [--json]
  page     python3 nap_check.py page --canonical canonical.json --url https://example.com/contact [--json]
  sample   python3 nap_check.py sample        (prints example input files)

canonical.json: {"name": "...", "phone": "...", "address": "one string" | {"street","city","state","zip"}}
listings.json : [{"directory": "google_business_profile", "listed": true, "url": "...", "name": "...", "phone": "...", "address": ...}]
page mode compares three sources the site itself exposes: visible HTML text, tel: links, and JSON-LD.
Severity: name mismatch = Critical, address = High, phone = Medium. Unlisted tier-1 directory = Critical.
Directory tiers: 1 = maps platforms (Google, Apple, Bing), 2 = major review/trust directories, 3 = the rest.
"""
import argparse
import json
import re
import sys
import unicodedata

TIERS = {"google_business_profile": 1, "apple_maps": 1, "bing_places": 1, "yelp": 2, "bbb": 2, "facebook": 3, "yellow_pages": 3}
LEGAL = ("llc", "inc", "ltd", "corp", "co", "gmbh", "sti", "as", "sa", "plc")
ABBR = {"st": "street", "ave": "avenue", "blvd": "boulevard", "dr": "drive", "rd": "road", "ln": "lane", "ct": "court", "pl": "place",
        "ste": "suite", "apt": "apartment", "mah": "mahallesi", "cad": "caddesi", "sok": "sokak", "bul": "bulvari", "no": "number"}
STATES = {"al": "alabama", "ak": "alaska", "az": "arizona", "ar": "arkansas", "ca": "california", "co": "colorado", "ct": "connecticut",
          "de": "delaware", "fl": "florida", "ga": "georgia", "hi": "hawaii", "id": "idaho", "il": "illinois", "in": "indiana", "ia": "iowa",
          "ks": "kansas", "ky": "kentucky", "la": "louisiana", "me": "maine", "md": "maryland", "ma": "massachusetts", "mi": "michigan",
          "mn": "minnesota", "ms": "mississippi", "mo": "missouri", "mt": "montana", "ne": "nebraska", "nv": "nevada", "nh": "new hampshire",
          "nj": "new jersey", "nm": "new mexico", "ny": "new york", "nc": "north carolina", "nd": "north dakota", "oh": "ohio", "ok": "oklahoma",
          "or": "oregon", "pa": "pennsylvania", "ri": "rhode island", "sc": "south carolina", "sd": "south dakota", "tn": "tennessee",
          "tx": "texas", "ut": "utah", "vt": "vermont", "va": "virginia", "wa": "washington", "wv": "west virginia", "wi": "wisconsin", "wy": "wyoming"}


def fold(s):
    s = str(s).replace("ı", "i").replace("İ", "i")
    s = unicodedata.normalize("NFKD", s)
    return "".join(c for c in s if not unicodedata.combining(c)).lower()


def n_phone(p):
    d = re.sub(r"\D", "", str(p or ""))
    return d[-10:] if len(d) >= 10 else d


def n_name(s):
    w = re.sub(r"[^\w\s]", " ", fold(s)).split()
    return " ".join(x for x in w if x not in LEGAL)


def n_addr(s):
    if isinstance(s, dict):
        s = " ".join(str(s.get(k, "")) for k in ("street", "city", "state", "zip"))
    w = re.sub(r"[^\w\s]", " ", fold(s)).split()
    return " ".join(STATES.get(x, ABBR.get(x, x)) for x in w)


def compare(canon, listing):
    out = []
    if n_name(canon.get("name", "")) != n_name(listing.get("name", "")):
        out.append(("Critical", "name", canon.get("name"), listing.get("name") or "(missing)"))
    if n_addr(canon.get("address", "")) != n_addr(listing.get("address", "")):
        out.append(("High", "address", canon.get("address"), listing.get("address") or "(missing)"))
    if n_phone(canon.get("phone")) != n_phone(listing.get("phone")):
        out.append(("Medium", "phone", canon.get("phone"), listing.get("phone") or "(missing)"))
    return out


def run_compare(canon, listings):
    rows, summary = [], {"checked": len(listings), "consistent": 0, "mismatched": 0, "not_listed": 0, "critical": 0}
    for L in listings:
        d = L.get("directory", "unknown")
        tier = TIERS.get(d, 3)
        if not L.get("listed", True):
            summary["not_listed"] += 1
            summary["critical"] += tier == 1
            rows.append({"directory": d, "tier": tier, "state": "not_listed", "diffs": []})
            continue
        diffs = compare(canon, L)
        summary["mismatched" if diffs else "consistent"] += 1
        summary["critical"] += any(x[0] == "Critical" for x in diffs)
        rows.append({"directory": d, "tier": tier, "url": L.get("url", ""), "state": "mismatch" if diffs else "ok",
                     "diffs": [dict(zip(("severity", "field", "canonical", "found"), x)) for x in diffs]})
    rows.sort(key=lambda r: (r["tier"], r["state"] == "ok"))
    return {"summary": summary, "rows": rows}


def run_page(canon, url):
    from safe_fetch import fetch
    res = fetch(url)
    if res["error"] or not res["status"] or res["status"] >= 400:
        return {"error": res["error"] or "http %s" % res["status"]}
    html = res["text"]
    visible = fold(re.sub(r"<[^>]+>", " ", re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", html)))
    tel = [n_phone(m) for m in re.findall(r'href=["\']tel:([^"\']+)', html, re.I)]
    ld = []
    for blob in re.findall(r'(?is)<script[^>]+application/ld\+json[^>]*>(.*?)</script>', html):
        try:
            ld.append(json.loads(blob))
        except json.JSONDecodeError:
            continue

    def walk(x):
        if isinstance(x, dict):
            yield x
            for v in x.values():
                yield from walk(v)
        elif isinstance(x, list):
            for v in x:
                yield from walk(v)
    biz = [o for o in walk(ld) if o.get("telephone") or (o.get("address") and o.get("name"))]
    schema = []
    for o in biz:
        a = o.get("address")
        if isinstance(a, dict):
            a = " ".join(str(a.get(k, "")) for k in ("streetAddress", "addressLocality", "addressRegion", "postalCode"))
        schema.append({"name": o.get("name", ""), "phone": o.get("telephone", ""), "address": a or ""})
    cp, ca = n_phone(canon.get("phone")), n_addr(canon.get("address", ""))
    addr = canon.get("address")
    street = n_addr(addr.get("street", "")) if isinstance(addr, dict) else " ".join(ca.split()[:4])
    return {"url": url,
            "visible_html": {"name": n_name(canon.get("name", "")) in visible or n_name(canon.get("name", "")) in n_name(visible),
                             "phone": cp in re.sub(r"\D", "", visible) if cp else None,
                             "address_street": bool(street) and street in n_addr(visible)},
            "tel_links": {"found": tel, "match": cp in tel if cp else None},
            "json_ld": [dict(s, diffs=[dict(zip(("severity", "field", "canonical", "found"), x)) for x in compare(canon, s)]) for s in schema]}


SAMPLE_C = {"name": "Acme Plumbing", "phone": "+1 415 555 0100", "address": {"street": "123 Market Street", "city": "Springfield", "state": "CA", "zip": "94102"}}
SAMPLE_L = [{"directory": "google_business_profile", "listed": True, "name": "Acme Plumbing", "phone": "(415) 555-0100",
             "address": {"street": "123 Market St", "city": "Springfield", "state": "California", "zip": "94102"}},
            {"directory": "yelp", "listed": True, "name": "Acme Plumbing LLC", "phone": "415-555-0199",
             "address": {"street": "123 Market Street", "city": "Springfield", "state": "CA", "zip": "94102"}},
            {"directory": "apple_maps", "listed": False}]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["compare", "page", "sample"])
    ap.add_argument("--canonical")
    ap.add_argument("--listings")
    ap.add_argument("--url")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if a.mode == "sample":
        print(json.dumps({"canonical.json": SAMPLE_C, "listings.json": SAMPLE_L}, indent=2))
        return
    if not a.canonical:
        ap.error("--canonical is required")
    canon = json.load(open(a.canonical, encoding="utf-8"))
    if a.mode == "compare":
        if not a.listings:
            ap.error("--listings is required")
        res = run_compare(canon, json.load(open(a.listings, encoding="utf-8")))
    else:
        if not a.url:
            ap.error("--url is required")
        sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
        res = run_page(canon, a.url)
    if a.json or a.mode == "page":
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return
    s = res["summary"]
    print("NAP report: checked %(checked)d, consistent %(consistent)d, mismatched %(mismatched)d, not listed %(not_listed)d, critical %(critical)d" % s)
    for r in res["rows"]:
        print("  tier %d  %-26s %s" % (r["tier"], r["directory"], r["state"]))
        for d in r["diffs"]:
            print("      [%s] %s: expected %r, found %r" % (d["severity"], d["field"], d["canonical"], d["found"]))


if __name__ == "__main__":
    main()
