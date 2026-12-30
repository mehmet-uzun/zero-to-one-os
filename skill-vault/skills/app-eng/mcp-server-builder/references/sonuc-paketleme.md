# Result packing under a token budget

Hosts cap tool-result size, and every result you return is context the model must carry. Pack results deliberately instead of returning whatever the upstream gave you.

## Estimating size

`estimateTokens(text) = ceil(text.length / 4)`. Cheap, good enough for budgeting. Use a real tokenizer only when exact counts matter.

## List results: drop whole items by relevance

1. Rank items by relevance (search score, recency, or a rule you document).
2. Add whole items to the result in rank order until the budget is reached; never cut an item in half.
3. Say what happened: `{"items": [...], "returned": 12, "total": 87, "truncated": true, "next_offset": 12}`.
4. De-duplicate items (same id or same normalized text) before packing.

## One large text: truncate with a pointer

When a single value is large (a file, a page, a log): return the leading slice plus `{"truncated": true, "fullLength": 48210, "nextOffset": 4000}` so the caller can ask for the next slice. A tool that reads text takes `offset` and `limit` (or `max_tokens`) parameters.

## Budget parameter

Give list and read tools a `max_tokens` parameter with a sane default and an upper bound. The server enforces it; the model can lower it for cheap probes or raise it deliberately.

## Degrade in order

When a payload is over budget (host cap or your own, for example about 130,000 characters against a host cap near 150,000):
1. Ship full records if they fit.
2. Prune columns to the fields the consumer needs (for a widget, the fields its rendering spec references, including fields used only inside expressions).
3. Truncate rows as a last resort and report `truncated` and the dropped count.

Symptom of ignoring this: the client receives a file-pointer string where your JSON should be and any `JSON.parse` fails with no hint that size was the cause. Works in an inspector with no cap, breaks in the real host.

## Heavy assets: a separate tool

Geometry, image bytes or any blob that the consumer (a widget) needs but the model does not goes behind its own tool, called after the main result. Hide such helper tools from the model's tool list where the host supports it.

## Single source for schemas and codes

Keep result schemas and error codes in one `spec/` folder (JSON Schema files plus an error-code table) that both the handlers and the tests import. Tool descriptions, tests and docs then cannot drift from the real shapes.

## Tests for packing

- A query that returns far more than the budget: result under budget, `truncated: true`, `next_offset` present, and the next call returns the following items.
- A single huge value: leading slice, `fullLength` correct, `nextOffset` advances.
- A tiny result: unchanged, no `truncated` field.
