# Node configuration

Configure minimal first, validate, then add. Most nodes need only their required fields.

## Concepts

1. **Operation-aware**: resource plus operation decide the required fields. Slack post message needs channel and text; update message needs a message id; create channel needs a name. When you change the operation, re-read what the new one needs.
2. **Property dependencies**: fields show only when other values match. HTTP Request: `body` appears when `sendBody` is true and the method allows a body (POST, PUT, PATCH, DELETE); `queryParameters` when `sendQuery`; credentials when authentication is not none.
3. **Progressive discovery**: essentials first (required fields, common options, operations list) -> dependency view when a field seems missing or conditionally required -> full schema only when both are insufficient.

## displayOptions

```
{"name": "body", "displayOptions": {"show": {"sendBody": [true], "method": ["POST","PUT","PATCH"]}}}
```
`show` and `hide`; several keys combine with AND; several values for one key mean OR. Patterns: boolean toggle, resource/operation cascade, type-specific fields (IF operators).

## Workflow

1. Identify the node type and operation.
2. Fetch essentials (editor node panel, node docs, or an MCP essentials call).
3. Fill required fields; leave optional ones out.
4. Validate; read errors; fix one at a time.
5. If the cause of a missing or required field is unclear, look at the dependencies.
6. Add optional fields as needed; validate again; run on test data.

## Node families

- **Resource/operation nodes** (chat, spreadsheets, CRMs): `resource`, `operation`, then operation fields.
- **HTTP-based**: `method`, `url`, `authentication`; method-specific `sendBody`/`body`, `sendQuery`, `sendHeaders`.
- **Database**: `operation` (executeQuery, insert, update, delete); executeQuery needs `query`; insert needs table and values; update needs table, values and an update key.
- **Conditional logic** (IF, Switch, Filter, Merge): binary operators (equals, contains, greater than, starts with) take two values; unary operators (is empty, is not empty, is true, is false) take one and set the single-value flag. Editors and many APIs repair this automatically. Merge mode must match the data shape (combine by position or key, append, choose branch).

## Examples

```
IF string equals:       value1 ={{$json.status}}   operation equals     value2 active
IF empty check:         value1 ={{$json.email}}    operation isEmpty     singleValue true
HTTP POST JSON:         method POST, url ..., sendBody true, body {contentType json, content {name, email}}
Postgres query:         operation executeQuery, query "SELECT ... WHERE id = $1", parameters [={{$json.id}}]
```

## Anti-patterns

- Adding every optional field up front.
- Skipping validation before activation.
- Reusing a configuration after switching operation.
- Copying configs without understanding the dependencies.
- Putting secrets in parameters.

## Tips

- Node type strings in workflow JSON are `n8n-nodes-base.<name>`; AI nodes use `@n8n/n8n-nodes-langchain.<name>`. Some tooling uses shorter prefixes (`nodes-base.<name>`) for search and validate calls: use the long form in workflow JSON.
- Do not hardcode node positions when editing an existing workflow with tools that auto-layout; keep each node's id and name stable (ids key execution history, polling cursors and deduplication state). Rename freely, never reuse or invent ids.
- Resource locator fields (`{__rl: true, mode, value}`) accept a name or id mode; if the user named the resource, use it.
