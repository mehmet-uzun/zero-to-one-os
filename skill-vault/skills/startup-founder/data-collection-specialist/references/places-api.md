# Map and business listings: official Places API

Lists of businesses from a map platform (shops in a district, branches of a chain, clinics in a city) come from the platform's official API, never from scraping the map site. Bulk scraping of map platforms breaks their terms; the official route is the Places API (New), Text Search endpoint. This reference covers cost control, coverage, storage limits and data minimization for that route.

Prices and free quotas below were read from the public pricing page and change over time. Verify before every budget estimate: developers.google.com/maps/billing-and-pricing/pricing

## Key handling

- The key lives only in an environment variable (`GOOGLE_PLACES_KEY` in the examples) or a file with mode 600. Never in code, a URL query string or logs, and never as a literal or expanded value on a command line (process lists show it); pass it from a file or a process substitution as in the canary.
- Restrict the key: API restriction to the Places API (New) only; application restriction (server IP addresses) for server-side use.
- Set a daily quota cap per method in the cloud console and a billing budget alert. A budget alert only notifies; the quota cap is what stops spend.

## Field mask sets the price

Every request must send `X-Goog-FieldMask`; without it the call fails. The request is billed at the highest SKU that any field in the mask triggers. Never use `*`.

| Fields in the mask | SKU (Text Search) | Free per month | Then, 0-100k band |
|---|---|---|---|
| `places.id`, `places.name`, `nextPageToken` | Essentials (IDs only) | see pricing page | see pricing page |
| `places.displayName`, `places.formattedAddress`, `places.types`, `places.primaryType`, `places.businessStatus`, `places.location`, `places.googleMapsUri`, `places.photos` (references only; photo media is billed separately) | Pro | 5,000 | 32 USD per 1,000 |
| `places.nationalPhoneNumber`, `places.internationalPhoneNumber`, `places.websiteUri`, `places.rating`, `places.userRatingCount`, `places.regularOpeningHours` | Enterprise | 1,000 | 35 USD per 1,000 |
| `places.reviews`, `places.reviewSummary`, `places.editorialSummary` and other Atmosphere fields (dine-in, delivery, serves-*) | Enterprise + Atmosphere | see pricing page | see pricing page |

Rules:
- Default mask is Pro: id, name, address, type, status. One phone or website field moves every request, including every page, to Enterprise.
- Two-pass pattern when contact fields are needed: run the list on Pro, shortlist, then fetch Enterprise fields only for the shortlist by place ID (Place Details, also billed per call).
- Reviews and photos are never requested (cost and data minimization).
- Budget = cells x pages x SKU price. Estimate before the canary, state the SKU, and confirm before the full run.

## Pagination and grid

- One request returns at most 20 places (`pageSize`, older docs: `maxResultCount`). Add `nextPageToken` to the field mask to receive it, then repeat the identical request with `pageToken`. A query stops at 60 results in total (3 pages).
- A query that hits 60 is truncated, not complete. In dense areas, split the area: `locationRestriction` with a `rectangle` (`low` and `high` corners), then split any cell that returns 60 into four sub-rectangles and re-query, up to a fixed depth. Text Search accepts only a rectangle as a restriction; a circle works only as `locationBias`.
- Checkpoint per cell (cell bounds, page, done flag) so a run resumes without paying for finished cells.
- Space requests and back off on 429 and 5xx.

## Canary

```bash
curl -sS -X POST 'https://places.googleapis.com/v1/places:searchText' \
  -H 'Content-Type: application/json' \
  -H @<(printf 'X-Goog-Api-Key: %s\n' "${GOOGLE_PLACES_KEY:?set GOOGLE_PLACES_KEY}") \
  -H 'X-Goog-FieldMask: places.id,places.displayName,places.formattedAddress,places.types,places.businessStatus,nextPageToken' \
  -d '{"textQuery": "bakery in <city>", "pageSize": 5}' \
  | jq 'if .error then .error else {n: ((.places // []) | length), ids: ([.places[]?.id | select(. != null)] | length), next: (.nextPageToken != null)} end'
```

Sentinel: `n` equals `ids` and both are above 0. An error object (printed as-is, with `status` and `message`) or `n: 0` on a query that should match means stop and fix the key, mask or query before any full run.

## Deduplication and grouping

- Deduplicate on `places.id`. Grid cells and different queries overlap; the place ID is the only stable key.
- Group chain branches with a brand key: normalized name (lowercase, strip diacritics, punctuation, legal suffixes and branch qualifiers such as a district after a dash) plus the registrable domain of `websiteUri` (no `www`, no path). Domain match beats name match; a group formed on the name alone is low confidence.
- Keep one row per branch and a `brand_key` column; decide chain versus independent on the group, not the row.

## Storage and display terms

- Only the place ID may be stored indefinitely. Other returned content is kept only as long as the current service terms allow, at most 30 days; some content may not be cached at all. Refresh by place ID when needed instead of keeping a copy.
- Data kept long term (a lead list, a CRM record) comes from the business's own website and other sources you are allowed to keep, with the place ID as the join key.
- Wherever Places content is displayed, show the Google Maps attribution and any third-party attributions returned in the response.
- No resale, publication or building a standalone listings database from the API output.

## Data minimization

- Collect only fields the job needs; the field mask is the minimization control.
- No reviews, review text or reviewer names.
- Phone numbers: a fixed business line is a business contact. A mobile number of a sole trader or individual professional is personal data (GDPR, KVKK and similar laws): flag it (`phone_personal=true`), record source and date, and apply the lawful-basis and retention rules before any outreach.
- Outreach lists built from this data follow the prospect research recipe's compliance reference.
