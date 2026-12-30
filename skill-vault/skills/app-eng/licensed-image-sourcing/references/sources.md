# Sources

Six keyless public APIs. The script asks each one in turn, one request at a time per host, with a pause between requests (the `interval` below) and one retry on HTTP 429 or 503 that honours a `Retry-After` of up to 30 seconds. It never runs parallel requests against one service.

## Contents

- [Which source for what](#which-source-for-what)
- [Per source](#per-source)
- [Etiquette that applies everywhere](#etiquette-that-applies-everywhere)

## Which source for what

| Need | Start with | Then |
|---|---|---|
| A place as it looks now, a street, a landscape, a building | `commons` | `openverse` |
| A place or trade in the past: harbour 1920, old shopfront, factory floor | `commons` (archival scans), `archive` | `openverse` |
| Old maps, engravings, botanical plates, prints, posters | `commons`, `met`, `aic` | `archive` |
| A museum object of a kind (ceramics, textiles, tools, instruments) | `met`, `aic` | `commons` |
| A painting or photograph as a mood image | `aic`, `met` | `commons` |
| Earth from orbit, space, aircraft, launches, laboratories | `nasa` | `commons` |
| Many candidates across hosts in one call | `openverse` | open each page to confirm |

Queries work best in the subject's own words plus a medium ("harbour postcard", "harbour old map", "azulejo tiles", "rotterdam harbour 1920", "basalt texture"). The museum sources match one or two words best.

## Per source

### `commons`: Wikimedia Commons

- Request: the MediaWiki Action API, `generator=search` in the file namespace (`filetype:bitmap`, and `filew:>` when a minimum width is set), `prop=imageinfo` with `extmetadata`. Interval 0.5 s.
- Licence signal: `extmetadata.License` (template code such as `cc-by-sa-4.0`, `cc0`, `pd-...`) and `LicenseShortName`. `pd-us...` templates are public domain in the United States only: the script keeps them with a note. "No restrictions" (archives that state no known copyright restrictions) is not a licence and is rejected. GFDL, generic "attribution" templates and anything else are rejected.
- Image: the API returns a thumbnail at a standard step width (for example 1920 px even when 1600 was asked) and the original; the script uses the thumbnail when it is smaller than the original or when the original is not a web format (TIFF, PDF scans). Query strings are stripped from every URL.
- `Restrictions` (personality rights, trademark, insignia) is copied into the notes: read it before using a picture of a person or a logo.
- Terms: every request must carry a User-Agent that names the client, ideally with contact details (set `OPEN_IMAGE_CONTACT`); clients without one can be blocked without warning. Authenticated clients get higher limits; this script is anonymous and serial on purpose.

### `openverse`: Openverse

- Request: `GET /v1/images/?q=&license=cc0,pdm,by,by-sa&page_size=` (at most 20 without a key), optional `aspect_ratio`. Interval 1 s.
- Licence signal: `license` and `license_version` per record (`pdm` is the public domain mark). The API filters by licence, and the script checks every record again.
- Records point to the hosting site (Flickr, Commons, museums, libraries). The licence is the one that site states, so open `page_url` before using a picture. The credit names the hosting site.
- Terms: anonymous requests are rate limited (HTTP 429); a registered key raises the limits but is not used here.

### `met`: The Metropolitan Museum of Art (Open Access)

- Request: `GET /public/collection/v1.1/search?q=&hasImages=true&limit=&offset=` (paginated; the unpaginated `v1/search` was retired on 2026-10-01 and answers HTTP 410), then `GET /public/collection/v1/objects/{id}` per hit (at most 20). Interval 0.1 s. Checked live on 2026-10-22.
- Licence signal: `isPublicDomain: true` means the image is in the Open Access set (CC0). Anything else is rejected.
- The search reads every field of a record, so some hits are off the subject: look at the titles. Pixel size is known only after download.
- Terms: no key; the museum asks callers to stay under 80 requests per second.

### `aic`: Art Institute of Chicago

- Request: `GET /api/v1/artworks/search?q=&query[term][is_public_domain]=true&fields=...`. The image URL is built on the museum's IIIF server from `image_id` at the requested width (capped at the stored width). Interval 1 s.
- Licence signal: `is_public_domain: true` (CC0 image). The API states that its `description` text is CC BY while the other data is CC0: do not copy label text into a page without credit.
- Send the `AIC-User-Agent` header; the image server turns away clients that do not identify themselves, which is why downloads go through `get`, not through plain curl or wget.
- Terms: no key; third-party API directories report an anonymous limit of about 60 requests per minute (not confirmed against the museum's own documentation here), so the script keeps one request per second.

### `archive`: Internet Archive (images)

- Request: `GET /advancedsearch.php` with `mediatype:(image)` and a `licenseurl` filter for the accepted licences, then `GET /metadata/{identifier}` for the file list of each usable item (only as many as `--limit`). Interval 0.5 s.
- Licence signal: the item's `licenseurl` (Creative Commons URL or public domain mark), re-read from the item metadata.
- Licences are stated by the uploader and are not checked by the archive: confirm on the item page, and prefer items from a named institution over anonymous uploads. Items can hold many files; the script picks the largest web image, originals first.

### `nasa`: NASA Image and Video Library

- Request: `GET /search?q=&media_type=image`. The record's `links` carry the canonical original with its width and height. Interval 0.3 s.
- Licence signal: NASA media is generally not subject to copyright in the United States. A record credited to a party that is not NASA (`photographer` or `secondary_creator` without "NASA") is rejected, because that party's terms apply.
- Never use NASA insignia or logos, and never suggest that NASA endorses the client.

## Etiquette that applies everywhere

- Identify yourself: `OPEN_IMAGE_CONTACT=team@example.org` adds the contact to the User-Agent.
- Small searches: `--limit` is at most 20 per source; the script asks for about three times that and filters. Search again with better words rather than paging deep.
- No bulk harvesting, no mirroring, no parallel workers against one host. Each service's own terms of use apply on top of the image licence.
- The outgoing query and the record ids are sent to these services. Do not put unpublished names, client details or anything confidential into a query.
- Download only what you will use, into the artifact that uses it; do not build a shared local pool of pictures (a small cached set ends up on every page).
