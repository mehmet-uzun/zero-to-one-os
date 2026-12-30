#!/usr/bin/env python3
"""Keyless competitor discovery around a business address (stdlib only).

Geocodes an address with Nominatim, then lists same-category places inside a radius with Overpass
(OpenStreetMap data, ODbL: keep the attribution "Data from OpenStreetMap"). No reviews or ratings exist in this data.

Usage:
  python3 geo_competitors.py --address "123 Market Street, Springfield" --tag amenity=dentist --radius 3000
  python3 geo_competitors.py --lat 41.0082 --lon 28.9784 --tag shop=bakery --radius 2000 --json
  python3 geo_competitors.py --lat 41.0 --lon 29.0 --tag amenity=cafe --dry-run     (prints the query, no network)

Limits: Nominatim allows 1 request per second and forbids bulk use; cache results. Data quality varies by region.
Common tags: amenity=restaurant|cafe|dentist|doctors|pharmacy|bank, office=lawyer|accountant, craft=plumber|electrician,
shop=car_repair|bakery|clothes, tourism=hotel.
"""
import argparse
import json
import math
import re
import urllib.parse
import urllib.request

UA = "offsite-seo-authority/1.0 (competitor radius audit)"


def http(url, data=None):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.loads(r.read().decode("utf-8"))


def hav(lat1, lon1, lat2, lon2):
    p = math.pi / 180
    a = math.sin((lat2 - lat1) * p / 2) ** 2 + math.cos(lat1 * p) * math.cos(lat2 * p) * math.sin((lon2 - lon1) * p / 2) ** 2
    return 2 * 6371000 * math.asin(math.sqrt(a))


def query(tag, radius, lat, lon):
    if "=" not in tag:
        raise SystemExit("--tag must look like key=value")
    k, v = tag.split("=", 1)
    if not re.fullmatch(r"[a-z_:]+", k) or not re.fullmatch(r"[a-z_|]+", v):
        raise SystemExit("--tag must look like key=value with lowercase letters, underscores or |")
    sel = '["%s"~"^(%s)$"]' % (k, v) if "|" in v else '["%s"="%s"]' % (k, v)
    return "[out:json][timeout:25];(node%s(around:%d,%s,%s);way%s(around:%d,%s,%s););out center tags;" % (sel, radius, lat, lon, sel, radius, lat, lon)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--address")
    ap.add_argument("--lat", type=float)
    ap.add_argument("--lon", type=float)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--radius", type=int, default=3000)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    lat, lon = a.lat, a.lon
    if lat is None or lon is None:
        if not a.address:
            ap.error("give --address or --lat and --lon")
        if a.dry_run:
            print("would geocode:", a.address)
            return
        g = http("https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode({"q": a.address, "format": "json", "limit": 1}))
        if not g:
            raise SystemExit("geocoding found nothing; pass --lat and --lon")
        lat, lon = float(g[0]["lat"]), float(g[0]["lon"])
    q = query(a.tag, a.radius, lat, lon)
    if a.dry_run:
        print(q)
        return
    els = http("https://overpass-api.de/api/interpreter", urllib.parse.urlencode({"data": q}).encode())["elements"]
    rows = []
    for e in els:
        c = e.get("center") or e
        t = e.get("tags", {})
        if "lat" not in c:
            continue
        rows.append({"name": t.get("name", "(unnamed)"), "distance_m": round(hav(lat, lon, c["lat"], c["lon"])), "phone": t.get("phone"),
                     "website": t.get("website"), "address": " ".join(filter(None, [t.get("addr:street"), t.get("addr:housenumber"), t.get("addr:city")]))})
    rows.sort(key=lambda r: r["distance_m"])
    out = {"center": {"lat": lat, "lon": lon}, "radius_m": a.radius, "count": len(rows), "attribution": "Data from OpenStreetMap", "places": rows}
    if a.json:
        print(json.dumps(out, indent=2, ensure_ascii=False))
    else:
        print("%d places within %d m (Data from OpenStreetMap)" % (len(rows), a.radius))
        for r in rows[:30]:
            print("  %5d m  %s  %s" % (r["distance_m"], r["name"], r["website"] or ""))


if __name__ == "__main__":
    main()
