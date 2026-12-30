# Optional: third-party n8n MCP server

Everything in this skill works without an MCP server. If one is installed (a community server that exposes node search, validation and workflow management), this is how to use it well. Tool names vary by server and version; treat the names below as examples.

## Tool groups

1. Node discovery: search, essentials, documentation, property search.
2. Configuration validation: minimal and full node validation.
3. Workflow management: create, partial update, validate, list and get (needs the instance URL and API key in the server's environment).
4. Templates and documentation.

## Typical sequences

```
find a node:      search("slack") -> essentials(nodeType) -> [documentation]
validate a node:  minimal(nodeType, {}) -> full(nodeType, config, profile "runtime") -> fix -> repeat
manage workflows: create -> validate -> partial update (many small edits) -> validate -> inspect executions
```

## Node type formats

Two forms exist and tools differ:
- Search and validate calls: short prefix (`nodes-base.slack`, `nodes-base.httpRequest`, `nodes-langchain.agent`).
- Workflow JSON and create or update calls: full prefix (`n8n-nodes-base.slack`, `@n8n/n8n-nodes-langchain.agent`).
Search results usually return both. "Node not found" errors are usually a wrong prefix.

## Guidance

- Prefer the focused essentials call over the full-schema call (smaller, faster, fewer failures); use the full schema only for debugging complex configuration.
- Always name the validation profile (runtime recommended) instead of relying on defaults.
- Prefer partial updates over replacing the whole workflow, and do small iterative edits.
- Use semantic branch parameters when offered (IF `branch: "true" | "false"`, Switch `case: n`) instead of raw output indexes.
- AI connections take an explicit source output type (language model, tool, memory, output parser, embedding, vector store, document, text splitter).
- After renames or deletions, clean stale connections.
- Workflows created through an API start inactive. Activation is the user's decision; many MCP servers cannot activate, but the official CLI can (`n8n-cli workflow activate <id>`, see `low-code-workflow-ops`). Say plainly who activates.

## Operation types of a typical partial update

Nodes: add, remove, update, move, enable, disable. Connections: add, remove, rewire, clean stale, replace all. Metadata: settings, name, add or remove tag. A best-effort mode applies what works and reports the rest; use atomic mode for critical changes.

## Safety

- The API key lives in the server's environment, never in chat, prompts or workflow JSON.
- A server that can write to a live instance is a deploy tool: back up first (`low-code-workflow-ops`) and show diffs for non-trivial changes.
