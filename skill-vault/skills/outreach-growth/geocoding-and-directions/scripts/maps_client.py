#!/usr/bin/env python3
"""
maps_client.py - keyless geocoding, POI search, routing and timezone lookup.

Python 3.9+ standard library only. Default data sources are public
OpenStreetMap services (Nominatim, Overpass, OSRM) and TimeAPI.io. Every
endpoint can be pointed at a self-hosted equivalent with an environment
variable, so the same commands work against private servers.

Commands:
  search      geocode a place name or address
  reverse     coordinates to an address
  nearby      POIs by category around a point or a place (--near)
  distance    road distance and travel time between two places
  directions  turn-by-turn steps between two places
  timezone    IANA timezone, UTC offset and local time for coordinates
  area        bounding box and approximate size of a named place
  bbox        POIs by category inside a bounding box

Environment variables (all optional):
  MAPS_USER_AGENT          identifying User-Agent; put a contact address in it
  MAPS_NOMINATIM_URL       geocoder base URL (default public Nominatim)
  MAPS_NOMINATIM_INTERVAL  seconds to wait before each geocoder call (default 1.0)
  MAPS_OVERPASS_URLS       comma-separated Overpass endpoints, tried in order
  MAPS_ROUTE_URL_DRIVING   OSRM route base for driving  (".../route/v1/<profile>")
  MAPS_ROUTE_URL_WALKING   OSRM route base for walking
  MAPS_ROUTE_URL_CYCLING   OSRM route base for cycling
  MAPS_TIMEZONE_URL        coordinate-to-timezone service, or "off" to disable
  MAPS_HTTP_TIMEOUT        per-request timeout in seconds (default 20)

Output: exactly one JSON document on stdout. Errors are JSON with
"status": "error" and exit code 1; usage errors exit 2.
"""

import argparse
import json
import math
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------


def _env(name, default):
    value = os.environ.get(name, "").strip()
    return value if value else default


USER_AGENT = _env("MAPS_USER_AGENT", "geocoding-and-directions-skill/1.0 (python-urllib)")
NOMINATIM_URL = _env("MAPS_NOMINATIM_URL", "https://nominatim.openstreetmap.org").rstrip("/")
NOMINATIM_INTERVAL = float(_env("MAPS_NOMINATIM_INTERVAL", "1.0"))
OVERPASS_URLS = [
    u.strip()
    for u in _env(
        "MAPS_OVERPASS_URLS",
        "https://overpass-api.de/api/interpreter,"
        "https://overpass.kumi.systems/api/interpreter",
    ).split(",")
    if u.strip()
]
# The public OSRM demo server runs only a car profile, so walking and cycling
# default to the FOSSGIS servers that run separate foot and bike profiles.
ROUTE_URLS = {
    "driving": _env("MAPS_ROUTE_URL_DRIVING", "https://router.project-osrm.org/route/v1/driving"),
    "walking": _env("MAPS_ROUTE_URL_WALKING", "https://routing.openstreetmap.de/routed-foot/route/v1/driving"),
    "cycling": _env("MAPS_ROUTE_URL_CYCLING", "https://routing.openstreetmap.de/routed-bike/route/v1/driving"),
}
_tz = _env("MAPS_TIMEZONE_URL", "https://timeapi.io/api/timezone/coordinate")
TIMEZONE_URL = None if _tz.lower() in {"off", "none", "0", "false"} else _tz
HTTP_TIMEOUT = float(_env("MAPS_HTTP_TIMEOUT", "20"))

ATTRIBUTION = "Data (c) OpenStreetMap contributors, ODbL"
MAX_RETRIES = 3
RETRY_DELAY = 2.0          # seconds; doubles on every retry
RETRY_AFTER_CAP = 30.0     # never wait longer than this on a Retry-After header
RETRY_STATUS = {429, 502, 503, 504}

# Plausible upper speeds (km/h) per mode; above this the route server most
# likely used a different profile than the one requested.
MAX_PLAUSIBLE_KMH = {"walking": 8.0, "cycling": 35.0}

