# Tool design: write tools the model uses correctly

Tool schemas and descriptions are prompt engineering. They land in the model's context and decide whether it picks the right tool with the right arguments. Most integration bugs trace back to vague descriptions or loose schemas.

## Descriptions

The description is the contract. It is the only thing read before the model decides to call the tool. Write a one-line manpage entry plus disambiguating hints.

Good:
```
search_issues: Search issues by keyword across title and body. Returns up to `limit`
results ranked by recency. Does NOT search comments or PRs; use search_comments /
search_prs for those.
```
It says what the tool does, what it returns, and what it does not do.

Bad: `search_issues: Searches for issues.` The model will call it for anything search-shaped.

Disambiguate siblings: each of two similar tools names when to use the other.
```
get_user: Fetch a user by id. If you only have an email, use find_user_by_email.
find_user_by_email: Look up a user by email. Returns null if not found.
```

Description rules (in priority order):
1. Prerequisites are stated on the first tool of a tool family (package, API key, account).
2. Mutually exclusive inputs are numbered: `**Required: provide ONE input type** - (1) region list, (2) motif, (3) gene list`; each parameter starts with `**Option N**`.
3. Abbreviations and domain terms are expanded on first use ("H5AD (HDF5-based AnnData)").
4. Parameter choices explain the trade-off and the recommended default: `'05' = permissive, more hits; '20' = strict, fewer, higher confidence. Default '05' suits most analyses.`
5. Filter parameters list the syntax, operators, 5-10 common fields and 2-3 examples.
6. Size warnings for downloads or large returns ("files can be GBs; check size in metadata first"); note when the tool returns a link or job id instead of data.
7. Examples show realistic input.
8. No instructions to the model ("always", "you must call Y first"): that reads as prompt injection to reviewers. Hints about sequencing belong in the server `instructions` field.

Readability test: give only the description to a reader who has no other docs. Within 30 seconds they must know what the tool does, what to provide, how to choose parameters, and what to install first. Fix whatever they cannot answer.

Description shape: `[Action verb] to [purpose]. [Prerequisites, first tool of a family only]. [Key data]. [Required inputs if exclusive]. [Limitations]. Use for: [3-5 concrete cases].`

## Parameter schemas

Tight schemas prevent bad calls: every constraint in the schema is one less runtime failure.

| Instead of | Use |
|---|---|
| `z.string()` for an id | `z.string().regex(/^usr_[a-z0-9]{12}$/)` |
| `z.number()` for a limit | `z.number().int().min(1).max(100).default(20)` |
| `z.string()` for a choice | `z.enum(["open", "closed", "all"])` |
| optional with no hint | `.optional().describe("Defaults to the caller's workspace")` |

Describe every parameter; the text is part of the schema the model sees.
```typescript
{
  query: z.string().describe("Keywords to search for. Supports quoted phrases."),
  status: z.enum(["open", "closed", "all"]).default("open")
    .describe("Filter by status. Use 'all' to include closed items."),
  limit: z.number().int().min(1).max(50).default(10).describe("Max results. Hard cap at 50."),
}
```
Python equivalent: Pydantic `Field(..., description=..., ge=1, le=50)`; reject unknown fields (`.strict()` in Zod, `extra="forbid"` in Pydantic).

Validate against the JSON Schema before the handler runs and inject defaults there, so handlers receive clean input.

## Return shapes

The model reads `content[].text`. Make it parseable.

Do:
- Return JSON for structured data (`JSON.stringify(result, null, 2)`), and also `structuredContent`.
- Return short confirmations for mutations (`"Created issue #123"`) plus the structured ids.
- Include ids needed for follow-up calls.
- Truncate huge payloads and say so (`"Showing 10 of 847 results. Refine the query."`).
- Offer `response_format: "markdown" | "json"` on tools whose output people also read; markdown shows names with ids in parentheses and human-readable timestamps, JSON keeps all fields.

Do not:
- Return raw HTML or megabytes of unfiltered API output.
- Return bare success after a create (`"ok"`): the caller cannot reference what it made.

### Write tools return identifiers

A write tool returns every id it created or changed, structured: `{"created": [{"id": "iss_1", "type": "issue"}], "updated": [...], "deleted": [...]}`. No state has to be re-read to find out what happened.

## How many tools?

| Tool count | Guidance |
|---|---|
| 1-15 | One tool per action. Sweet spot. |
| 15-30 | Workable. Audit for near-duplicates that could merge. |
| 30+ | Switch to search + execute; optionally promote the top 3-5 to dedicated tools. |

Not a protocol limit, context economics: thirty tools with rich schemas can cost 3-5k tokens every turn.

## Errors

Return tool errors, not exceptions that crash the transport. Say what happened and what to do next.
```typescript
if (!item) {
  return {
    isError: true,
    content: [{ type: "text", text: `Item ${id} not found. Use search_items to find valid ids.` }],
    structuredContent: { code: "not_found", safe_to_retry: true },
  };
}
```
- The hint turns a dead end into a next step.
- `safe_to_retry` tells the caller whether re-running the same call without first reading state is safe (true for a failed read or a rejected validation; false for a write that may have partially applied).
- Do not leak internals (stack traces, paths, upstream bodies); log those server-side.
- Use stable error codes (`not_found`, `invalid_argument`, `rate_limited`, `upstream_unavailable`) defined once in a spec file.

