# Python notes (SDK FastMCP and FastMCP 3.x)

Two different packages share the name FastMCP:
- The official `mcp` SDK bundles a frozen early FastMCP (`from mcp.server.fastmcp import FastMCP`).
- The standalone `fastmcp` package on PyPI (`from fastmcp import FastMCP`) is a separate, actively developed framework (3.x).
Pick one, pin it, and do not mix their imports. Check current docs for exact signatures; this page lists patterns, not guarantees.

## Core patterns

```python
from fastmcp import FastMCP

mcp = FastMCP(
    name="my-service",
    instructions="Use search_items before get_item: ids are not guessable.",
)

@mcp.tool(annotations={"title": "Search items", "readOnlyHint": True, "openWorldHint": True})
def search_items(query: str, limit: int = 10) -> list[dict]:
    """Search items by keyword. Returns up to `limit` matches ranked by relevance. Does not search comments."""
    return upstream.search(query, limit)

if __name__ == "__main__":
    mcp.run()                                   # stdio
    # mcp.run(transport="http", host="127.0.0.1", port=3000)
```
Type hints drive the generated schema; the docstring becomes the tool description, so keep it terse and action-oriented. Use Pydantic `Field(description=..., ge=..., le=...)` for constraints; return Pydantic models or TypedDicts for structured output.

## Official SDK specifics

- Stateless HTTP: `FastMCP("name", stateless_http=True)` (scales without session affinity).
- Run: `mcp.run(transport="streamable-http")`.
- Mount into an ASGI app (Starlette, FastAPI) with `mcp.streamable_http_app()`; several servers can share one app on different paths.
- Lifespan: use a lifespan context manager for startup and shutdown resources (clients, pools); read it inside tools via `ctx.request_context.lifespan_context`.
- CORS for browser clients: expose the `Mcp-Session-Id` header.
- Context: `ctx.debug/info/warning/error(...)` for logging, `ctx.report_progress(progress, total, message)`, `ctx.elicit(message, response_type=...)`, sampling through the context session. Elicitation raises when the client lacks the capability: catch it and return a text fallback.
- Use async functions for I/O-bound work and clean up in `finally` blocks or context managers.
- Test: `uv run mcp dev server.py`.

## FastMCP 3.x index (read current docs for each)

Version-specific topics, in the order they usually matter:
- Providers: local, filesystem and custom sources of tools, resources, prompts.
- Dependency injection and the context object; background tasks.
- Authentication (token verification, OAuth and OIDC providers, proxy patterns) and authorization (scope- and role-based).
- Middleware: request and response pipeline, logging, rate limiting.
- Storage, telemetry (OpenTelemetry), pagination, sampling.
- Component versioning and migration from 2.x to 3.x.

CLI workflow (3.x): `fastmcp inspect server.py:mcp`, `fastmcp list server.py --json`, `fastmcp call server.py tool_name key=value --json`, `fastmcp run server.py:mcp --transport http --host 127.0.0.1 --port 8000`.

## Quality bar

- The server imports cleanly and `inspect` succeeds.
- `list` succeeds, and every new tool has at least one real `call` that returns real data.
- Environment variables are documented.
- The tool surface is small enough to understand without guesswork; start with the narrowest useful slice (API wrapper: 1-3 high-value endpoints, not the whole API).

## Template

`templates/readonly_sqlite_server.py` is a read-only database server: opens the database with `mode=ro`, rejects non-`SELECT`, wraps the query with an outer `LIMIT`, validates table names. Generate a working copy with `scripts/scaffold_python_server.py` (it refuses to overwrite an existing file).

## Pitfalls

- Missing type hints: the schema becomes loose.
- Non-JSON-serializable return values fail only through the protocol; test through the CLI, not by calling the function.
- Importing a module that has side effects at import time breaks `inspect`.