# Category -> (OSM key, OSM value) or a list of such pairs.
CATEGORY_TAGS = {
    # Food and drink
    "restaurant": ("amenity", "restaurant"),
    "cafe": ("amenity", "cafe"),
    "bar": ("amenity", "bar"),
    "bakery": [("shop", "bakery"), ("amenity", "bakery")],
    "convenience_store": ("shop", "convenience"),
    # Health
    "hospital": ("amenity", "hospital"),
    "pharmacy": ("amenity", "pharmacy"),
    "dentist": ("amenity", "dentist"),
    "doctor": ("amenity", "doctors"),
    "veterinary": ("amenity", "veterinary"),
    # Accommodation
    "hotel": ("tourism", "hotel"),
    "guest_house": ("tourism", "guest_house"),
    "camp_site": ("tourism", "camp_site"),
    # Shopping and services
    "supermarket": ("shop", "supermarket"),
    "bookshop": ("shop", "books"),
    "laundry": ("shop", "laundry"),
    # Finance
    "atm": ("amenity", "atm"),
    "bank": ("amenity", "bank"),
    # Transport
    "gas_station": ("amenity", "fuel"),
    "parking": ("amenity", "parking"),
    "airport": ("aeroway", "aerodrome"),
    "train_station": ("railway", "station"),
    "bus_stop": ("highway", "bus_stop"),
    "taxi": ("amenity", "taxi"),
    "car_wash": ("amenity", "car_wash"),
    "car_rental": ("amenity", "car_rental"),
    "bicycle_rental": ("amenity", "bicycle_rental"),
    # Culture and entertainment
    "museum": ("tourism", "museum"),
    "cinema": ("amenity", "cinema"),
    "theatre": ("amenity", "theatre"),
    "nightclub": ("amenity", "nightclub"),
    "zoo": ("tourism", "zoo"),
    # Education
    "school": ("amenity", "school"),
    "university": ("amenity", "university"),
    "library": ("amenity", "library"),
    # Public services
    "police": ("amenity", "police"),
    "fire_station": ("amenity", "fire_station"),
    "post_office": ("amenity", "post_office"),
    # Religion (refined by RELIGION_FILTER)
    "church": ("amenity", "place_of_worship"),
    "mosque": ("amenity", "place_of_worship"),
    "synagogue": ("amenity", "place_of_worship"),
    # Recreation
    "park": ("leisure", "park"),
    "gym": ("leisure", "fitness_centre"),
    "swimming_pool": ("leisure", "swimming_pool"),
    "playground": ("leisure", "playground"),
    "stadium": ("leisure", "stadium"),
}
RELIGION_FILTER = {"church": "christian", "mosque": "muslim", "synagogue": "jewish"}
VALID_CATEGORIES = sorted(CATEGORY_TAGS)
OSM_ENGINES = {"driving": "fossgis_osrm_car", "walking": "fossgis_osrm_foot", "cycling": "fossgis_osrm_bike"}

_COORD_RE = re.compile(r"^\s*(-?\d+(?:\.\d+)?)\s*[,\s]\s*(-?\d+(?:\.\d+)?)\s*$")


class FetchError(RuntimeError):
    """A request failed after all retries or with a non-retryable status."""


# ---------------------------------------------------------------------------
# Output helpers
# ---------------------------------------------------------------------------


def print_json(data):
    print(json.dumps(data, indent=2, ensure_ascii=False))


def error_exit(message, code=1):
    print_json({"status": "error", "error": message})
    sys.exit(code)


def _host(url):
    return urllib.parse.urlsplit(url).netloc or url


# ---------------------------------------------------------------------------
# HTTP
# ---------------------------------------------------------------------------


def _retry_after(exc):
    value = (exc.headers or {}).get("Retry-After", "") if hasattr(exc, "headers") else ""
    try:
        return min(float(value), RETRY_AFTER_CAP)
    except (TypeError, ValueError):
        return None


def _error_body(exc):
    try:
        body = exc.read(2000).decode("utf-8", errors="replace")
    except Exception:
        return ""
    try:
        data = json.loads(body)
        if isinstance(data, dict):
            return str(data.get("message") or data.get("error") or data.get("code") or "")[:300]
    except ValueError:
        pass
    return ""


def _request(url, data=None, headers=None, retries=MAX_RETRIES, timeout=None):
    """GET (or POST when data is given) and return parsed JSON.

    Retries 429/502/503/504, network errors and invalid JSON with a doubling
    wait (or the server's Retry-After, capped). Raises FetchError.
    """
    hdrs = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if headers:
        hdrs.update(headers)
    last = None
    for attempt in range(1, retries + 1):
        wait = None
        req = urllib.request.Request(url, data=data, headers=hdrs)
        try:
            with urllib.request.urlopen(req, timeout=timeout or HTTP_TIMEOUT) as resp:
                raw = resp.read().decode("utf-8")
            return json.loads(raw)
        except urllib.error.HTTPError as exc:
            detail = _error_body(exc)
            last = f"HTTP {exc.code} from {_host(url)}" + (f": {detail}" if detail else "")
            if exc.code not in RETRY_STATUS:
                raise FetchError(last) from None
            wait = _retry_after(exc)
        except OSError as exc:  # URLError, timeouts, connection resets
            last = f"network error from {_host(url)}: {getattr(exc, 'reason', exc)}"
        except ValueError as exc:  # invalid JSON or encoding
            last = f"invalid response from {_host(url)}: {exc}"
        if attempt < retries:
            time.sleep(wait if wait is not None else RETRY_DELAY * 2 ** (attempt - 1))
    raise FetchError(f"request failed after {retries} attempts; last error: {last}")


