---
name: geocoding-and-directions
description: "Keyless geocoding: address to coordinates, reverse geocode, nearby places by category, bounding-box search, distance, route and turn-by-turn directions, timezone for a coordinate. Adresten koordinat, koordinattan adres, yakındaki yerler, iki nokta arası mesafe, yol tarifi, saat dilimi."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Geocoding and directions

Answer location questions (where is this, what is at these coordinates, what is nearby, how far, how do I get there, what time is it there) with one standard-library Python script over free, keyless OpenStreetMap services, or over self-hosted equivalents of them.

All paths below (`scripts/...`, `tests/...`) are relative to the directory that contains this SKILL.md; resolve them from there, for example `D=<that directory>; python3 "$D/scripts/maps_client.py" --help`.

## When to use

- A place name or address needs coordinates: `search`.
- Coordinates need an address (a shared location, a photo's GPS tag, a log line): `reverse`.
- Places of a type around a point or a named place (restaurants, pharmacies, hospitals, ATMs, fuel): `nearby`.
- Road distance and travel time by car, on foot or by bike: `distance`.
- Turn-by-turn steps between two places: `directions`.
- The IANA timezone, UTC offset or local time at a coordinate: `timezone`.
- Everything of a type inside a district or city: `area`, then `bbox`.

## When not to use

- Bulk geocoding (hundreds or thousands of rows) or systematic scraping: the public servers forbid it. Run a self-hosted geocoder and point the script at it (Requirements), or use a downloaded data extract.
- Live traffic, transit timetables, ratings or reviews: OpenStreetMap does not hold them; say so instead of guessing.
- Emergency routing or anything safety-critical: tell the user to use official sources.
- Tracking or locating a private individual: refuse.
- Business facts beyond what the map holds (is it still open, current prices): verify with a web search; map data is community-maintained.

## Requirements

- Python 3.9+ standard library only (`zoneinfo` is used for timezone offsets). No API key, no paid service.
- Network access to the services below. They are free and keyless but rate-limited and have usage policies: at most 1 geocoder request per second (the script waits before every geocoder call), no bulk jobs, an identifying User-Agent, and "© OpenStreetMap contributors" attribution when results are shown to others.
- Optional: `pip install timezonefinder` gives an offline coordinate-to-timezone lookup that is tried before any service.

Every endpoint is configurable, so the same commands work against private servers:

| Variable | Default | Purpose |
|---|---|---|
| `MAPS_USER_AGENT` | generic skill name | Identify your app; include a contact address (`acme-maps/1.0 (ops@example.com)`) when you use the public geocoder |
| `MAPS_NOMINATIM_URL` | public Nominatim | Geocoder base URL (`/search`, `/reverse`) |
| `MAPS_NOMINATIM_INTERVAL` | `1.0` | Seconds waited before each geocoder call; lower it only for your own server |
| `MAPS_OVERPASS_URLS` | two public Overpass endpoints | Comma-separated POI query endpoints, tried in order |
| `MAPS_ROUTE_URL_DRIVING` | public OSRM demo (car) | OSRM base ending in `/route/v1/<profile>` |
| `MAPS_ROUTE_URL_WALKING` | FOSSGIS foot server | Same, for walking |
| `MAPS_ROUTE_URL_CYCLING` | FOSSGIS bike server | Same, for cycling |
| `MAPS_TIMEZONE_URL` | TimeAPI coordinate endpoint | Third-party timezone lookup; `off` disables it |
| `MAPS_HTTP_TIMEOUT` | `20` | Per-request timeout in seconds |

## Steps

1. **Pick the command** from the table and check that the input is complete. A bare postcode, a common street name or a city that exists in several countries is ambiguous: add the city or country to the text, or pass `--country <ISO code>`.

   | Question | Command |
   |---|---|
   | Coordinates for a name or address | `search "<place>" [--country cc] [--limit N]` |
   | Address for coordinates | `reverse LAT LON` |
   | Places of a type near a point | `nearby LAT LON <category> [--radius M] [--limit N]` |
   | Places of a type near a named place | `nearby --near "<place>" --category <cat> [--category <cat2>]` |
   | Distance and travel time | `distance "<from>" --to "<to>" [--mode driving|walking|cycling]` |
   | Step-by-step route | `directions "<from>" --to "<to>" [--mode ...]` |
   | Timezone and local time | `timezone LAT LON` |
   | Box and size of a district or city | `area "<place>"` |
   | Places of a type inside a box | `bbox SOUTH WEST NORTH EAST <category> [--limit N]` |

2. **If the user gave coordinates, use them directly.** A shared location pin, a GPS tag or any message with latitude and longitude goes straight to `nearby LAT LON ...`, `reverse` or `timezone`. `distance` and `directions` accept `"lat,lon"` for either end and then skip geocoding.

3. **Run the script** and read its single JSON document on stdout.

   ```bash
   python3 "$D/scripts/maps_client.py" search "Statue of Liberty"
   python3 "$D/scripts/maps_client.py" nearby --near "Colosseum, Rome" --category restaurant --radius 500
   python3 "$D/scripts/maps_client.py" nearby 36.17 -115.14 cafe --radius 1500
   python3 "$D/scripts/maps_client.py" distance "Paris" --to "Lyon"
   python3 "$D/scripts/maps_client.py" directions "48.8584,2.2945" --to "Louvre Museum" --mode walking
   python3 "$D/scripts/maps_client.py" timezone 35.6762 139.6503
   python3 "$D/scripts/maps_client.py" area "Downtown Seattle"
   ```

   Categories (46): restaurant, cafe, bar, bakery, convenience_store, hospital, pharmacy, dentist, doctor, veterinary, hotel, guest_house, camp_site, supermarket, bookshop, laundry, atm, bank, gas_station, parking, airport, train_station, bus_stop, taxi, car_wash, car_rental, bicycle_rental, museum, cinema, theatre, nightclub, zoo, school, university, library, police, fire_station, post_office, church, mosque, synagogue, park, gym, swimming_pool, playground, stadium. Repeat `--category` to merge several types in one call; a place matching two types is listed once with `also_matches`.

4. **Check the result before answering.**
   - `"status": "error"`: report the message; on "Could not geocode" retry once with a more specific query or `--country`, not in a loop.
   - `search` returned several candidates: if they are in different cities or countries, ask the user which one, or state which one you used.
   - `possibly_incomplete` on `nearby` or `bbox`: a category hit the fetch cap, so nearer places may be missing; rerun with a smaller `--radius` or a smaller box when completeness matters.
   - `warning` on `distance` or `directions`: the implied speed does not fit the mode (for example a walking route at driving speed), so the route server used another profile. Do not quote that duration; point the matching `MAPS_ROUTE_URL_*` at a server with that profile.
   - `approximate: true` on `timezone`: only a longitude-based offset was available. Say it is approximate and do not use it for scheduling.
   - `warnings` on POI results: the POI server reported a timeout or partial result; say the list may be partial.

5. **Present the answer.**
   - Places: a numbered list with name, distance (`distance_m`), address when present, and the `map_url` link. For "open now?" use `hours`; if it is missing or unclear, say so and verify with a web search.
   - Distance: road distance and duration, with the straight-line distance for comparison.
   - Directions: the numbered `instruction` lines with distances, then total distance and duration, then `directions_url` so the user can open the route on a map.
   - Credit "© OpenStreetMap contributors" when the output is shared beyond the chat.

## Workflow examples

- **"Italian restaurants near the Colosseum"**: `nearby --near "Colosseum, Rome" --category restaurant --radius 500`, then filter on `cuisine` = `italian` and say how many lack a cuisine tag.
- **"What is near the pin they sent?"**: take latitude and longitude from the message, `nearby LAT LON cafe --radius 1500`.
- **"Walk from the hotel to the conference centre"**: `directions "<hotel name, city>" --to "<venue, city>" --mode walking`.
- **"Every pharmacy in this district"**: `area "<district, city>"`, copy `bbox_args`, then `bbox <bbox_args> pharmacy --limit 50`; split the box if `possibly_incomplete` appears.
- **"What time is it in that city?"**: `search "<city>"`, then `timezone LAT LON` with the first result.

## Verification

Offline, no network (mocked HTTP):

```bash
cd "$D" && python3 -m unittest discover -s tests -v
python3 "$D/scripts/maps_client.py" --help
```

Live smoke test, two requests to the public servers:

```bash
python3 "$D/scripts/maps_client.py" search "Statue of Liberty"
# expect lat about 40.689, lon about -74.044
python3 "$D/scripts/maps_client.py" nearby --near "Times Square, New York" --category restaurant --limit 3
# expect 3 restaurants with distance_m under 500
```

The work is done when the answer quotes values from the JSON (not from memory), every warning field in it has been addressed or passed on, and ambiguous places were confirmed.

## Pitfalls

- Answering from memory instead of running the script: coordinates and distances must come from the output.
- Firing many geocoder calls in a loop or in parallel: the public geocoder allows 1 request per second and blocks heavy users. Batch work belongs on a self-hosted server.
- `nearby` needs either `LAT LON` or `--near`. With `--near`, give categories with `--category` or before `--near`: words after `--near` become part of the place name.
- `distance` and `directions` take the destination with `--to`, not as a second positional.
- The public OSRM demo server has only a car profile; walking and cycling therefore default to separate foot and bike servers. If you point routing at one self-hosted server, it answers every mode with its own profile: trust the `warning` field.
- Routing coverage and quality are best in Europe and North America; rural areas may return long detours or no route.
- The POI server can be slow at peak times; the script tries the next endpoint, but a slow answer can still be partial (`warnings`).
- POI completeness depends on mappers: missing names, hours or cuisine tags are common. Never present an empty result as "there is none"; say "none mapped within N m".
- `area` widths are wrong for boxes that cross the 180th meridian; the output flags it.
- The longitude fallback for timezones ignores borders, half-hour zones and daylight saving.
- Do not send private addresses of individuals to public services without the user's consent; prefer a self-hosted geocoder for sensitive data.
