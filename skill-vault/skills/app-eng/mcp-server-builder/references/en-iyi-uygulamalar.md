# MCP server best practices

## Quick reference

- Server names: Python `{service}_mcp`, Node `{service}-mcp-server`; lowercase, descriptive, no version numbers.
- Tool names: snake_case, `{service}_{action}_{resource}` (`slack_send_message`, `github_create_issue`), verb first, specific.
- Responses: JSON for programs, Markdown for people; support both on data tools.
- Pagination: respect `limit`; return `has_more`, `next_offset` (or cursor), `total_count`; default 20-50.
- Transport: streamable HTTP for remote, stdio for local; do not build on the deprecated SSE transport.

## Naming

1. snake_case: `search_users`, `create_project`, `get_channel_info`.
2. Service prefix: assume your server is used next to others (`slack_send_message`, not `send_message`).
3. Action-oriented: start with get, list, search, create, update, delete.
4. Specific: avoid generic names that collide with other servers. A rename keeps the old name as an alias for a deprecation period.

## Tool design

- Descriptions narrowly and unambiguously describe what the tool does and must match actual behavior.
- Keep operations focused and atomic; complete a workflow when the steps always go together.
- Favor concise, high-signal output: offer a concise vs detailed format switch, default to human-readable identifiers (names with ids in parentheses).
- Provide annotations on every tool. They are hints, not security guarantees; clients must not make security-critical decisions from them.

## Response formats

JSON (`response_format="json"`): machine-readable, all fields and metadata, consistent names and types.
Markdown (`response_format="markdown"`, usually the default): headers and lists, human-readable timestamps, display names with ids in parentheses, verbose metadata omitted.

## Pagination

- Always honor `limit`; implement `offset` or cursor paging.
- Return `{ "total": 150, "count": 20, "offset": 0, "items": [...], "has_more": true, "next_offset": 20 }`.
- Never load all results into memory for large datasets.

## Transport

| Criterion | stdio | Streamable HTTP |
|---|---|---|
| Deployment | Local | Remote |
| Clients | Single | Multiple |
| Complexity | Low | Medium |
| Server-to-client notifications | Limited | Yes |

stdio servers never log to stdout; use stderr. Prefer stateless JSON mode for remote servers unless a tool genuinely needs per-session state.

## Security

Authentication and authorization:
- OAuth 2.x with certificates from recognized authorities; validate tokens before processing; accept only tokens issued for your server.
- API keys live in environment variables, never in code; validate at startup and give a clear message when missing.

Input validation:
- Sanitize file paths (directory traversal), validate URLs and external identifiers, check parameter sizes and ranges, prevent command injection, validate all input with a schema library (Zod, Pydantic).

Error handling:
- Do not expose internal errors; log security-relevant errors server-side; helpful but not revealing messages; clean up resources after errors.

Local HTTP servers: DNS-rebinding protection on, validate `Origin`, bind `127.0.0.1`.

Fetching user-supplied URLs: allow only http(s), block private and link-local address ranges, set a timeout and a size cap.

## Errors

- Use standard JSON-RPC codes for protocol errors; report tool failures inside the result (`isError: true`), not as protocol errors.
- Specific messages with a suggested next step ("Try filter='active_only' to reduce results").
- Do not expose implementation details; clean up resources.

## Testing requirements

- Functional: valid and invalid inputs.
- Integration: the real upstream system or a faithful fake.
- Security: auth, input sanitization, rate limiting.
- Performance: load and timeouts.
- Error handling: reporting and cleanup.
- At least one real call per tool that returns real data (an empty array validates against a schema and proves nothing).

## Documentation

Document every tool, include at least three working examples per major feature, list required permissions and environment variables, state rate limits and performance characteristics, and write down security considerations.

## Quality checklists

Strategic design:
- [ ] Tools complete workflows, not only single endpoints
- [ ] Tool names reflect natural task subdivisions
- [ ] Response formats are context-efficient
- [ ] Human-readable identifiers where appropriate
- [ ] Error messages guide the model toward correct usage

Implementation (TypeScript):
- [ ] Tools registered with complete configuration: title, description, input schema, annotations
- [ ] Zod schemas with constraints and descriptive messages, strict mode for unknown keys
- [ ] Strict `tsconfig`; no `any` (use `unknown` or proper types); interfaces for all data structures
- [ ] Shared client, error and formatting helpers (no duplicated code)
- [ ] `npm run build` clean; inspector run done

Implementation (Python):
- [ ] Decorator carries name and annotations
- [ ] Pydantic models with `Field()` descriptions for all inputs
- [ ] Async I/O for every network operation; shared helpers extracted
- [ ] Return types consistent across similar operations
- [ ] `python -m py_compile` clean; inspector run done

Tool configuration for both:
- [ ] Annotations correct (read-only, destructive, idempotent, open-world)
- [ ] Pagination on every list tool
- [ ] Server name follows the convention
- [ ] Network operations have timeouts