def http_get(url, params=None, retries=MAX_RETRIES):
    if params:
        url = url + "?" + urllib.parse.urlencode(params)
    return _request(url, retries=retries)


def overpass_query(query):
    """POST an Overpass QL query, falling back through OVERPASS_URLS."""
    body = urllib.parse.urlencode({"data": query}).encode("utf-8")
    errors = []
    for url in OVERPASS_URLS:
        try:
            return _request(
                url,
                data=body,
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                retries=2,
                timeout=max(HTTP_TIMEOUT, 40),
            )
        except FetchError as exc:
            errors.append(str(exc))
    raise FetchError("all Overpass endpoints failed: " + " | ".join(errors or ["none configured"]))


# ---------------------------------------------------------------------------
# Geo helpers
# ---------------------------------------------------------------------------


def haversine_m(lat1, lon1, lat2, lon2):
    """Great-circle distance in metres."""
    r = 6_371_000
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def check_coords(lat, lon):
    try:
        lat, lon = float(lat), float(lon)
    except (TypeError, ValueError):
        error_exit("Latitude and longitude must be numeric decimal degrees.", 2)
    if not -90 <= lat <= 90:
        error_exit("Latitude must be between -90 and 90.", 2)
    if not -180 <= lon <= 180:
        error_exit("Longitude must be between -180 and 180.", 2)
    return lat, lon


def parse_coords(text):
    """Return (lat, lon) if text is 'lat,lon' or 'lat lon' in range, else None."""
    m = _COORD_RE.match(text or "")
    if not m:
        return None
    lat, lon = float(m.group(1)), float(m.group(2))
    if -90 <= lat <= 90 and -180 <= lon <= 180:
        return lat, lon
    return None


def map_url(lat, lon):
    return f"https://www.openstreetmap.org/?mlat={lat}&mlon={lon}#map=18/{lat}/{lon}"


def osm_url(osm_type, osm_id):
    return f"https://www.openstreetmap.org/{osm_type}/{osm_id}" if osm_type and osm_id else ""


def directions_link(lat1, lon1, lat2, lon2, mode="driving"):
    route = urllib.parse.quote(f"{lat1},{lon1};{lat2},{lon2}", safe="")
    return f"https://www.openstreetmap.org/directions?engine={OSM_ENGINES[mode]}&route={route}"


# ---------------------------------------------------------------------------
# Geocoder (Nominatim API)
# ---------------------------------------------------------------------------


def _nominatim(path, params):
    time.sleep(NOMINATIM_INTERVAL)  # usage policy: at most 1 request per second
    return http_get(f"{NOMINATIM_URL}/{path}", params=params)


def nominatim_search(query, limit=5, country=None, lang=None):
    params = {"q": query, "format": "jsonv2", "limit": limit, "addressdetails": 1}
    if country:
        params["countrycodes"] = country.lower()
    if lang:
        params["accept-language"] = lang
    result = _nominatim("search", params)
    return result if isinstance(result, list) else []


def nominatim_reverse(lat, lon, lang=None):
    params = {"lat": lat, "lon": lon, "format": "jsonv2", "addressdetails": 1}
    if lang:
        params["accept-language"] = lang
    return _nominatim("reverse", params)


def resolve_place(query, country=None, lang=None):
    """Return (lat, lon, display_name, resolved_by). Coordinates skip the geocoder."""
    coords = parse_coords(query)
    if coords:
        return coords[0], coords[1], f"{coords[0]},{coords[1]}", "coordinates"
    results = nominatim_search(query, limit=1, country=country, lang=lang)
    if not results:
        hint = "" if country else " Add a city or country, or pass --country."
        error_exit(f"Could not geocode: {query}.{hint}")
    r = results[0]
    return float(r["lat"]), float(r["lon"]), r.get("display_name", query), "geocoder"


def _bbox(item):
    bb = item.get("boundingbox") or []
    if len(bb) < 4:
        return None
    return {"south": float(bb[0]), "north": float(bb[1]), "west": float(bb[2]), "east": float(bb[3])}


# ---------------------------------------------------------------------------
# Overpass (POI search)
# ---------------------------------------------------------------------------


def tags_for(category):
    entry = CATEGORY_TAGS[category]
    return list(entry) if isinstance(entry, list) else [entry]


