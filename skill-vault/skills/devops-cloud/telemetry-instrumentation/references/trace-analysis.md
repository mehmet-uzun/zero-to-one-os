# Trace analysis

## Reading one trace

1. **Shape.** One root span per request. Several roots in one trace ID, or spans whose parent never arrived (orphans), mean context was lost at an entry point, the parent was not sampled, or the parent's process did not flush.
2. **Tree.** Arrange spans by `parentSpanId`, children ordered by start time. For each span compare total duration with self time (duration minus the time covered by children).
3. **Critical path.** Walk back from the end of the root: at each level take the child that finished last before the current cursor, add the parent's own time after that child, recurse into the child, move the cursor to the child's start, repeat. The spans on this path are the ones whose speed-up shortens the request; parallel work off the path does not.
4. **Gaps.** Time between consecutive child spans where nothing is instrumented is either untraced work (add a span) or waiting (queue, lock, rate-limit backoff, sleep). Large leading or trailing self time on a parent has the same meaning.
5. **Outliers.** Compare each span with the distribution for its name across many traces: spans above the name's p95 point to slow dependencies or inputs; with fewer than about 20 samples per name the percentile is not meaningful.
6. **Errors.** Find the deepest span with status ERROR; its `error.type` and exception event explain the failure, parents usually only propagate it.

For LLM requests, typical findings: one model call dominates the critical path (smaller model, shorter prompt, caching), sequential tool calls that could run in parallel, retries hidden inside a client library (several `chat` spans with the same prompt version back to back), large gaps for rate-limit backoff, and retrieval spans that return many results that are then truncated.

## Evidence-reading rules

Apply these before drawing a conclusion from a trace backend or query result:

- An empty result, an unscored run, an evaluator or judge failure and a passing score are four different observations; do not merge them.
- Compare equivalent windows and cohorts (same period, deployment, model, route). Report sample counts and any pagination or truncation limit; never sum a partial page as a total.
- A unit with no matching contract or span definition (unbound) is an instrumentation gap to fix, not a scoring request.
- Offline (dataset) scores and live (production trace) scores come from different systems; do not average them or treat one as proof of the other.
- Trace states differ: completed, live (still running) and interrupted traces are read differently; an interrupted trace is missing its tail by design.
- Correlation is not cause: state the likely cause together with its uncertainty and the traces that support it.
- Technical errors (exceptions, timeouts) and quality failures (wrong answer, no exception) are separate findings.

## Correlation timeline

To explain one incident or one slow request, merge signals on one timeline keyed by trace ID (or a correlation ID when tracing is absent):

| Time | Signal | Source | Detail |
|---|---|---|---|
| 12:00:01.120 | span start | api | `POST /chat` |
| 12:00:01.180 | log WARN | api | retrying model call, attempt 2 |
| 12:00:03.900 | span end ERROR | worker | `execute_tool search`, `error.type=timeout` |
| 12:00:04.000 | metric | api | p95 `gen_ai.client.operation.duration` above baseline |

Logs need `trace_id` fields for this join; metrics join through exemplars (when enabled) or by time window and attributes.

## `scripts/trace_tree.py`

```bash
python3 scripts/trace_tree.py export.jsonl                       # longest 5 traces + stats
python3 scripts/trace_tree.py export.jsonl --trace <trace-id>    # one trace
python3 scripts/trace_tree.py export.jsonl --min-gap-ms 50       # report only larger gaps
python3 scripts/trace_tree.py export.jsonl --require-genai \
  --require app.prompt.version --fail-under 100                  # coverage gate
python3 scripts/trace_tree.py export.jsonl --fail-on-pii         # privacy gate
python3 scripts/trace_tree.py export.jsonl --json > report.json
```

Output per trace: tree with duration, self time and flags (`ERROR`, `SLOW>p95`), gaps between child spans, orphan warnings, critical path with each span's share. Across traces: per-name count, p50, p95, max and errors; spans above their name's p95; GenAI coverage (required attributes per operation, plus any `--require`); privacy findings (content attributes, personal-data attribute names, values that look like emails, bearer tokens, keys or card numbers). Attribute values are never printed.

### Input formats

- OTLP/JSON: the body of an OTLP export request (`{"resourceSpans": [...]}`), one per file or one per line. The Collector `file` exporter produces this:

  ```yaml
  exporters:
    file/debug:
      path: /tmp/otel/export.jsonl
  ```

  Add it to a pipeline temporarily, reproduce the request, remove it.
- Flat JSON lines, one span per line, for traces assembled from logs or other tools:

  ```json
  {"trace_id": "t1", "span_id": "s2", "parent_span_id": "s1", "name": "chat acme-large-2", "start_ns": 1000000, "end_ns": 512000000, "status": "OK", "service": "acme-api", "attributes": {"gen_ai.operation.name": "chat"}}
  ```

Backends that export their own JSON shapes need a small conversion to one of these two formats first.

### Required attributes checked by `--require-genai`

| `gen_ai.operation.name` | Required |
|---|---|
| `chat`, `text_completion`, `generate_content` | request model, input tokens, output tokens, provider (`gen_ai.provider.name` or legacy `gen_ai.system`) |
| `embeddings` | request model, input tokens, provider |
| `execute_tool` | tool name |
| `invoke_agent` | agent name |
| other values | request model, provider |
