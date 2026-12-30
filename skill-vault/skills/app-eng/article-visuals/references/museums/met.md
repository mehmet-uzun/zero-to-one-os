# The Met (Metropolitan Museum of Art): open access recipe

Status: verified live (search and full-resolution image both returned real data).

| Item | Value |
|---|---|
| Base URL | `https://collectionapi.metmuseum.org/public/collection/v1/` |
| Key | none |
| Rate limit | 80 requests per second (documented); add a small delay for bulk work |
| License | CC0 for objects with `isPublicDomain: true` (metadata and images) |
| Docs | `https://metmuseum.github.io/` |

## Endpoints

| Endpoint | Purpose |
|---|---|
| `GET /search?q=<term>&hasImages=true&isPublicDomain=true` | `{total, objectIDs[]}`; `objectIDs` is null when nothing matches |
| `GET /objects/{objectID}` | Full record: `title`, `artistDisplayName`, `objectDate`, `isPublicDomain`, `primaryImage`, `primaryImageSmall`, `additionalImages`, `objectURL` |
| `GET /departments` | Department ids for scoping |

Other search parameters: `isHighlight`, `title`, `tags`, `departmentId`, `isOnView`, `artistOrCulture`, `medium`, `geoLocation`, `dateBegin` with `dateEnd` (always together).

## Recipe

1. Search with `hasImages=true&isPublicDomain=true`.
2. Fetch each candidate object; require `isPublicDomain === true` again (objects can be re-flagged after indexing) and a non-empty `primaryImage`.
3. Use `primaryImageSmall` (web-large JPEG) for web, `primaryImage` (original, can exceed 8 MB) for print.

Example: `.../search?q=sunflowers&hasImages=true&isPublicDomain=true` returned 40 results; object `436535` (a 19th-century landscape painting) has `primaryImage` `https://images.metmuseum.org/CRDImages/ep/original/DP-42549-001.jpg` (HTTP 200, image/jpeg, about 8.3 MB).

## Gotchas

- Not every object is CC0; only `isPublicDomain: true`. Objects with `false` still return metadata, but the image is not open for reuse.
- `primaryImage` can be an empty string for public-domain objects that were never photographed.
- No resize API: two fixed renditions (`original`, `web-large`) plus `additionalImages`; resize after download if needed.
- The bulk `/objects` listing returns every id for a filter, not only public-domain ones; pre-filter with `/search` instead.
- The image CDN sends `access-control-allow-origin: *`.
- `rightsAndReproduction` is often blank on legitimate public-domain records; `isPublicDomain` is the authoritative signal.
- Credit (good practice): "Image courtesy of The Metropolitan Museum of Art", link to `objectURL`.
