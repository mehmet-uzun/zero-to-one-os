# API reference and integration handoff

An undocumented status code, an ambiguous field or a missing example becomes a support question. Document the API that actually runs, not the one the spec or the ticket describes.

## 1. Discover the real surface

- Route definitions, controllers or handlers; the middleware chain (auth, validation, parsing) that shapes every request.
- Response conventions: JSON envelope, error structure, pagination.
- Existing spec (OpenAPI, GraphQL schema, protobuf) and existing rendered docs.
- Integration tests: they show real requests, responses and error cases.

Compare three lists: routes in code, entries in the spec or docs, endpoints exercised by integration tests. An item in code but not in docs is undocumented; an item in docs but not in code is stale; an item without tests is a verification gap to mention.

If a spec exists and drives a rendered reference, the spec is the source: fix it there and regenerate (see SKILL.md step 4). Authoring or redesigning the spec itself belongs to the backend API methods; this file covers documenting what exists.

## 2. Per endpoint

**Header**
- HTTP method and full path including base path and version prefix.
- One-sentence summary; expand only when behavior is non-obvious.
- Authentication: public, authenticated, specific role or scope.
- Rate limit tier when limits vary by endpoint.

**Request**
- Path parameters: name, type, constraints, example.
- Query parameters: name, type, required or optional, default, allowed values.
- Headers beyond the standard ones.
- Body: full schema with descriptions, required fields marked, nested objects and arrays described, validation rules (min/max length, pattern, enum), a complete example payload.
- Distinguish nullable from optional.

**Responses**, one block per status code the endpoint can return:
- 200/201 success with the full schema and an example.
- 400 validation error with the exact error detail format.
- 401 unauthenticated, 403 insufficient permission, 404 not found, 409 conflict (duplicate, version mismatch), 429 rate limited, 500 with the error correlation ID format.

**Examples**
- A `curl` command for the most common case, first.
- Language examples only where the project ships an SDK or client library.
- Realistic values, never `"string"` or `"example"`.

**Field descriptions** carry business meaning: "UTC timestamp of the user's last successful sign-in", not "a date".

## 3. Organization

- Group endpoints by resource (Users, Orders), not by implementation file.
- Within a group: List, Get, Create, Update, Delete.
- Start with a quick-reference table of every endpoint:

| Method | Path | Summary | Auth |
|---|---|---|---|
| GET | /v1/orders | List orders | token |

## 4. Cross-cutting sections

- Authentication flow end to end: obtain, use (header format), refresh, revoke, and the exact errors for expired, invalid and insufficient tokens.
- Shared schemas used by several endpoints.
- One consistent error envelope (for example `code`, `message`, `details`).
- Pagination, filtering and sorting conventions with a worked example of walking pages.
- Rate limits: limit, window, and the response headers that report them.
- Webhooks or events: payloads and delivery or retry behavior.
- Base URL per environment.
- Versioning and deprecation: deprecated endpoints keep their entry, marked deprecated, with the replacement, migration steps and the sunset date.

## 5. Rules

- Use the field names from the code, not prettified versions.
- Verify each response schema against the actual serializer or response builder output.
- Validate request and response examples against their schemas; every example is a working request that returns the documented response.
- Test the quickstart from a clean environment: zero to a successful first call.
- Do not document internal-only endpoints unless asked.
- If the project has a spec linter, run it and fix errors and warnings before publishing.

## 6. Function, class and module reference

For libraries, document each exported item:

```markdown
### `functionName(param1, param2, options?)`

<One sentence: what it does.>

| Parameter | Type | Required | Default | Description |
|---|---|---|---|---|
| `param1` | `string` | yes | - | <meaning, constraints> |
| `options.timeout` | `number` | no | `5000` | <unit, effect> |

**Returns:** `Promise<Result>`: <meaning>
**Throws:** `ValidationError` when <condition>; `TimeoutError` when <condition>
**Example:**
<runnable snippet with output>
```

Classes: purpose, constructor parameters, methods (one line each, linked), properties (type, read-only or not). Types: purpose, each field with type and constraints, relationships (extends, implements, references), how instances are built. Configuration: every env var and config key with type, default and required or optional status, plus feature flags and their effect.

## 7. Integration handoff document

Use when backend work is done and frontend (or another consumer team, or their agent) must integrate without asking backend questions. Default location: `docs/handoff/<feature>/api-handoff.md`, or where the user says. On a rerun after feedback, write `api-handoff-v2.md`, `-v3`, and so on.

Simple CRUD shortcut: when the API is straightforward (no complex rules, obvious validation), give only endpoint, method, and example request and response JSON.

```markdown
# API handoff: <feature>

## Business context
<2-4 sentences: the problem, who uses it, why it matters; domain terms the consumer must know.>

## Endpoints
### <METHOD> /path
- Purpose: <one line>
- Auth: <role or permission, or "public">
- Request: <JSON with type, description and constraints per field>
- Response (success): <JSON>
- Response (errors): <status codes and shapes>
- Notes: <edge cases, rate limits, pagination, sorting>

## Data models
<Types the consumer sends or receives: field types, nullability, enums, business meaning; a typed interface example.>

## Enums and constants
| Value | Meaning | Display label |
|---|---|---|

## Validation rules
<Rules the UI should mirror: required fields, min/max, formats, conditional rules.>

## Business logic and edge cases
<Each non-obvious behavior: "one submission per user per day", "soft-deleted items excluded by default".>

## Integration notes
- Recommended flow: <fetch list, select, submit, poll status>
- Optimistic UI: <safe or not, and why>
- Caching: <headers, invalidation triggers>
- Real-time: <events or polling interval>

## Test scenarios
1. Happy path
2. Validation error: <trigger and expected response>
3. Not found: <when 404>
4. Permission denied: <when 403>

## Open questions
<Unresolved items; omit the section when there are none.>
```

Handoff rules: precise types, constraints and example payloads instead of prose; surface every non-obvious behavior and backend assumption; no backend internals (file paths, class names, internal services) unless the consumer needs them; anything incomplete is marked TBD explicitly.