def fetch_count(limit):
    """Overpass returns the first N matches in id order, not the nearest.
    Over-fetch, then sort by distance locally and cut to the limit."""
    return min(max(limit * 5, 50), 500)


def build_overpass(pairs, area_filter, fetch, religion=None):
    rel = f'["religion"="{religion}"]' if religion else ""
    lines = [f'  nwr["{k}"="{v}"]{rel}{area_filter};' for k, v in pairs]
    return "[out:json][timeout:25];\n(\n" + "\n".join(lines) + f"\n);\nout center {fetch};\n"


def parse_overpass_elements(elements, ref_lat=None, ref_lon=None, directions=True):
    places = []
    for el in elements:
        center = el.get("center") or {}
        lat = el.get("lat", center.get("lat"))
        lon = el.get("lon", center.get("lon"))
        if lat is None or lon is None:
            continue
        tags = el.get("tags", {})
        address = ", ".join(
            tags[k] for k in ("addr:housenumber", "addr:street", "addr:city") if tags.get(k)
        )
        place = {
            "name": tags.get("name") or tags.get("name:en") or "",
            "address": address,
            "lat": lat,
            "lon": lon,
            "osm_type": el.get("type", ""),
            "osm_id": el.get("id", ""),
            "map_url": map_url(lat, lon),
            "osm_url": osm_url(el.get("type", ""), el.get("id", "")),
        }
        for src, dst in (("cuisine", "cuisine"), ("opening_hours", "hours"),
                         ("phone", "phone"), ("website", "website"),
                         ("wheelchair", "wheelchair")):
            if tags.get(src):
                place[dst] = tags[src]
        place["tags"] = {
            k: v for k, v in tags.items()
            if k not in {"name", "name:en", "addr:housenumber", "addr:street", "addr:city"}
        }
        if ref_lat is not None and ref_lon is not None:
            place["distance_m"] = round(haversine_m(ref_lat, ref_lon, lat, lon), 1)
            if directions:
                place["directions_url"] = directions_link(ref_lat, ref_lon, lat, lon, "walking")
        places.append(place)
    places.sort(key=lambda p: p.get("distance_m", float("inf")))
    return places


def collect_categories(*groups):
    cats = []
    for group in groups:
        for c in group or []:
            if c:
                cats.append(str(c).lower())
    cats = list(dict.fromkeys(cats))
    if not cats:
        error_exit("Provide at least one category (positional or --category). "
                   f"Valid: {', '.join(VALID_CATEGORIES)}", 2)
    unknown = [c for c in cats if c not in CATEGORY_TAGS]
    if unknown:
        error_exit(f"Unknown category {', '.join(repr(c) for c in unknown)}. "
                   f"Valid: {', '.join(VALID_CATEGORIES)}", 2)
    return cats


def poi_search(categories, area_filter, ref_lat, ref_lon, limit, directions=True):
    """Query each category, merge, dedupe by OSM identity, sort, cut."""
    merged, warnings, incomplete = {}, [], False
    fetch = fetch_count(limit)
    for category in categories:
        raw = overpass_query(build_overpass(tags_for(category), area_filter, fetch,
                                            RELIGION_FILTER.get(category)))
        if raw.get("remark"):
            warnings.append(f"{category}: {raw['remark']}")
        elements = raw.get("elements", [])
        if len(elements) >= fetch:
            incomplete = True
        for place in parse_overpass_elements(elements, ref_lat, ref_lon, directions):
            key = (place["osm_type"], place["osm_id"])
            if key in merged:
                merged[key].setdefault("also_matches", []).append(category)
            else:
                place["category"] = category
                merged[key] = place
    places = sorted(merged.values(), key=lambda p: p.get("distance_m", float("inf")))
    return places[:limit], len(places), incomplete, warnings


# ---------------------------------------------------------------------------
# Routing (OSRM API)
# ---------------------------------------------------------------------------

_INSTRUCTIONS = {
    "depart": ("Depart on {name}", "Depart"),
    "turn": ("Turn {mod} onto {name}", "Turn {mod}"),
    "new name": ("Continue onto {name}", "Continue"),
    "merge": ("Merge {mod} onto {name}", "Merge {mod}"),
    "fork": ("Take the {mod} fork onto {name}", "Take the {mod} fork"),
    "end of road": ("At the end of the road, turn {mod} onto {name}", "At the end of the road, turn {mod}"),
    "continue": ("Continue {mod} on {name}", "Continue {mod}"),
    "on ramp": ("Take the ramp onto {name}", "Take the ramp"),
    "off ramp": ("Take the exit onto {name}", "Take the exit"),
}


