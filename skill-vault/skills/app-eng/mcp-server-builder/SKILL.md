---
name: mcp-server-builder
description: "Design or write an MCP server: wrap an API as tools, tool schema and descriptions, annotations, stdio vs streamable HTTP, local bundle packaging. MCP sunucusu yaz, tasarla, paketle; API'yi araç olarak aç. Bağlamak, widget, eval ya da arıza için değil."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# MCP server builder

Single entry point for designing and writing a Model Context Protocol server. The first job is discovery, not code: the wrong deployment shape or tool carving causes rewrites later.

## When to use
- Wrapping a REST/GraphQL API, a database, a CLI or local files as MCP tools.
- Choosing transport (stdio vs streamable HTTP), tool granularity, annotations, schemas, packaging.
- Reviewing the tool surface of a server that already exists (descriptions, schemas, errors, size limits).
- Tools that let an agent edit a stored document, deck or config that a person also edits: [references/belge-duzenleme-araclari.md](references/belge-duzenleme-araclari.md).

## When not to use
- Only connecting or configuring an existing server in a client, or a server that fails to start or connect: use the MCP troubleshooting skill.
- Adding an in-chat widget, form or picker to an existing tool: `mcp-ui-widgets`.
- Measuring server quality with agent-solved tasks: the `mcp-server-eval` workflow.
- Evaluating a skill or an LLM application: not this skill.

## Requirements
- Node.js 18+ (TypeScript SDK) or Python 3.10+ (SDK or FastMCP); an MCP inspector (`npx @modelcontextprotocol/inspector`) for tests.
- Optional: a packaging CLI for local bundles, a tunnel or host for remote testing. No paid service is needed.
- SDK method names and signatures change between releases: pin the SDK version and confirm signatures against current docs (docs-lookup tool or the official MCP documentation) before pasting code. Version-sensitive claims live in [references/versions.md](references/versions.md).

## Steps

### 1. Discovery (one message, five questions)
Do not scaffold before these are answered. If the user's request already answers them, say so and go straight to the recommendation. Batch the questions in one message.

| # | Question | Direction |
|---|---|---|
| 1 | What does it connect to? | Cloud API: remote HTTP. Local process, filesystem, desktop app, hardware, OS state: local (stdio or bundle). Pure logic: either, default remote. |
| 2 | Who will use it? | Me or my team on our machines: stdio is fine. Anyone who installs it: remote HTTP, or a bundle if it must be local. |
| 3 | How many distinct actions? | Up to ~15: one tool per action. Dozens or hundreds: search + execute or hybrid. |
| 4 | Does a call need mid-call input or rich display? | Simple input (confirm, pick, short flat form): elicitation. Rich or visual (charts, searchable lists, live status): widget, see `mcp-ui-widgets`. Neither: plain tool. |
| 5 | Which auth does the upstream service use? | None or API key: simple. OAuth 2.x: remote server with client-metadata-document or dynamic client registration; see the auth notes in [references/arac-tasarimi.md](references/arac-tasarimi.md). Writing your own authorization server: [references/oauth-sunucu-notlari.md](references/oauth-sunucu-notlari.md). |

For each capability the server will expose, also record an agent-facing class with a one-line reason: MCP-ready (add the smallest tool, resource or prompt), CLI-guided (local files, binary transfer or credentials: MCP gives ids and state, a CLI does the local work), frontend-only (still expose its state for reading), or out of scope (destructive, not exposed until explicitly designed). Details: [references/uretim-tuzaklari.md](references/uretim-tuzaklari.md) section 1.

### 2. Pick the deployment model (one, opinionated)
| Model | Choose when | Notes |
|---|---|---|
| Remote streamable-HTTP server (default) | Wraps a cloud API; anyone should use it with a URL | One deployment serves all users, OAuth works, upgrades are yours. Prefer stateless JSON mode: simpler to scale than sessions and streams. |
| Local stdio | Personal tool or prototype on the user's machine | Easy to start, hard to distribute (runtime on each machine, no push updates). Never write logs to stdout, use stderr. |
| Local bundle (server packaged with its runtime) | Must touch the user's machine: files, desktop app, localhost services, OS APIs | See [references/yerel-paketleme.md](references/yerel-paketleme.md). If the server only calls a cloud API, do not bundle: make it remote. |
| Remote or bundle plus widget | Elicitation's flat forms are not enough | Hand off to `mcp-ui-widgets` with a one-paragraph design brief (tool, data shape, host). |

A server without auth is exposed only over stdio or `127.0.0.1`. Never bind a no-auth server to `0.0.0.0`. In a container, mount only the one needed folder, read-only.

