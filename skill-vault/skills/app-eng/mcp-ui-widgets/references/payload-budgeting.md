# Payload budgeting

Hosts cap tool-result text. Some chat hosts truncate at roughly
**150,000 characters** and some coding-agent hosts at about 25k tokens (values observed upstream, unverified; see versions.md). When a tool result exceeds
the cap, the host substitutes a file-pointer string in place of your JSON. The
widget then receives non-JSON in `ontoolresult`, `JSON.parse` throws, and the
user sees something like *"Bad payload: SyntaxError: Unexpected token 'E'"* -
with no hint that size was the cause.

## Symptom → cause

| Symptom | Likely cause |
|---|---|
| Widget shows a JSON parse error on `content[0].text` | Result over the host cap; host swapped in a file-pointer string |
| Works for one query, breaks for "all of X" | Row count × column count crossed the cap |
| Works in MCP Inspector, breaks in the host | Inspector has no cap; the host does |

## Strategy

Cap your own payload at ~130KB and degrade in order:

1. **Ship full rows** when `JSON.stringify(rows).length` is under the cap.
2. **Prune columns** to those the rendering spec actually references. Walk the
   spec for both `field: "..."` keys *and* `datum.X` / `datum['X']` inside
   expression strings: if the spec aliases a column via a `calculate`
   transform, the alias appears as `field:` but the source column only appears
   as `datum.X`, and dropping it leaves the widget with NaN.
3. **Truncate rows** as a last resort and include `{ truncated: N }` in the
   payload so the widget can label it.

```ts
const MAX = 130_000;
let out = rows;
if (JSON.stringify(out).length > MAX) {
  const keep = referencedFields(spec); // field: + datum.X refs
  out = rows.map((r) => pick(r, keep));
  if (JSON.stringify(out).length > MAX) {
    const per = JSON.stringify(out[0] ?? {}).length || 1;
    out = out.slice(0, Math.floor(MAX / per));
  }
}
```

## Size estimate and whole-item dropping

Estimate size as `ceil(text.length / 4)` tokens (about 4 characters per token). When the rows are independent records, drop whole records in relevance order rather than cutting JSON mid-record, and report the count dropped. Never return a cut-off JSON string: it parses as an error in the widget.

```ts
const estimateTokens = (s: string) => Math.ceil(s.length / 4);
function pack<T>(rows: T[], maxTokens: number) {
  const out: T[] = [];
  let used = 0;
  for (const r of rows) {                       // rows already sorted by relevance
    const cost = estimateTokens(JSON.stringify(r));
    if (used + cost > maxTokens) break;
    out.push(r); used += cost;
  }
  return { rows: out, truncated: out.length < rows.length, dropped: rows.length - out.length };
}
```

## Heavy assets go via `callServerTool`, not the result

Geometry, image bytes, or any blob the widget needs but the model doesn't should
be served by a separate tool the widget calls after mount:

```js
const topo = await app.callServerTool({ name: "get-topojson", arguments: { level } });
```

Mark that helper tool with `_meta.ui.visibility: ["app"]` so it doesn't appear
in the model's tool list.