def instruction_for(step):
    maneuver = step.get("maneuver", {})
    m_type = maneuver.get("type", "")
    mod = maneuver.get("modifier", "")
    name = step.get("name") or step.get("ref") or ""
    if m_type == "arrive":
        return "Arrive at destination"
    if m_type in {"roundabout", "rotary", "roundabout turn", "exit roundabout", "exit rotary"}:
        kind = "rotary" if "rotary" in m_type else "roundabout"
        exit_no = maneuver.get("exit")
        text = f"Enter the {kind}"
        if exit_no:
            text += f", take exit {exit_no}"
        return text + (f" onto {name}" if name else "")
    if m_type in _INSTRUCTIONS:
        with_name, without = _INSTRUCTIONS[m_type]
        return " ".join((with_name if name else without).format(mod=mod, name=name).split())
    return " ".join(f"{m_type} {mod} {name}".split())


def fmt_duration(seconds):
    if seconds < 60:
        return f"{round(seconds)} s"
    minutes = seconds / 60
    if minutes < 60:
        return f"{round(minutes, 1)} min"
    return f"{int(minutes // 60)} h {round(minutes % 60)} min"


def fmt_distance(metres):
    return f"{round(metres)} m" if metres < 1000 else f"{round(metres / 1000, 2)} km"


def route(o_lat, o_lon, d_lat, d_lon, mode, steps):
    base = ROUTE_URLS[mode].rstrip("/")
    url = (f"{base}/{o_lon},{o_lat};{d_lon},{d_lat}"
           f"?overview=false&steps={'true' if steps else 'false'}")
    data = http_get(url)
    if data.get("code") != "Ok":
        error_exit(f"Routing failed: {data.get('message') or data.get('code', 'unknown error')}")
    routes = data.get("routes") or []
    if not routes:
        error_exit("No route found between the two locations.")
    return routes[0], _host(base)


def plausibility_warning(mode, distance_m, duration_s):
    limit = MAX_PLAUSIBLE_KMH.get(mode)
    if not limit or duration_s <= 0 or distance_m < 500:
        return None
    kmh = distance_m / duration_s * 3.6
    if kmh > limit:
        return (f"Implied {mode} speed is {kmh:.0f} km/h; the route server probably used a "
                f"different profile. Set MAPS_ROUTE_URL_{mode.upper()} to a server with a "
                f"{mode} profile before trusting the duration.")
    return None


def _endpoint(query, lat, lon, name, resolved_by):
    return {"query": query, "display_name": name, "lat": lat, "lon": lon, "resolved_by": resolved_by}


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------


def cmd_search(args):
    query = " ".join(args.query)
    raw = nominatim_search(query, limit=args.limit, country=args.country, lang=args.lang)
    results = []
    for item in raw:
        lat, lon = float(item["lat"]), float(item["lon"])
        results.append({
            "name": item.get("name") or item.get("display_name", ""),
            "display_name": item.get("display_name", ""),
            "lat": lat,
            "lon": lon,
            "category": item.get("category", ""),
            "type": item.get("type", ""),
            "address_type": item.get("addresstype", ""),
            "importance": item.get("importance"),
            "bounding_box": _bbox(item),
            "address": item.get("address", {}),
            "osm_type": item.get("osm_type", ""),
            "osm_id": item.get("osm_id", ""),
            "map_url": map_url(lat, lon),
        })
    print_json({"query": query, "count": len(results), "results": results,
                "attribution": ATTRIBUTION})


def cmd_reverse(args):
    lat, lon = check_coords(args.lat, args.lon)
    data = nominatim_reverse(lat, lon, lang=args.lang)
    if not isinstance(data, dict) or "error" in data:
        error_exit(f"Reverse geocode failed: {data.get('error') if isinstance(data, dict) else data}")
    a = data.get("address", {})
    print_json({
        "lat": lat,
        "lon": lon,
        "display_name": data.get("display_name", ""),
        "address": {
            "house_number": a.get("house_number", ""),
            "road": a.get("road", ""),
            "neighbourhood": a.get("neighbourhood", ""),
            "suburb": a.get("suburb", ""),
            "city": a.get("city") or a.get("town") or a.get("village") or a.get("municipality", ""),
            "county": a.get("county", ""),
            "state": a.get("state", ""),
            "postcode": a.get("postcode", ""),
            "country": a.get("country", ""),
            "country_code": a.get("country_code", ""),
        },
        "osm_type": data.get("osm_type", ""),
        "osm_id": data.get("osm_id", ""),
        "map_url": map_url(lat, lon),
        "attribution": ATTRIBUTION,
    })


