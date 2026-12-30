# RummaGEO (GEO Gene Set Enrichment Search)

## Base URL
```
https://rummageo.com/
```

## Auth
No auth required.

## Key Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/graphql` | POST | GraphQL endpoint; enrichment also needs a background UUID obtained through the schema |

## Example Call
```bash
curl -X POST "https://rummageo.com/graphql" \
  -H "Content-Type: application/json" \
  -d '{"query": "{ __schema { queryType { name } } }"}'   # inspect the schema first; field names change
```

## Response Format
JSON. Ranked list of matching GEO signatures with overlap stats, p-values, source study links.

## Note
POST GraphQL endpoint: use `curl` or another client that sends a JSON body, not a GET-only fetch tool.

## Rate Limits
No published limits. Designed for interactive/programmatic use.