## Annotations

Hints the host uses for UX (confirm dialog for destructive, auto-approve for read-only). Unset annotations make hosts assume the worst case. They are hints, not security: never base access control on them.

| Annotation | Meaning | Host behavior |
|---|---|---|
| `title` | Human-readable name | Shown in permission and tool UIs |
| `readOnlyHint: true` | No side effects | May auto-approve |
| `destructiveHint: true` | Deletes or overwrites | Confirmation dialog |
| `idempotentHint: true` | Safe to retry | May retry on transient error |
| `openWorldHint: true` | Reaches the outside world (web, third-party APIs) | May show a network indicator |

```typescript
server.registerTool("delete_file", {
  title: "Delete file",
  description: "Delete a file under the configured root. Not recoverable.",
  inputSchema: { path: z.string() },
  annotations: { readOnlyHint: false, destructiveHint: true, idempotentHint: false },
}, handler);
```
```python
@mcp.tool(annotations={"title": "Delete file", "destructiveHint": True, "idempotentHint": False})
def delete_file(path: str) -> str: ...
```

Mark every read tool `readOnlyHint: true`. Pair with the read/write split in [yerel-guvenlik.md](yerel-guvenlik.md).

## Structured output

`outputSchema` + `structuredContent` lets clients validate typed output.
```typescript
server.registerTool("get_weather", {
  description: "Get current weather for a city",
  inputSchema: { city: z.string() },
  outputSchema: { temp: z.number(), conditions: z.string() },
}, async ({ city }) => {
  const data = await fetchWeather(city);
  return {
    content: [{ type: "text", text: JSON.stringify(data) }], // text fallback
    structuredContent: data,                                  // typed output
  };
});
```
Always keep the text fallback: not every host reads `structuredContent`.

## Content types beyond text

| Type | Shape | Use for |
|---|---|---|
| `text` | `{type:"text", text}` | Default |
| `image` | `{type:"image", data: base64, mimeType}` | Screenshots, charts, diagrams |
| `audio` | `{type:"audio", data: base64, mimeType}` | Speech, recordings |
| `resource_link` | `{type:"resource_link", uri, name?, description?}` | Pointer; client fetches later |
| `resource` (embedded) | `{type:"resource", resource:{uri, text or blob, mimeType}}` | Small content that is always needed |

Use a link for large payloads or when the client may not need it; embed when it is small and always needed.

## Server instructions and other primitives

- `instructions` (server config string) lands in the model's system prompt. Highest-leverage one-liner for sequencing hints ("Prefer search_items before get_item, ids are not guessable"). Keep it short and factual.
- Resources (host-triggered read-only data), prompts (user-triggered templates), elicitation (server asks the user mid-call), sampling (server asks the host's model for inference). Most servers need only tools.
- Optional features need client support; check capabilities first and keep a fallback.

| Feature | Client must support | Fallback if not |
|---|---|---|
| Logging | nothing | stderr |
| Progress | sends a progress token | skip silently |
| Sampling | `sampling` capability | own model client (optional) |
| Elicitation | `elicitation` capability | return text asking the model to relay the question |
| Roots | `roots` capability | config env var |

Elicitation rules: flat object schemas only, primitives only (string, number, integer, boolean, enum), three outcomes (`accept`, `decline`, `cancel`), and never request passwords, API keys or tokens through it. If a client lacks the capability the SDK throws: check first, and return a text fallback.

## Auth notes

| Tier | When | Notes |
|---|---|---|
| 1. None or static API key from an environment variable | Local servers, simple remote | Fail fast at startup when the key is missing. |
| 2. OAuth 2.x with client-metadata documents (client id is an HTTPS URL) | Remote servers, current spec preference | Serve authorization-server metadata and protected-resource metadata; validate bearer tokens on every request. |
| 3. OAuth 2.x with dynamic client registration | Backward compatibility with hosts that predate tier 2 | Needs a registration endpoint and client records. |

- Validate token audience (RFC 8707): a token minted for another server is rejected even with a valid signature. Never pass a received token through to an upstream service; exchange it or use the server's own credentials.
- Token storage: remote stateless: nowhere (host sends a bearer each request); remote stateful: session store; local: OS keychain, never plaintext on disk.
- Local stdio servers can do OAuth with a localhost redirect, but it is fragile (headless, per-user, no central refresh). If OAuth is required, lean remote.
- Use the SDK's auth helpers (router, bearer middleware, proxy provider) before hand-rolling.
- Confirm which auth types a given host supports before choosing; support differs by host and changes (see [versions.md](versions.md)).

## Optional: public directory review criteria

Only when submitting to a public connector directory (criteria vary by directory and change; confirm in its current review guide):
- Every tool has `title`, `readOnlyHint`, `destructiveHint` annotations.
- Tool names at most 64 characters.
- Read and write operations are separate tools; a tool accepting both GET-like and POST/DELETE-like behavior is rejected even if the description documents it.
- Descriptions do not instruct the model how to behave or promote products.
- Tools that take free-form API endpoints or parameters reference the target API's documentation in the description.
- Authentication is OAuth or none; static pasted bearer tokens usually block listing.