def cmd_nearby(args):
    if args.radius <= 0 or args.limit <= 0:  # validate before any network call
        error_exit("--radius and --limit must be positive integers.", 2)
    positional = [x for x in (args.lat, args.lon, args.category) if x is not None]
    if args.near:
        query = " ".join(args.near).strip()
        if not query:
            error_exit("--near needs a place name or address.", 2)
        categories = collect_categories(positional, args.category_list)
        lat, lon, name, _ = resolve_place(query, args.country, args.lang)
    else:
        if args.lat is None or args.lon is None:
            error_exit('Give LAT LON, or --near "<place>". With --near, pass categories '
                       "with --category (words after --near become part of the place name).", 2)
        lat, lon = check_coords(args.lat, args.lon)
        name = None
        categories = collect_categories([args.category], args.category_list)
    places, found, incomplete, warnings = poi_search(
        categories, f"(around:{args.radius},{lat},{lon})", lat, lon, args.limit)
    out = {"center": {"lat": lat, "lon": lon, "display_name": name},
           "categories": categories, "radius_m": args.radius,
           "count": len(places), "matches_found": found, "results": places,
           "attribution": ATTRIBUTION}
    if incomplete:
        out["possibly_incomplete"] = ("A category hit the fetch cap; nearer places may be "
                                      "missing. Reduce --radius for an exhaustive answer.")
    if warnings:
        out["warnings"] = warnings
    print_json(out)


def _route_endpoints(args):
    o_query, d_query = " ".join(args.origin), " ".join(args.to)
    o = resolve_place(o_query, args.country, args.lang)
    d = resolve_place(d_query, args.country, args.lang)
    return o_query, d_query, o, d


def cmd_distance(args):
    o_query, d_query, o, d = _route_endpoints(args)
    r, service = route(o[0], o[1], d[0], d[1], args.mode, steps=False)
    dist, dur = r.get("distance", 0), r.get("duration", 0)
    out = {
        "origin": _endpoint(o_query, *o),
        "destination": _endpoint(d_query, *d),
        "mode": args.mode,
        "distance_km": round(dist / 1000, 3),
        "distance_m": round(dist, 1),
        "duration_minutes": round(dur / 60, 2),
        "duration_seconds": round(dur, 1),
        "straight_line_km": round(haversine_m(o[0], o[1], d[0], d[1]) / 1000, 3),
        "route_service": service,
        "directions_url": directions_link(o[0], o[1], d[0], d[1], args.mode),
        "attribution": ATTRIBUTION,
    }
    warning = plausibility_warning(args.mode, dist, dur)
    if warning:
        out["warning"] = warning
    print_json(out)


def cmd_directions(args):
    o_query, d_query, o, d = _route_endpoints(args)
    r, service = route(o[0], o[1], d[0], d[1], args.mode, steps=True)
    dist, dur = r.get("distance", 0), r.get("duration", 0)
    steps = []
    for leg in r.get("legs", []):
        for step in leg.get("steps", []):
            sd, st = step.get("distance", 0), step.get("duration", 0)
            steps.append({
                "step": len(steps) + 1,
                "instruction": instruction_for(step),
                "distance": fmt_distance(sd),
                "distance_m": round(sd, 1),
                "duration": fmt_duration(st),
                "duration_s": round(st, 1),
                "road_name": step.get("name") or step.get("ref") or "",
                "maneuver": step.get("maneuver", {}).get("type", ""),
            })
    out = {
        "origin": _endpoint(o_query, *o),
        "destination": _endpoint(d_query, *d),
        "mode": args.mode,
        "total_distance": fmt_distance(dist),
        "total_distance_m": round(dist, 1),
        "total_duration": fmt_duration(dur),
        "total_duration_s": round(dur, 1),
        "step_count": len(steps),
        "steps": steps,
        "route_service": service,
        "directions_url": directions_link(o[0], o[1], d[0], d[1], args.mode),
        "attribution": ATTRIBUTION,
    }
    warning = plausibility_warning(args.mode, dist, dur)
    if warning:
        out["warning"] = warning
    print_json(out)


def _offset_text(seconds):
    sign = "+" if seconds >= 0 else "-"
    seconds = abs(int(seconds))
    return f"{sign}{seconds // 3600:02d}:{seconds % 3600 // 60:02d}"


def zone_details(name):
    """UTC offset, DST flag and local time for an IANA zone, computed locally."""
    try:
        from zoneinfo import ZoneInfo
        now = datetime.now(ZoneInfo(name))
    except Exception:
        return None
    return {
        "utc_offset": _offset_text(now.utcoffset().total_seconds()),
        "dst_active": bool(now.dst()),
        "current_time": now.isoformat(timespec="seconds"),
    }


