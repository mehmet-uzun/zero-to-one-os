# Open Food Facts

Crowdsourced global product database (3M+ products): barcode lookup, ingredients, allergens, additives, Nutri-Score, NOVA processing group. Broader international branded coverage than [USDA FoodData Central](usda-fooddata-central.md), but not centrally curated.

## Base URL
```
https://world.openfoodfacts.org
```

## Auth
None. Send an identifying `User-Agent` (app name and contact), which the project asks of API users.

## Key endpoints

| Need | Request |
|---|---|
| Barcode (EAN-13 or UPC) to full record | `GET /api/v0/product/3017620422003.json` |
| Free-text product or brand search | `GET /cgi/search.pl?search_terms=nutella&search_simple=1&action=process&json=1&page_size=10` |
| Faceted search on controlled tags (AND across fields) | `GET /api/v2/search?allergens_tags=en:peanuts&fields=code,product_name,allergens_tags&page_size=10` |

Facet fields: `additives_tags`, `allergens_tags`, `categories_tags_en`, `brands_tags`, `nutrition_grades_tags`, `labels_tags`, `countries_tags`. Use the faceted request for "products containing or free of X"; free-text search cannot do that reliably. Source example: the peanut-allergen facet returned tens of thousands of products, and barcode `3017620422003` returned a hazelnut-spread record with additive tags `en:e322` and `en:e322i` (lecithins).

## Failure modes

- Tag values are a controlled vocabulary (`en:peanuts`, `en:e322`), not free text. Take exact strings from `*_tags` fields of a prior response; do not guess them.
- Data is contributed by users: missing nutrients, a missing Nutri-Score or an odd ingredient list can mean an incomplete record, not a malfunction. Do not present a record as exhaustive.
- An HTML "temporarily unavailable" body with a success status is a transient failure: retry once.
- Return data only. Whether an additive or allergen is safe is a toxicology or clinical question, not answered here.
- Shapes above come from the source tool contracts and were not re-run in this build.
