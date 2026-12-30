---
name: telemetry-instrumentation
description: "Add logs, metrics and traces to a service or LLM app with OpenTelemetry: span attributes, context propagation, sampling, GenAI spans for model and tool calls, missing traces. Türkçe: iz ekleme, telemetri, enstrümantasyon, log ve metrik. SLO, alarm ve LLM eval için değil."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Telemetry instrumentation

Instrument a service or LLM application with vendor-neutral OpenTelemetry so every request produces one connected trace, every model and tool call records model, tokens, latency, cost, prompt version, hashed user and session IDs and errors, logs and metrics correlate with traces, personal data stays out, and the delivery states which maturity level was reached and what is missing.

Bundled files (`references/...`, `scripts/...`, `assets/...`) are relative to the directory that contains this SKILL.md, not to the project being worked on. Run bundled scripts with that directory as prefix, for example `python3 <this directory>/scripts/trace_tree.py --help`.

## When to use

- Adding traces, metrics or structured logs to an API, worker, CLI, scheduled job or serverless function.
- Instrumenting model calls, embeddings, tool executions, retrieval and agent steps of an LLM app with GenAI span attributes.
- Traces are missing, split into several traces, duplicated, or child spans are absent; context is lost across HTTP, queues, threads or async tasks.
- Choosing exporter, sampling and backend (self-hosted by default) and keeping prompts, secrets and personal data out of telemetry.
- Reading an exported trace: span tree, critical path, uninstrumented gaps, slow spans, attribute coverage.

## When not to use

- Defining SLIs, SLOs, error budgets, burn-rate alerts or operator dashboards: use the reliability and SLO method (it consumes the signals produced here).
- Scoring LLM output quality, LLM-as-judge evaluations, eval datasets or regression gates on answer quality: use the LLM eval method.
- Marketing or product analytics events, conversion tracking, attribution: use the marketing measurement or product analytics method.
- Checking whether production is healthy right now from existing logs: use the production health check method.
- Reducing LLM spend: use the LLM cost routing method; measure here first.

## Steps

