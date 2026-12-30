# Traps seen in production MCP servers

Patterns from servers that run against real users. They extend [arac-tasarimi.md](arac-tasarimi.md) (descriptions, schemas, annotations, errors) and [sonuc-paketleme.md](sonuc-paketleme.md) (token budgets); nothing here repeats those. Rewrite each pattern for your own stack; do not copy source code.

## 1. Decide what is agent-facing before you build it

For every new or changed capability record one class and a reason in the change description. A feature is not done because the UI works.

| Class | Meaning | Action |
|---|---|---|
| MCP-ready | An agent can discover, inspect or progress it safely | Add the smallest tool, resource or prompt in the same change |
| CLI-guided | Needs local files, repository edits, binary transfer or third-party credentials | MCP supplies state, exact ids and a structured next action; the CLI or SDK does the local part |
| Frontend-only | Presentation, navigation, billing, visual exploration | Keep out; the underlying state still gets a read path |
| Out of scope | Destructive or unreviewed operations | Absent until explicitly designed and authorized |

Textual state is the baseline: a visual-only feature still exposes its inspectable data.

## 2. Registration and visibility

- Register tools per request from the caller's granted scopes: a tool the token cannot use is never listed, so the model cannot waste calls on it. Build a fresh server instance per request in stateless HTTP mode and connect the transport to it.
- Tools whose required backing service is missing drop out of the catalog instead of failing at call time.
- Tools and resources an administrator can switch on or off, retitle or redescribe per deployment help teams that use other words for the same entity (an alias in the title is a cue for the model). Never let the override remove the safety text.
- Large closed lists (icon names, country codes, enum with hundreds of values) are served as a resource the model reads on demand, not inlined into every tool schema that `tools/list` ships.
- Append deployment-specific guidance (house style, terminology) to the server `instructions` string; keep format rules there too (for example "document bodies must not start with a top-level heading, the title is a separate field").
- Truly app-only helper tools (called by a widget, not the model) are marked with UI visibility `app` and hidden from the model list.

## 3. Input handling

- Optional identifier and query fields: treat `""` as absent. Clients often send an empty string for a field the caller meant to omit. Do not apply this to content fields where `""` is a valid value (clearing a description).
- Distinguish `null` from omitted when the domain needs it: `null` means "none/unassigned" (filter for unassigned), a missing parameter means "ignore this filter". Say so in the parameter description.
- One `fetch`-style read tool is better than five near-identical getters: `resource` enum (only the types the token may read) plus `id` that accepts either an id or a full URL (take the `?id=` value or the last non-empty path segment). Add an alias such as `current_user` for the caller.
- Accept the user-visible identifier (display id, slug) as well as the numeric id when users paste those.

## 4. Writes that cannot be trusted to "succeed"

- No-op write is an error. Compare a revision counter before and after the save; if unchanged, return `isError` with "no changes: provide at least one field that differs". A success the caller reads as "done" when nothing happened is worse than an error.
- Lossy round trip: if the content format (markdown) cannot represent everything the stored document holds (comments, highlights, table widths), offer an edit mode that replaces only a matched substring (`editMode: "patch"`, `findText`, first occurrence) next to `replace`, `append`, `prepend`, and state in the description to prefer `patch` for existing content. After a patch return the resulting content so the caller can verify what was applied; other modes need only a short confirmation.
- Deletion is soft: move to trash or archive with an optional reason, and ship a `restore` tool (optionally into a different parent). Prefer this to hard delete tools; see also section 7.
- Run the same authorization the product UI runs (policy check per object), and run it as the caller, not as a service account (section 6).

## 5. Transport hygiene (remote stateless)

- 401 responses carry a `WWW-Authenticate` challenge pointing at the protected-resource metadata document and the scopes to request, so clients can bootstrap authorization.
- `GET` and `DELETE` on the MCP route answer 405 with `Allow: POST`; unknown paths (legacy SSE endpoints) answer 404 with a hint that requests go to `/mcp`. Do not fall through to the application shell.
- Protocol failures are answered by the SDK transport; anything that escapes is unexpected: log it server-side with request context and return a generic JSON-RPC internal error, never exception text, provider bodies, tokens or stack traces. Client-side 4xx noise is a warning, not an error report.
- Rate-limit the route per caller.

## 6. Permissions, detail level and response shape

- Tools run with the calling user's own permissions (the same visible-to-user scoping the product uses). A tool must not widen access.
- If a tool declares no annotations, the registry assumes the worst: `destructiveHint: true`, `readOnlyHint: false`, `idempotentHint: false`. Make omission fail a test so each tool states them.
- Search tools take `level_of_detail: reduced | full`. `reduced` returns a fixed allowlist of fields (id, title, type, status, dates, author, assignee); `full` returns everything. Strip hypermedia link blocks, action links and rendered HTML from output; return plain fields.
- Put the page size and how to get the next page in the tool description ("at most 40 results; call again with page 2 or higher").
- Offer a deployment switch for the response form: both text and structured (most compatible), structured only, text only. Duplicated text and structured copies double the tokens when a client reads both.
- Resolve ids to names inside the tool when a custom label would otherwise show as `customField7`; say in the description that names must be resolved before showing them.

