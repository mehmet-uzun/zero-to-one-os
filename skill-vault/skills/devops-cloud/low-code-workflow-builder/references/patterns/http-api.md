# HTTP API integration pattern

Skeleton: `Trigger -> HTTP Request -> [Transform] -> [Action] -> [Error handler]`.

## HTTP Request node

- Method, URL, query, headers, body are separate toggles (`sendQuery`, `sendHeaders`, `sendBody`). Body fields appear only when `sendBody` is true and the method allows one.
- Use environment-driven base URLs for dev and prod instead of hardcoding (`{{$env.API_BASE_URL}}/users` where env access is allowed).
- Authentication goes through credentials: choose the service's dedicated credential type first (`predefinedCredentialType`), a generic header/bearer/basic/OAuth2 credential second. Never type tokens in header parameters.
- For binary downloads set the response format to file and name the output property.
- Test the API outside n8n first (curl) to learn the response shape, auth and limits.

## Authentication choices

| Need | Credential |
|---|---|
| public API | none |
| bearer token or API key in a header | header auth (or a templated custom auth where available) |
| key in query | query auth |
| username and password | basic auth |
| delegated access | OAuth2 (authorization URL, token URL, client id and secret, scopes; copy the redirect URL from the credential dialog into the provider app) |

## Pagination

- Offset or page: Set (`page=1`) -> HTTP Request -> Code or IF (`has_more`) -> increment -> loop. Prefer the HTTP Request node's built-in pagination options when the API shape fits.
- Cursor: read `next_cursor` from the response, loop until absent.
- Link header: enable full response, parse `rel="next"`.
- Always put a hard cap on pages to prevent runaway loops.

## Error handling

- Per node: continue on fail or error output, then an IF on `{{$json.error}}` being empty / status below 400.
- Retry: node-level retry on fail for transient errors; for custom backoff use Wait nodes (for example 5 min, then 15 min) and then alert.
- Fallback API: primary with error output -> secondary.
- Error Trigger workflow for notifications and logging.
- Circuit breaker: count recent failures in a store; stop when above threshold.
- Do not retry non-idempotent writes blindly: a timeout may have succeeded.

## Rate limits

- Split in Batches (small size) + Wait between batches.
- Read `x-ratelimit-remaining` / reset headers (needs full response) and pause when low.
- Exponential backoff: 1, 2, 4 seconds, bounded retries.

## Typical flows

- Fetch and store: Schedule -> HTTP GET -> filter in Code or Filter -> map in Set -> database upsert.
- API to API: Schedule -> GET system A -> IF any -> format -> POST to system B (the write is Tier 2 if irreversible; see `staged-action-queue`).
- Enrichment: query new rows -> call enrichment API per domain in batches -> merge -> update rows.
- Health check: Schedule -> GET /health with timeout and continue on fail -> IF unhealthy -> alert, with a cooldown so alerts do not repeat every run.
- Batch processing: Manual -> GET -> Split in Batches (100) -> POST per batch -> Wait -> loop.

## Request shapes

- GET with query: `sendQuery` plus name/value pairs.
- POST JSON: `sendBody`, content type JSON, fields mapped with expressions. Build the JSON with fields, not by string concatenation.
- PATCH or PUT with ids in the URL: `.../users/{{$json.userId}}`.
- Multipart: form-data body type; do not set Content-Type by hand.

## Response transformation

- Nested data: Code `return response.data.items.map(i => ({json: {id: i.id, name: i.attributes.name}}))`, or Split Out on the array field then Set.
- Combine two API calls: Merge by key or position.
- Arrays of results: Split Out; aggregate back with Aggregate.

## Performance

- Parallelism comes from items, not nodes: one HTTP Request node makes one call per input item. Batch and cap.
- Cache stable lookups in a store; use conditional requests (`If-Modified-Since`, 304) when supported.
- Use the API's batch endpoint when it has one.

## Checklist

- [ ] API tested with curl; response shape known
- [ ] Credentials system used; HTTPS only
- [ ] Pagination capped; rate limit respected
- [ ] Error path, retries, alerting
- [ ] Batching for large sets; early exit on no data