1. **Inventory before instrumenting.** List entry points (HTTP routes, queue consumers, cron jobs, CLI `main`), outbound calls (database, HTTP, cache, queue), LLM touchpoints (model calls, embeddings, tool executions, retrieval, agent loops), and what already exists (logger, metrics library, vendor tracing SDK, auto-instrumentation). Write down the current maturity level using the table below, and the instrumentation coverage as N of M components (name the silent ones). For a change spanning many files or workers, write the placements as edit tickets first: [references/instrumentation-plan.md](references/instrumentation-plan.md).
2. **Pick the pipeline.** OpenTelemetry SDK for the language, OTLP exporter, optional Collector, backend. Default backend is self-hosted: an OTLP-capable trace store run locally or on your own infrastructure; a hosted backend is optional and its key goes in `OTEL_EXPORTER_OTLP_HEADERS`, never in code. Configure through the standard variables: `OTEL_SERVICE_NAME`, `OTEL_RESOURCE_ATTRIBUTES` (`service.version`, `deployment.environment.name`), `OTEL_EXPORTER_OTLP_ENDPOINT`, `OTEL_EXPORTER_OTLP_PROTOCOL`, `OTEL_TRACES_SAMPLER`, `OTEL_TRACES_SAMPLER_ARG`. Setup per language and backend commands: [references/setup.md](references/setup.md).
3. **Initialize once, first.** Create the tracer provider with a resource and a batch span processor before the instrumented libraries are imported or their clients created, then enable auto-instrumentation for the HTTP server and clients, database drivers and queue clients. Instrument each library exactly once.
4. **Add manual spans where auto-instrumentation is blind.** Business operations (`checkout.submit`), background job bodies, retrieval steps. Low-cardinality span names (no IDs or raw URLs), correct span kind, semantic-convention attribute names, `record_exception` plus status `ERROR` plus `error.type` on failure. Do not wrap trivial functions.
5. **Instrument every model and tool call with GenAI spans.** Span name `{gen_ai.operation.name} {gen_ai.request.model}`, kind `CLIENT`; attributes `gen_ai.operation.name`, `gen_ai.provider.name`, `gen_ai.request.model`, `gen_ai.response.model`, `gen_ai.usage.input_tokens`, `gen_ai.usage.output_tokens`, cached input tokens when the provider reports them, `gen_ai.response.finish_reasons`, request parameters, and on errors `error.type`. Tool calls get `execute_tool {gen_ai.tool.name}` spans with `gen_ai.tool.name` and `gen_ai.tool.call.id`; agent runs get `invoke_agent {gen_ai.agent.name}`. Add under an application namespace what the conventions do not cover: `app.llm.cost_usd`, `app.prompt.id`, `app.prompt.version`. Set `user.id` to an HMAC of the real user ID and `session.id` (or `gen_ai.conversation.id`) so one user's conversation can be followed. Prefer the provider's OpenTelemetry instrumentation when it exists and add only the missing attributes. Tables and code: [references/genai-spans.md](references/genai-spans.md).
6. **Propagate context everywhere a request travels.** W3C `traceparent` over HTTP is automatic with instrumented clients and servers. For queues, background jobs and custom transports, `inject` into message headers on send and `extract` on receive; copy context into thread pools; use span links for batch consumers that process messages from many traces. One user request must yield one trace ID across services.
7. **Correlate logs and metrics.** Structured JSON logs that carry `trace_id` and `span_id`. RED metrics per entry point (request count, error count, duration histogram) and the GenAI metrics `gen_ai.client.token.usage` and `gen_ai.client.operation.duration`. Metric labels stay low-cardinality: route templates, model, operation, status class; never user IDs, prompt text or raw URLs.
8. **Keep content and personal data out by default.** Do not record prompts, completions, tool arguments, request bodies or query text unless the user asks for it; when they do, redact before setting the attribute and enforce deletion or hashing again in the Collector. HMAC user identifiers with a secret salt; mask keys and tokens in logs; cap attribute size with `OTEL_ATTRIBUTE_VALUE_LENGTH_LIMIT`. Collector processors: [references/collector.md](references/collector.md).
9. **Sample deliberately.** 100% in development. In production use parent-based head sampling in the apps (`parentbased_traceidratio`) and, when volume allows a Collector, tail sampling that keeps every error and slow trace plus a percentage of the rest. Every service in a trace must respect the parent's decision.
10. **Flush in short-lived processes.** Serverless handlers, CLIs, scripts, cron jobs and tests call `force_flush()` (or `shutdown()`) before exiting, or spans are lost.
11. **Verify and report.** Run the checks below, then state the maturity level reached, the gaps, and the next telemetry actions.

## Maturity levels

| Level | Criteria |
|---|---|
| Bronze | Every entry point and every model and tool call produces a span; model, input and output tokens, latency and error status recorded; exporter configured by environment variables; short-lived processes flush. |
| Silver | Bronze plus: one trace per request across services, queues and async work; `service.version` and prompt ID and version on spans; hashed user and session IDs; cost per model call (omitted, never zero, when the provider did not report usage); logs carry `trace_id`; content capture off or redacted. |
| Gold | Silver plus: a CI test asserts span and attribute coverage; sampling policy written down and keeps all errors and slow traces; the Collector enforces redaction; runbooks and dashboards link to traces; SLOs defined through the reliability method. |

## Verification

