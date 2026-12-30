# Rijksmuseum: open access recipe

Status: verified live (search, linked-data chain and full-resolution IIIF image).

| Item | Value |
|---|---|
| Search | `https://data.rijksmuseum.nl/search/collection` (Linked Art) |
| Resolver | `https://id.rijksmuseum.nl/{id}` (JSON-LD) |
| Images | IIIF at `https://iiif.micr.io/{imageId}/{region}/{size}/{rotation}/{quality}.{format}` |
| Key | none for the current API (the older key-based collection API is deprecated) |
| License | mostly CC0 or Public Domain Mark; some items CC BY 4.0 (attribution required); check per object |

## Recipe (three sequential GETs after the search)

1. `GET /search/collection?type=painting&imageAvailable=true` (other parameters: `creator`, `creationDate` with wildcards, `description`, `material`, `technique`, `title`, `objectNumber`, `aboutActor`; repeat a parameter to OR values). Results are `orderedItems[]` with object ids; follow `next.id` verbatim for the next page (page size up to 100).
2. `GET https://id.rijksmuseum.nl/{objectId}`: find `shows[]`, the VisualItem id.
3. `GET https://id.rijksmuseum.nl/{visualItemId}`: check `subject_to[].classified_as[].id` for a `creativecommons.org/publicdomain/...` URI; read `digitally_shown_by[]`, the DigitalObject id.
4. `GET https://id.rijksmuseum.nl/{digitalObjectId}`: `access_point[0].id` is a ready IIIF URL of the form `https://iiif.micr.io/<imageId>/full/max/0/default.jpg`.

IIIF sizes: `max` (native), `!2000,2000` (fit in a box), `800,` (width 800). Example image: `https://iiif.micr.io/YAxov/full/max/0/default.jpg` (3720 x 2696, CORS open, one-year cache).

## Gotchas

- No license filter in the search; verify rights per object at the VisualItem step.
- Do not use the deprecated `rijksmuseum.nl/api/en/collection` endpoint.
- Do not hand-build `pageToken`; follow `next.id`.
- Library and archive records are not in this search.
- The IIIF host is a separate service; do not assume the same rate policy.
- Credit "Rijksmuseum" is requested; required for CC BY items.
