# Cleveland Museum of Art: open access recipe

Status: verified live (CC0 records and a real JPEG).

| Item | Value |
|---|---|
| Base URL | `https://openaccess-api.clevelandart.org/api/artworks/` |
| Key | none |
| Rate limit | not documented; throttle bulk work |
| License | CC0 where `share_license_status == "CC0"` |
| Docs | `https://openaccess-api.clevelandart.org/`; weekly JSON/CSV dump on GitHub (`ClevelandMuseumArt/openaccess`) |

## Parameters

| Parameter | Meaning |
|---|---|
| `cc0=1` | only CC0 works |
| `has_image=1` | only works with a web image |
| `q=<term>` | free-text search |
| `limit`, `skip` | page size and offset |
| `copyrighted` | the opposite filter; do not use for open images |

## Recipe

1. `GET /api/artworks/?q=<term>&cc0=1&has_image=1&limit=10`.
2. Per result read `images.web.url` (900 px JPEG), `images.print.url` (3400 px JPEG) or `images.full.url` (archival TIFF); each has `width`, `height`, `filesize`. `alternate_images` holds extra views.
3. Confirm `share_license_status == "CC0"` on the chosen record (`GET /api/artworks/{id}`).

Example: `.../api/artworks/?cc0=1&has_image=1&limit=3` returned CC0 records such as id `94979` with `https://openaccess-cdn.clevelandart.org/1915.534/1915.534_web.jpg` (image/jpeg, 396 KB).

## Gotchas

- Not every record has all three tiers; read the JSON fields instead of guessing file names.
- No IIIF; sizes are the three fixed tiers.
- The image CDN (`openaccess-cdn.clevelandart.org`) is a different host from the API.
- Optional citation fields: artist, title, date, medium, dimensions, credit line, accession number, URL.