- Send one approved request stamped with a unique correlation ID (as `conversation.id` or `session.id`), poll the backend a bounded number of times, and require exactly one root trace for that ID; zero or several is a correlation failure, not a pass. The trace has no orphan spans and stays under the span limit of the checker. Export it (Collector `file` exporter or the backend's JSON export) and run `python3 scripts/trace_tree.py export.jsonl`.
- GenAI coverage: `python3 scripts/trace_tree.py export.jsonl --require-genai --require app.prompt.version --fail-under 100` exits 0.
- Privacy: `python3 scripts/trace_tree.py export.jsonl --fail-on-pii` exits 0 (captured content, email-like values, tokens and key-like strings are reported without printing values).
- Propagation: a request that crosses service, queue and worker shows a single trace ID in all three.
- Flush: one CLI run or one serverless invocation produces its spans in the backend.
- CI gate: a unit test with an in-memory span exporter asserts the expected span names and required attributes, so instrumentation regressions fail the build ([references/setup.md](references/setup.md#test-instrumentation-in-ci)).
- Overhead: p95 latency of a load test with and without instrumentation, difference within the agreed budget (a few percent).
- The report keeps application outcome and instrumentation outcome separate, plus coverage N of M components.
- Support script: `python3 scripts/trace_tree.py --self-test` passes.

## Pitfalls

- **Wrong order:** creating the model or HTTP client before the tracer provider and instrumentors are set up yields no spans.
- **Double instrumentation:** an auto-instrumentor plus a manual wrapper, or an instrumentor enabled twice, produces duplicate spans.
- **No flush** in serverless or CLI processes: batched spans die with the process.
- **Lost context** in thread pools, executors, queue messages and callbacks produces orphan spans and many one-span traces.
- **High cardinality:** IDs in span names, user IDs or prompt text in metric labels explode storage and cost.
- **Content in telemetry:** prompts, completions, request bodies and API keys in attributes or logs leak personal data to every trace viewer and retention tier.
- **Hashing is not anonymization:** a plain hash of an email or a small ID space is reversible by brute force; use HMAC with a secret salt and rotate it deliberately.
- **Endpoint and protocol mismatch:** port 4317 is OTLP/gRPC, 4318 is OTLP/HTTP. The generic `OTEL_EXPORTER_OTLP_ENDPOINT` gets `/v1/traces` appended for HTTP; the signal-specific `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT` is used as-is and must include the path.
- **Inconsistent sampling:** a service that ignores the parent's decision breaks traces; tail sampling needs all spans of a trace at the same Collector instance.
- **Streaming responses:** end the span when the stream finishes, not at the first chunk; some providers report usage only at the end of a stream and only when asked to.
- **Moving conventions:** GenAI attribute names are still in development status and have changed (for example `gen_ai.system` became `gen_ai.provider.name`); pin the instrumentation and convention versions and record them.
- **Zero-filled unknowns:** a missing token count or cost recorded as `0` reads as a measurement; omit the attribute instead.
- **Verifying without approval:** the verification run is a real application run with side effects; present command, environment, model, side effects, correlation value and attempt count first.
- **Tracing everything:** spans for every helper drown the signal; instrument entry points, I/O, model and tool calls and key business steps.

## Requirements

- OpenTelemetry API, SDK and OTLP exporter packages for the application language (open source).
- Optional: OpenTelemetry Collector (contrib distribution for tail sampling, attribute hashing and redaction); a self-hosted OTLP-capable backend run with Docker.
- Optional, paid: a hosted tracing backend; its credentials only through `OTEL_EXPORTER_OTLP_HEADERS` or a secret store.
- Optional: a model API key only if traces are also scored with LLM-as-judge evaluations, which belong to the LLM eval method.
- `scripts/trace_tree.py`: Python 3.8+, standard library only. Run `python3 scripts/trace_tree.py --help`.

## References

- [references/setup.md](references/setup.md): Python and Node.js setup, environment variables, auto-instrumentation, manual spans, context propagation for queues and threads, log correlation, flushing, self-hosted backend with Docker, CI coverage test.
- [references/genai-spans.md](references/genai-spans.md): GenAI attribute tables, model, tool, agent and retrieval span code, streaming, cost calculation, prompt versioning, hashed identifiers, GenAI metrics.
- [references/collector.md](references/collector.md): Collector pipeline with memory limit, attribute deletion and hashing, value redaction, tail sampling and export; scaling notes.
- [references/instrumentation-plan.md](references/instrumentation-plan.md): edit-ticket plan, file-grouped fan-out, approval packet, correlation-ID verification, coverage N of M.
- [references/trace-analysis.md](references/trace-analysis.md): evidence-reading rules, reading a trace (tree, critical path, gaps, orphans, p95 outliers), correlation timeline across logs, spans and metrics, `trace_tree.py` usage and input formats.