### 3. Pick the tool pattern
- **One tool per action** (under ~15 actions): each tool has a tight description and schema, no discovery round trips. Best when a tool may later get a widget.
- **Search + execute** (dozens to hundreds of actions): `search_actions(intent)` returns matching action ids, descriptions and parameter schemas; `execute_action(id, params)` runs one. The server holds the catalog; context stays small.
- **Hybrid**: promote the 3-5 most used actions to dedicated tools, keep the long tail behind search + execute.
- Search ranking weights, the `{code, recoverable, next}` error contract, server-level delete switch and approval hook for search + execute: [references/uretim-tuzaklari.md](references/uretim-tuzaklari.md) section 9.
- Prefer tools that complete a task over thin wrappers of single endpoints (for example `schedule_event` that checks availability and creates the event); when unsure, keep broad API coverage so agents can compose. Every tool schema costs tokens every turn: 30 rich tools can take 3-5k tokens before the conversation starts.
- Expose the narrowest call that does the job (least privilege); start with 1-3 high-value tools and add more after they pass real calls.

### 4. Pick the framework
| Framework | Use when |
|---|---|
| Official TypeScript SDK (`@modelcontextprotocol/sdk`) | Default. Best spec coverage, first to get new features, good fit for bundles. Notes: [references/typescript-notlari.md](references/typescript-notlari.md). |
| Python: the official SDK's built-in FastMCP, or the standalone `fastmcp` 3.x package | User prefers Python or wraps a Python library. These are different packages with different imports; pick one and pin it. Notes: [references/python-notlari.md](references/python-notlari.md). |
| Rust `rmcp`, other SDKs | Only when the user's stack requires it. One paragraph in the TypeScript notes covers Rust pitfalls. |

Wire protocol is identical across frameworks. Keep server logic (tools, resources) independent of the transport so stdio and HTTP entrypoints stay thin. Name servers `{service}-mcp-server` (Node) or `{service}_mcp` (Python), without version numbers.

### 5. Design every tool (the contract)
Full checklist with examples: [references/arac-tasarimi.md](references/arac-tasarimi.md). Non-negotiable points:
1. The description is the contract: what it does, what it returns, what it does NOT do, and which sibling tool to use instead. No instructions to the model such as "always call X first".
2. Names: snake_case, verb first, service prefix when other servers may coexist (`github_create_issue`), at most 64 characters.
3. Tight schemas: regex for ids, `int().min().max().default()` for limits, enums for choices; describe every parameter; label mutually exclusive inputs Option 1/2/3.
4. Annotations on every tool: `title`, `readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint`. They are hints for host UX, not security.
5. Read and write are separate tools. A tool that accepts both a safe and an unsafe verb is wrong, even if the description explains it.
6. Output: `outputSchema` plus `structuredContent`, with a text fallback in `content`; short confirmations for writes.
7. A write tool returns every id it created or changed (structured), so the caller can reference them without re-reading.
8. Errors: return `isError: true` with a next step ("Item 42 not found. Use search_items to find valid ids."), never crash the transport. Include `safe_to_retry` in the error payload so callers know whether a retry is safe without re-reading state.
9. Every list tool paginates (`limit`, `next_offset` or cursor, `has_more`, `total_count`; default 20-50) and caps result size; see [references/sonuc-paketleme.md](references/sonuc-paketleme.md).
10. Validate arguments against the JSON Schema before the handler runs and inject defaults; set timeouts and honor cancellation; give long jobs progress notifications.
11. Once the surface grows, add per-tool metadata: auth level, an `is_destructive` flag, `<area>.<verb>` names with old names kept as aliases when renaming, and a cheap `health` meta tool.
12. Keep UI state out of tools: tools return data, widgets own selection and filter state.
13. A write that changes nothing returns `isError` (compare a revision counter), never a success. Treat `""` as absent on optional identifier and query fields, but not on content fields. Unset annotations default to the worst case (destructive, not read-only, not idempotent), so make a missing annotation fail a test.
14. Async work returns one receipt (`kind`, `id`, `status`, resource uri) with a `get_job` tool; each tool carries a cost class (`free`, `compute`, `llm`, `gpu`); the tenant or project is a request parameter, never session state; destructive tool names are rejected in the catalog test. Prefer soft delete plus a restore tool.
15. Run tools with the caller's own permissions, return a `level_of_detail` (`reduced` allowlist or `full`) on search tools, state the page size in the description, and put list-like closed enums behind a resource instead of the schema.