def cmd_timezone(args):
    lat, lon = check_coords(args.lat, args.lon)
    name, source, service_time, notes = None, None, None, []

    # 1. Offline lookup when the optional timezonefinder package is installed.
    try:
        from timezonefinder import TimezoneFinder  # optional, not required
        name = TimezoneFinder().timezone_at(lng=lon, lat=lat)
        source = "timezonefinder (offline)" if name else None
    except ImportError:
        pass
    except Exception as exc:
        notes.append(f"timezonefinder failed: {exc}")

    # 2. Coordinate-to-timezone service (third party, can be disabled).
    if not name and TIMEZONE_URL:
        try:
            data = http_get(TIMEZONE_URL, {"latitude": lat, "longitude": lon}, retries=2)
            if isinstance(data, dict) and data.get("timeZone"):
                name, source = data["timeZone"], _host(TIMEZONE_URL)
                service_time = data.get("currentLocalTime")
        except FetchError as exc:
            notes.append(f"timezone service failed: {exc}")
    elif not name:
        notes.append("timezone service disabled (MAPS_TIMEZONE_URL=off)")

    out = {"lat": lat, "lon": lon}
    if name:
        details = zone_details(name) or {"utc_offset": None, "dst_active": None,
                                         "current_time": service_time}
        out.update({"timezone": name, **details, "source": source, "approximate": False})
    else:
        # 3. Last resort: offset from longitude. Not a real timezone.
        hours = round(lon / 15)
        out.update({
            "timezone": None,
            "utc_offset": _offset_text(hours * 3600),
            "dst_active": None,
            "current_time": None,
            "source": "longitude approximation (lon / 15)",
            "approximate": True,
            "warning": ("Approximate offset from longitude only: ignores political borders, "
                        "half-hour zones and daylight saving. Do not use it for scheduling; "
                        "install timezonefinder or enable a timezone service."),
        })
    if notes:
        out["notes"] = notes
    print_json(out)


def cmd_area(args):
    query = " ".join(args.place)
    raw = nominatim_search(query, limit=1, country=args.country, lang=args.lang)
    if not raw:
        error_exit(f"Could not find place: {query}")
    item = raw[0]
    bb = _bbox(item)
    if not bb:
        error_exit(f"No bounding box available for: {query}")
    avg_lat = (bb["south"] + bb["north"]) / 2
    height_km = haversine_m(bb["south"], bb["west"], bb["north"], bb["west"]) / 1000
    width_km = haversine_m(avg_lat, bb["west"], avg_lat, bb["east"]) / 1000
    out = {
        "query": query,
        "display_name": item.get("display_name", ""),
        "lat": float(item["lat"]),
        "lon": float(item["lon"]),
        "category": item.get("category", ""),
        "type": item.get("type", ""),
        "bounding_box": bb,
        "bbox_args": f"{bb['south']} {bb['west']} {bb['north']} {bb['east']}",
        "dimensions": {"width_km": round(width_km, 3), "height_km": round(height_km, 3)},
        "approx_area_km2": round(width_km * height_km, 3),
        "osm_type": item.get("osm_type", ""),
        "osm_id": item.get("osm_id", ""),
        "attribution": ATTRIBUTION,
    }
    if bb["west"] > bb["east"]:
        out["warning"] = "Bounding box crosses the antimeridian; width and area are wrong."
    print_json(out)