## 7. Catalog discipline for an agent API

- Define each tool once as a typed contract (strict input and output models, unknown fields rejected, bounded strings and collections), register it with accurate `read_only`, `idempotent`, `open_world` and a cost class, and have the catalog validate the output before publishing it.
- Cost class per tool: `free`, `compute`, `llm`, `gpu`. It lets the host or the user see what a call spends. Put it in tool metadata, not only prose.
- Project, tenant or workspace is a parameter of each request (`project_id`), never hidden session state; membership is checked on every call.
- Emit one payload in two forms: `structuredContent` and the same object as compact JSON text, so text-only clients lose nothing. Identifiers, cost estimates, row data and job receipts are fields of the contract, never only prose. Add native `resource_link` content for entities the agent should read next, deduplicated.
- Asynchronous work returns one receipt shape: `{kind, id, status, resource_uri}` plus a `get_job(kind, id)` tool and a readable resource for the job. A tool that starts work without a way to poll it is incomplete.
- MCP carries JSON state, not local bytes. Uploads, exports and repository edits return the exact ids and arguments for a CLI command; the CLI moves the bytes and the workflow resumes at the resulting resource.
- Reject destructive tool names and destructive metadata in the catalog unit test (`delete_*`, `remove_*`, `cancel_*`); an explicit exception list is a deliberate decision.
- Unexpected errors become a safe `internal_error`; expected ones are `{error: {code, message, retryable, fields}}` with `isError: true`.
- Secrets, tokens, cookies, presigned URLs and private keys never appear in tool or resource output; serialize resources through one bounded, redacting function.
- Prompts coordinate public tools and name human approval checkpoints; a prompt never hides a state change, and a tool is never added only to support one prompt sentence.
- Minimum proof per change: schema and annotation test, happy path, tenant isolation, expected errors, JSON text equals `structuredContent`, resource and job reads, auth and origin behavior.

## 8. Many tools, one catalog, several surfaces

When the same capabilities are offered over MCP and, say, a voice or in-app agent through function calling:
- Define a tool once: `{name, kind: query|action, title, description, inputSchema, requires, run}`; `run` returns `{summary, data}`: one human sentence plus a structured object (and optional images). Adapters turn that into MCP content plus `structuredContent`, or into function-calling records.
- `requires` lists services; missing services hide the tool. Interceptors `(call, next)` wrap every call for logging, quotas or rejection. Composite tools call other tools through the same catalog so replacements and interceptors apply.
- A per-surface table switches tools on or off. An override naming an unknown tool or surface throws, so a typo cannot silently do nothing. Leave out of a surface what its host already does (assistants search places and report weather themselves), what answers with images to a text-only surface, or what repeats an existing action.
- If you validate with your own JSON Schema subset, reject unsupported keywords when the tool is defined so a schema never promises checks that are not made.
- Error classes safe to show a model or person: `invalid_arguments`, `unavailable`, `unsupported`, `malformed`, `retry_later` (with `retryAfterSeconds`); everything else is reported without details.

## 9. Search plus execute done properly

For catalogs of dozens of tools expose two root tools, `search` and `execute` (plus a `schema` helper when the domain has one).
- `search({query})` ranks tools with BM25 over name (weight 3), keywords (2), description (2), argument names and descriptions (1), instructions (1). Tokenize by splitting camelCase and non-alphanumerics, lowercase. An exact normalized name match ranks first, then summed field weight, then BM25, then name. A query with no match returns the list of available names plus a hint; an empty query returns everything.
- `search({names:[...]})` returns the full detail for selected tools in one batched call: description, instructions and a compact type string for input and output (more compact than JSON Schema). Never accept `query` and `names` together.
- `execute({name, input})` runs one tool. Root tool names are not valid inner names.
- Errors carry `{code, recoverable, next: {tool, input}}`: unknown tool returns `next: search({query: name})`; a validation failure returns `next: search({names: [tool]})` so the model reloads the schema; retry then makes sense.
- Deletes are off at server level by default (`allowDeletes=false`) and reject `action: delete` before the handler runs. A non-read-only call needs an approval hook; the hook result `APPROVAL_REQUIRED` is recoverable.
- Root tools are annotated from `readOnly`: `readOnlyHint` true for search, `destructiveHint` true for execute (it can write), `openWorldHint` if the inner tools reach outside.

For an own OAuth authorization server, see [oauth-sunucu-notlari.md](oauth-sunucu-notlari.md).
