# Code node: JavaScript

Default to JavaScript for Code nodes. Use native nodes first: Set for mapping, Filter, IF or Switch for conditions, Sort, Remove Duplicates, Aggregate, Split Out, Limit, Merge, HTTP Request for requests. Use Code for multi-pass algorithms, workflow static data, cleaning model output, try/catch around upstream access, or when the alternative is three or more nodes.

## Skeleton

```javascript
const items = $input.all();
return items.map(item => ({ json: { ...item.json, processed: true } }));
```

## Essential rules

1. **Mode**: "Run Once for All Items" (default, about 95 percent of cases) for aggregation, filtering, sorting, dedupe, reports; "Run Once for Each Item" only for independent per-item logic. Not sure: use all items and loop inside.
2. **Data access**: `$input.all()`, `$input.first()`, `$input.item` (each-item mode only), `$node["Name"].json` or `$('Name')`. Items are `{json: {...}}`; read fields through `.json`. Do not mutate input items; return new objects.
3. **Return** an array of `{json: {...}}` objects. `[]` is valid. Never return a bare object, a bare array of fields, a string, null, or nothing. Every code path must return.
4. **Webhook data** is under `$json.body`.
5. **No `{{ }}`** in Code. Use plain variables and template literals (`` `Hello ${name}` ``).
6. **Null safety**: optional chaining and defaults (`item.json?.user?.email ?? 'none'`); `$input.first()` instead of `all()[0]`; guard empty input.
7. Prefer `filter` and `map`; filter before the expensive transform.
8. External npm packages are not available. HTTP: use the HTTP Request node, or `await this.helpers.httpRequest(...)` / `$helpers.httpRequest(...)` depending on your n8n version; the Code node's network access may be disabled on locked-down instances. Dates: `DateTime` (Luxon). JSON queries: `$jmespath(data, 'users[?age >= `18`].name')`. Hashing and bytes: `require('crypto')`, `Buffer` (modules may be restricted by instance settings).
9. `$getWorkflowStaticData('global')` persists small state across executions (last processed id, counters). It saves only after a successful production run, and is not shared across instances; use a database for anything important.
10. Debug with `console.log` (appears in the browser console while testing) or return intermediate state temporarily.

## Common patterns

```javascript
// aggregate
const all = $input.all();
const total = all.reduce((s, i) => s + (i.json.amount || 0), 0);
return [{ json: { total, count: all.length, average: all.length ? total / all.length : 0 } }];

// top N
return $input.all().sort((a, b) => (b.json.score || 0) - (a.json.score || 0)).slice(0, 10)
  .map(i => ({ json: i.json }));

// dedupe by id
const seen = new Set();
return $input.all().filter(i => !seen.has(i.json.id) && seen.add(i.json.id));

// group by
const groups = {};
for (const i of $input.all()) (groups[i.json.category] ??= []).push(i.json);
return Object.entries(groups).map(([category, rows]) => ({ json: { category, rows, count: rows.length } }));

// safe empty-item filter after "Always Output Data"
const rows = $input.all().filter(i => Object.keys(i.json).length > 0);

// error handling around a call
try {
  const res = await $helpers.httpRequest({ method: 'GET', url: 'https://api.example.com/data' });
  return [{ json: { ok: true, data: res } }];
} catch (e) {
  return [{ json: { ok: false, error: e.message } }];
}

// pick only new items using static data
const sd = $getWorkflowStaticData('global');
const last = sd.lastId || 0;
const fresh = $input.all().filter(i => i.json.id > last);
if (fresh.length) sd.lastId = Math.max(...fresh.map(i => i.json.id));
return fresh;
```

Further production patterns that fit a Code node: merge data from several sources by a source tag, regex extraction with counts, Markdown or text parsing into structured fields, JSON comparison and validation, CRM field mapping, Slack-style block formatting, string aggregation into a report. Keep each under about 40 lines; if it grows, split into native nodes.

## Date and time (Luxon)

```javascript
const now = DateTime.now();
now.toFormat('yyyy-MM-dd'); now.toISO(); now.plus({days: 1}); now.minus({weeks: 1});
DateTime.fromISO(s).setZone('Europe/Paris').startOf('day');
a.diff(b, 'days').days; a < b;
```

## Webhook signature check (outline)

```javascript
const crypto = require('crypto');
const sig = $input.first().json.headers['x-signature'];
// rawBody: the exact request bytes (enable the Webhook node's raw body option); secret: from a credential or environment variable
const expected = crypto.createHmac('sha256', secret).update(rawBody).digest('hex');
const ok = sig && sig.length === expected.length &&
  crypto.timingSafeEqual(Buffer.from(sig), Buffer.from(expected));
if (!ok) throw new Error('Invalid signature');
return $input.all();
```
Never inline a secret. Header formats differ by provider (some prefix the digest, some sign a timestamp too); follow the provider's documentation. If `require` is blocked on your instance, verify at a gateway in front of n8n.

## Top errors

| Error | Cause | Fix |
|---|---|---|
| Code cannot be empty / must return data | no code or a path without return | return on every path |
| Return value must be an array / item needs json property | wrong shape | `[{json: {...}}]` |
| Unexpected token / literal `{{ }}` in output | expression syntax in code | plain JS |
| Cannot read property of undefined or null | missing guard | `?.`, defaults, guard clauses |
| Unmatched brackets / quote errors | unescaped quotes in strings or regex | template literals, escape backslashes |
| `$input.item` undefined | used in all-items mode | `$input.first()` or `all()` |

## Pre-deploy checklist

- [ ] Code not empty; all paths return `[{json}]` or `[]`
- [ ] Right mode; webhook data via `.body`
- [ ] No `{{ }}`; null checks; empty input handled
- [ ] Tested with empty input, missing fields, unexpected types