### 6. Local security (any server that touches files, processes or the network)
Details and code: [references/yerel-guvenlik.md](references/yerel-guvenlik.md). Tool inputs are untrusted even though a trusted model sends them: a prompt-injected page can make the model call a delete tool with a path you did not intend.
- Resolve paths and check containment with `resolve` + `relative` (or `is_relative_to`), not `includes("..")`.
- Spawn processes with an argument array, never through a shell; allowlist flags.
- Default to read-only; split read and write tools; consider not shipping delete at all; require confirmation (elicitation or widget) for destructive calls.
- Obtain allowed directories from the client's roots when available, fall back to config.
- Cap bytes, entries and matches. Never log or return secrets; tool results flow into the transcript.
- Local HTTP: bind `127.0.0.1`, enable DNS-rebinding protection, validate the `Origin` header.
- A server that fetches a client-supplied URL (client-metadata documents, webhooks, import by URL) is an SSRF surface: resolve both address families, block special-use ranges, pin the validated address, no redirects, size and time caps ([references/oauth-sunucu-notlari.md](references/oauth-sunucu-notlari.md)).

### 7. Build and test
1. Run the server and list tools with the inspector, then call each tool for real. Order: inspect, list, call.
2. Gate: no tool is "working" until it has at least one real call that returned real data. A schema-valid empty array does not count; choose arguments that return rows, then assert on content.
3. Headless loop: send `initialize`, `notifications/initialized`, `tools/list`, `tools/call` as JSON-RPC lines to the server (stdio) or POST them (HTTP) and parse the replies.
4. Adversarial inputs for any path or command tool: a parent-directory traversal path, a shell metacharacter string, a multi-gigabyte file, an empty string, a huge limit.
5. A server test passing is not proof that a client loaded the tools: confirm in the intended host that the tools appear and a call succeeds.
6. For local bundles, test on a clean machine without the development toolchain.
7. Keep every claim that depends on an SDK, spec or host version in `versions.md` with a verify command, nowhere else.
8. Recommend measuring quality with the `mcp-server-eval` workflow once the tools pass real calls.

## Verification
Done when all hold, with evidence in the report:
- Inspector (or JSON-RPC loop) lists every tool with title, annotations and described parameters.
- Each tool has one real call with non-empty, asserted output; failure paths return `isError` with a next step.
- Read tools carry `readOnlyHint: true`; destructive tools carry `destructiveHint: true`; no tool mixes read and write.
- Path and command tools rejected the adversarial inputs.
- The largest list tool stays under the size cap and reports truncation.
- Secrets appear only as environment variables or config marked sensitive.

## Pitfalls
- Scaffolding before discovery, then rewriting the transport.
- Vague descriptions ("Searches for issues"): the model calls the tool for anything search-shaped.
- Bare `"ok"` after a create: the caller cannot reference what was made.
- Returning megabytes of raw API response: the host truncates and the client sees a pointer string instead of JSON.
- Treating annotations as access control.
- Writing to stdout from a stdio server (corrupts the protocol stream).
- Copying SDK snippets from memory: method names differ across SDK releases.
- Bundling a server that only calls a cloud API.
- Keeping version claims in several files, so they rot separately.
- A success reply for a write that changed nothing, or a document patch that rewrites a whole object and drops neighbouring fields.
- Derived artifacts (audio, thumbnails, embeddings) left stale after the source text changed.
- Offering the model a tool its token scope cannot use: register per request from granted scopes.
- Copying code from a restrictively licensed source: take the pattern, rewrite it.

## References
- [references/arac-tasarimi.md](references/arac-tasarimi.md): descriptions, schemas, return shapes, tool-count table, errors, annotations, structured output, content types, auth, optional directory review criteria.
- [references/en-iyi-uygulamalar.md](references/en-iyi-uygulamalar.md): naming, response formats, pagination, transport, security, quality checklists.
- [references/sonuc-paketleme.md](references/sonuc-paketleme.md): token-budgeted result packing and shared spec files.
- [references/yerel-guvenlik.md](references/yerel-guvenlik.md): path traversal, roots, command injection, read-only default, limits, secrets.
- [references/yerel-paketleme.md](references/yerel-paketleme.md): manifest, build, validate, pack, sign, clean-machine test.
- [references/typescript-notlari.md](references/typescript-notlari.md), [references/python-notlari.md](references/python-notlari.md): language notes, including a Rust paragraph and a FastMCP 3.x index.
- [references/uretim-tuzaklari.md](references/uretim-tuzaklari.md): production traps: classification gate, per-scope registration, input coercion, no-op writes, lossy round trips, receipts, cost classes, multi-surface catalogs, search + execute ranking.
- [references/belge-duzenleme-araclari.md](references/belge-duzenleme-araclari.md): read levels, leaf patches, identity rules, stale derived artifacts, shared editing, failure feedback for edits.
- [references/oauth-sunucu-notlari.md](references/oauth-sunucu-notlari.md): own authorization server, client-id URL validation, egress policy, caching.
- [references/versions.md](references/versions.md): version-sensitive claims ledger.
- `templates/readonly_sqlite_server.py` and `scripts/scaffold_python_server.py`: a read-only database server template and a scaffolder that refuses to overwrite files.