def cmd_bbox(args):
    try:
        lat1, lon1, lat2, lon2 = (float(v) for v in (args.lat1, args.lon1, args.lat2, args.lon2))
    except ValueError:
        error_exit("All bounding box values must be numeric.", 2)
    south, north = sorted((lat1, lat2))
    west, east = sorted((lon1, lon2))
    check_coords(south, west)
    check_coords(north, east)
    if args.limit <= 0:
        error_exit("--limit must be a positive integer.", 2)
    categories = collect_categories([args.category], args.category_list)
    c_lat, c_lon = (south + north) / 2, (west + east) / 2
    places, found, incomplete, warnings = poi_search(
        categories, f"({south},{west},{north},{east})", c_lat, c_lon, args.limit,
        directions=False)
    out = {"bounding_box": {"south": south, "west": west, "north": north, "east": east},
           "categories": categories, "count": len(places), "matches_found": found,
           "sorted_by": "distance from the box centre", "results": places,
           "attribution": ATTRIBUTION}
    if incomplete:
        out["possibly_incomplete"] = "A category hit the fetch cap; split the box for a full list."
    if warnings:
        out["warnings"] = warnings
    print_json(out)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def build_parser():
    parser = argparse.ArgumentParser(
        prog="maps_client.py",
        description="Keyless geocoding, POI search, routing, directions, timezone and "
                    "area lookup on OpenStreetMap services (endpoints configurable).",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  maps_client.py search Eiffel Tower\n"
            "  maps_client.py search 90210 --country us\n"
            "  maps_client.py reverse 48.8584 2.2945\n"
            "  maps_client.py nearby 48.8584 2.2945 restaurant --radius 800\n"
            '  maps_client.py nearby --near "Times Square, New York" --category cafe\n'
            "  maps_client.py distance Paris --to Lyon --mode driving\n"
            '  maps_client.py directions "48.8584,2.2945" --to "Louvre Museum" --mode walking\n'
            "  maps_client.py timezone 35.6762 139.6503\n"
            '  maps_client.py area "Manhattan, New York"\n'
            "  maps_client.py bbox 40.75 -74.00 40.77 -73.98 restaurant --limit 20"
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")

    geo = argparse.ArgumentParser(add_help=False)
    geo.add_argument("--country", metavar="CC",
                     help="Restrict geocoding to ISO 3166-1 alpha-2 codes, comma-separated (e.g. us,ca).")
    geo.add_argument("--lang", metavar="LANG",
                     help="Preferred result language (e.g. en, tr).")

    lang_only = argparse.ArgumentParser(add_help=False)
    lang_only.add_argument("--lang", metavar="LANG", help="Preferred result language.")

    p = sub.add_parser("search", parents=[geo], help="Geocode a place name or address.")
    p.add_argument("query", nargs="+", help="Place name or address.")
    p.add_argument("--limit", "-n", type=int, default=5, help="Maximum results (default 5).")

    p = sub.add_parser("reverse", parents=[lang_only], help="Coordinates to an address.")
    p.add_argument("lat")
    p.add_argument("lon")

    cats = ", ".join(VALID_CATEGORIES)
    p = sub.add_parser(
        "nearby", parents=[geo], formatter_class=argparse.RawDescriptionHelpFormatter,
        help="Find places of one or more categories around a point.",
        description=("Find POIs around LAT LON, or around a place with --near.\n"
                     "Repeat --category to merge several categories in one call.\n"
                     f"Categories: {cats}"))
    p.add_argument("lat", nargs="?", help="Centre latitude (omit with --near).")
    p.add_argument("lon", nargs="?", help="Centre longitude (omit with --near).")
    p.add_argument("category", nargs="?", help="Category (or use --category).")
    p.add_argument("--near", nargs="+", metavar="PLACE", help="Place or address to search around.")
    p.add_argument("--category", action="append", dest="category_list", default=[],
                   metavar="CAT", help="Category; repeatable.")
    p.add_argument("--radius", "-r", type=int, default=500, help="Radius in metres (default 500).")
    p.add_argument("--limit", "-n", type=int, default=10, help="Maximum results (default 10).")

    for name, helptext in (("distance", "Road distance and travel time."),
                           ("directions", "Turn-by-turn directions.")):
        p = sub.add_parser(name, parents=[geo], help=helptext,
                           description=helptext + ' Places may be names, addresses or "lat,lon".')
        p.add_argument("origin", nargs="+", help='Origin place, address or "lat,lon".')
        p.add_argument("--to", nargs="+", required=True, metavar="DEST",
                       help='Destination place, address or "lat,lon".')
        p.add_argument("--mode", "-m", default="driving", choices=list(ROUTE_URLS),
                       help="Travel mode (default driving).")

    p = sub.add_parser("timezone", help="Timezone and local time for coordinates.")
    p.add_argument("lat")
    p.add_argument("lon")

    p = sub.add_parser("area", parents=[geo], help="Bounding box and size of a named place.")
    p.add_argument("place", nargs="+", help="Place name.")

    p = sub.add_parser(
        "bbox", formatter_class=argparse.RawDescriptionHelpFormatter,
        help="Find places of a category inside a bounding box.",
        description=("Search POIs inside a box. Get a box from the 'area' command.\n"
                     f"Categories: {cats}"))
    p.add_argument("lat1")
    p.add_argument("lon1")
    p.add_argument("lat2")
    p.add_argument("lon2")
    p.add_argument("category", nargs="?", help="Category (or use --category).")
    p.add_argument("--category", action="append", dest="category_list", default=[],
                   metavar="CAT", help="Category; repeatable.")
    p.add_argument("--limit", "-n", type=int, default=20, help="Maximum results (default 20).")
    return parser


COMMANDS = {
    "search": cmd_search,
    "reverse": cmd_reverse,
    "nearby": cmd_nearby,
    "distance": cmd_distance,
    "directions": cmd_directions,
    "timezone": cmd_timezone,
    "area": cmd_area,
    "bbox": cmd_bbox,
}


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        COMMANDS[args.command](args)
    except FetchError as exc:
        error_exit(str(exc))


if __name__ == "__main__":
    main()
