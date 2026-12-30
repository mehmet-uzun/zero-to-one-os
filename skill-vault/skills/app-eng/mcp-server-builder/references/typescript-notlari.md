# TypeScript (and Rust) notes

SDK method names change across releases (`tool()`, `registerTool()`, option shapes). Pin the version in `package.json` and confirm signatures against current documentation before copying anything below. Keep server logic independent of the transport so stdio and HTTP entrypoints stay thin.

## Minimal servers

stdio:
```typescript
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { z } from "zod";

const server = new McpServer(
  { name: "my-service-mcp-server", version: "0.1.0" },
  { instructions: "Use search_items before get_item: ids are not guessable." },
);

server.registerTool("search_items", {
  title: "Search items",
  description: "Search items by keyword. Returns up to `limit` matches ranked by relevance. Does not search comments.",
  inputSchema: { query: z.string().describe("Search keywords"), limit: z.number().int().min(1).max(50).default(10) },
  outputSchema: { items: z.array(z.object({ id: z.string(), title: z.string() })) },
  annotations: { readOnlyHint: true, openWorldHint: true },
}, async ({ query, limit }, extra) => {
  const items = await upstream.search(query, limit, { signal: extra.signal });
  return { content: [{ type: "text", text: JSON.stringify({ items }, null, 2) }], structuredContent: { items } };
});

await server.connect(new StdioServerTransport());
```

Streamable HTTP, stateless (one transport per request):
```typescript
import { StreamableHTTPServerTransport } from "@modelcontextprotocol/sdk/server/streamableHttp.js";
import express from "express";

const app = express();
app.use(express.json());
app.post("/mcp", async (req, res) => {
  const transport = new StreamableHTTPServerTransport({ sessionIdGenerator: undefined });
  res.on("close", () => transport.close());
  await server.connect(transport);
  await transport.handleRequest(req, res, req.body);
});
app.listen(Number(process.env.PORT ?? 3000), "127.0.0.1");
```
If tools truly share state across calls, use a session-keyed transport map instead (see the SDK's streamable HTTP example).

## Notes worth keeping

- ES modules (`import`/`export`), import from specific SDK paths, Zod for every schema; give `title` to tools, resources and prompts, not only `name`.
- Return both `content` (display) and `structuredContent` (data) and set `isError: true` on failures.
- Local HTTP servers: `enableDnsRebindingProtection: true` with allowed hosts and origins (option names depend on SDK version), bind loopback.
- Browser clients: configure CORS and expose the `Mcp-Session-Id` header.
- Dynamic resources: `new ResourceTemplate("resource://{param}", { list: undefined })`.
- Argument completion: wrap a schema with `completable()` for prompt and resource-template arguments.
- Bulk changes to the tool list: use the SDK's notification debouncing so clients are not flooded with list-changed events.
- Sampling and elicitation: `server.server.createMessage()` and `server.server.elicitInput()`; both need client capability checks first.
- Cancellation: check `extra.signal.aborted` in long loops. Progress: emit `notifications/progress` against `extra._meta?.progressToken`.
- Keep the server's pure logic separate from the registration code so it can be unit tested without a transport.
- Test: `npx @modelcontextprotocol/inspector` plus the headless JSON-RPC loop from the main skill.

## Rust (`rmcp`)

- Tools use attribute macros; set annotations at macro level (`annotations(read_only_hint = true, idempotent_hint = true)`).
- Shared state: clone the data you need out of a lock and drop the guard before any `.await`; never hold a lock across an await point. Use `RwLock` for read-heavy state, `Arc` for sharing.
- Parameter types derive `Deserialize` and `JsonSchema` so the schema is generated from the type.
- Return typed errors (`ErrorData`) with an actionable message.
