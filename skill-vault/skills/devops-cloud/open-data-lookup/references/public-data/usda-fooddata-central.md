# USDA FoodData Central

Authoritative US nutrient values: Foundation Foods (analytically measured reference values), SR Legacy (the historical standard reference), Survey/FNDDS (foods as reported in dietary surveys) and Branded (label-declared commercial products). 70+ nutrients per record.

## Base URL
```
https://api.nal.usda.gov/fdc/v1
```

## Auth
`api_key` query parameter. `DEMO_KEY` works for occasional lookups but is a shared, rate-limited key; a personal key (free signup at https://fdc.nal.usda.gov/api-guide.html) is needed beyond that. Read it from `FDC_API_KEY` only; a fetched URL carries the key, so record provenance URLs with `api_key=REDACTED`.

## Key endpoints

| Need | Request |
|---|---|
| Keyword search | `GET /foods/search?query=raw+banana&dataType=Foundation&pageSize=3&pageNumber=1` (`dataType`: `Foundation`, `SR Legacy`, `Survey (FNDDS)`, `Branded`; `pageSize` up to 200) |
| Full nutrient profile | `GET /food/{fdcId}` |
| Paged list | `GET /foods/list?dataType=...&pageSize=...` |

```bash
curl -s --get "https://api.nal.usda.gov/fdc/v1/foods/search" \
  --data-urlencode 'query=raw banana' --data-urlencode 'dataType=Foundation' \
  --data-urlencode 'pageSize=3' --data-urlencode "api_key=${FDC_API_KEY:-DEMO_KEY}"
```
`totalHits` and the page count tell you how much more exists.

## Which source when

| Need | Use |
|---|---|
| Nutrient values for a generic or reference food (clinical calculation, research) | this API, `Foundation` or `SR Legacy` |
| A branded product's declared label values | this API `Branded` or [Open Food Facts](open-food-facts.md); cross-check when precision matters |
| Structured allergens, additives, Nutri-Score, NOVA, barcode lookup, "products containing X" | Open Food Facts (here `ingredients` is a plain string and there is no barcode lookup) |
| Non-US branded products | Open Food Facts; Branded coverage here skews US |

## Failure modes

- Never use an `fdcId` from memory: IDs can be reassigned or retired, and a documentation example once drifted to a different food. Take the ID from a search made in the same session.
- Return data only. Do not turn nutrient values into diet or health advice.
- A transient HTML error page: retry once before reporting the API as down.
- Shapes above come from the source tool contracts and were not re-run in this build.
