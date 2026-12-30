# Setup

## Environment variables

Configure through the standard OpenTelemetry variables so the same build runs against any backend:

| Variable | Example | Notes |
|---|---|---|
| `OTEL_SERVICE_NAME` | `acme-api` | one name per deployable service |
| `OTEL_RESOURCE_ATTRIBUTES` | `service.version=1.4.2,deployment.environment.name=prod` | `deployment.environment` is the older name |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | `http://localhost:4318` | base URL; for HTTP the SDK appends `/v1/traces`, `/v1/metrics`, `/v1/logs` |
| `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT` | `http://localhost:4318/v1/traces` | signal-specific, used as-is |
| `OTEL_EXPORTER_OTLP_PROTOCOL` | `http/protobuf` or `grpc` | gRPC listens on 4317, HTTP on 4318 |
| `OTEL_EXPORTER_OTLP_HEADERS` | `authorization=Bearer%20<token>` | credentials for hosted backends; URL-encode values; keep in a secret store |
| `OTEL_TRACES_SAMPLER` | `parentbased_traceidratio` | `always_on` in development |
| `OTEL_TRACES_SAMPLER_ARG` | `0.1` | ratio for the sampler above |
| `OTEL_ATTRIBUTE_VALUE_LENGTH_LIMIT` | `4096` | truncates oversized attribute values |
| `OTEL_SDK_DISABLED` | `true` | turns the SDK into a no-op (tests, emergencies) |
| `OTEL_TRACES_EXPORTER` | `otlp`, `console`, `none` | `console` prints spans locally |

## Python

```bash
pip install opentelemetry-api opentelemetry-sdk opentelemetry-exporter-otlp-proto-http
# zero-code: installs instrumentations for the libraries found in the environment
pip install opentelemetry-distro && opentelemetry-bootstrap -a install
OTEL_SERVICE_NAME=acme-api opentelemetry-instrument python app.py
```

Programmatic setup, imported before anything that creates clients:

```python
# telemetry.py
import atexit
from opentelemetry import trace, metrics
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter

def setup():
    resource = Resource.create()          # reads OTEL_SERVICE_NAME and OTEL_RESOURCE_ATTRIBUTES
    tp = TracerProvider(resource=resource)
    tp.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))   # endpoint from env
    trace.set_tracer_provider(tp)
    mp = MeterProvider(resource=resource, metric_readers=[PeriodicExportingMetricReader(OTLPMetricExporter())])
    metrics.set_meter_provider(mp)
    atexit.register(tp.shutdown)          # flushes pending spans on normal exit
    atexit.register(mp.shutdown)
    return tp
```

```python
# app.py
import telemetry
telemetry.setup()                         # first, before creating HTTP, DB or model clients
from opentelemetry.instrumentation.requests import RequestsInstrumentor
RequestsInstrumentor().instrument()       # once per process
```

Manual span:

```python
from opentelemetry import trace
from opentelemetry.trace import Status, StatusCode

tracer = trace.get_tracer("acme.checkout")

def submit_order(order):
    with tracer.start_as_current_span("checkout.submit") as span:
        span.set_attribute("app.order.items", len(order.items))
        try:
            return charge(order)
        except PaymentDeclined as e:
            span.record_exception(e)
            span.set_status(Status(StatusCode.ERROR, "payment declined"))
            span.set_attribute("error.type", type(e).__name__)
            raise
```

`start_as_current_span` records exceptions and sets error status automatically when an exception escapes; explicit handling is needed when the error is caught and converted.

## Node.js

```bash
npm install @opentelemetry/sdk-node @opentelemetry/api \
  @opentelemetry/auto-instrumentations-node @opentelemetry/exporter-trace-otlp-http
```

```js
// tracing.js, loaded before the app: node --require ./tracing.js app.js
// (ESM: node --import ./tracing.mjs app.mjs)
const { NodeSDK } = require('@opentelemetry/sdk-node');
const { getNodeAutoInstrumentations } = require('@opentelemetry/auto-instrumentations-node');
const { OTLPTraceExporter } = require('@opentelemetry/exporter-trace-otlp-http');

const sdk = new NodeSDK({
  traceExporter: new OTLPTraceExporter(),          // endpoint from env
  instrumentations: [getNodeAutoInstrumentations()],
});
sdk.start();
for (const sig of ['SIGTERM', 'SIGINT']) {
  process.on(sig, () => sdk.shutdown().finally(() => process.exit(0)));
}
```

```js
const { trace, SpanStatusCode } = require('@opentelemetry/api');
const tracer = trace.getTracer('acme.checkout');

async function submitOrder(order) {
  return tracer.startActiveSpan('checkout.submit', async (span) => {
    try {
      span.setAttribute('app.order.items', order.items.length);
      return await charge(order);
    } catch (err) {
      span.recordException(err);
      span.setStatus({ code: SpanStatusCode.ERROR, message: err.message });
      span.setAttribute('error.type', err.name);
      throw err;
    } finally {
      span.end();                                   // startActiveSpan does not end it for you
    }
  });
}
```

Other languages follow the same shape: SDK, resource from environment, batch processor, OTLP exporter, auto-instrumentation where available, explicit shutdown.

## Context propagation

HTTP: instrumented servers extract and instrumented clients inject `traceparent` automatically.

Queues and custom transports:

```python
from opentelemetry import trace
from opentelemetry.propagate import inject, extract
from opentelemetry.trace import SpanKind

tracer = trace.get_tracer("acme.jobs")

def publish(queue, payload):
    with tracer.start_as_current_span("jobs publish", kind=SpanKind.PRODUCER):
        headers = {}
        inject(headers)                         # writes traceparent and tracestate
        queue.send(payload, headers=headers)

def handle(message):
    ctx = extract(message.headers)
    with tracer.start_as_current_span("jobs process", context=ctx, kind=SpanKind.CONSUMER):
        process(message.body)
```

- Batch consumers that handle messages from many traces start their own span and add `trace.Link(extracted_span_context)` per message instead of picking one parent.
- `asyncio` tasks inherit context automatically. Thread pools do not: submit `contextvars.copy_context().run` wrappers or enable the threading instrumentation.
- Cron and scheduled jobs start a new root per run; pass the scheduler's run ID as an attribute.
- Outbound calls to third parties: propagation headers are harmless, but strip `baggage` that carries internal data.

## Log correlation

- Emit JSON logs with `trace_id` and `span_id` fields from the active span context. Python: `LoggingInstrumentor().instrument(set_logging_format=True)` or read `trace.get_current_span().get_span_context()` in a logging filter. Node: most log libraries have an OpenTelemetry instrumentation that injects the IDs.
- Log once per failure at the boundary, with the trace ID; do not log request bodies or prompts.

## Self-hosted backend

Any OTLP-capable backend works. For local development, an all-in-one open-source trace store in Docker is enough:

```bash
# pin a current 2.x tag; UI on 16686, OTLP on 4317 (gRPC) and 4318 (HTTP)
docker run --rm -d --name traces -p 16686:16686 -p 4317:4317 -p 4318:4318 jaegertracing/jaeger:${JAEGER_VERSION:?pin a 2.x tag}
export OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4318
```

For LLM-centric views (token, cost, prompt and session pages) use an open-source LLM tracing server that ingests OTLP, self-hosted with its documented Docker setup and a persistent database (PostgreSQL rather than an embedded file database for anything shared), authentication enabled, and point the exporter or the Collector at its OTLP endpoint. Separate projects or service names per environment (dev, staging, prod).

Hosted backends are optional; they change only the endpoint and `OTEL_EXPORTER_OTLP_HEADERS`.

## Troubleshooting missing traces

1. Set `OTEL_TRACES_EXPORTER=console` (or add a console exporter): are spans created at all? If not, the provider was set up after the clients or the instrumentor is not active.
2. Check endpoint, port and protocol (4317 gRPC vs 4318 HTTP; path rules above). `curl -sS -o /dev/null -w '%{http_code}\n' -X POST -H 'Content-Type: application/json' -d '{}' http://localhost:4318/v1/traces` should answer 200 or 400, not a connection error.
3. Short-lived process? Add `force_flush()` or `shutdown()`.
4. Sampler set to a low ratio or `always_off`? Check `OTEL_TRACES_SAMPLER`.
5. Spans arrive but are split: context not propagated; look for orphan spans with `scripts/trace_tree.py`.
6. Duplicates: two instrumentations of the same library; enable debug logging (`logging.getLogger("opentelemetry").setLevel(logging.DEBUG)`) and list active instrumentors.

## Test instrumentation in CI

Assert spans and attributes with an in-memory exporter so coverage regressions fail the build:

```python
# test_telemetry.py
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

exporter = InMemorySpanExporter()
provider = TracerProvider()
provider.add_span_processor(SimpleSpanProcessor(exporter))
trace.set_tracer_provider(provider)       # once per test session

REQUIRED = {"gen_ai.operation.name", "gen_ai.request.model", "gen_ai.usage.input_tokens",
            "gen_ai.usage.output_tokens", "app.prompt.version"}

def test_answer_question_emits_complete_genai_span(fake_model):
    exporter.clear()
    answer_question("What is Acme?", model_client=fake_model)
    spans = {s.name: s for s in exporter.get_finished_spans()}
    chat = next(s for s in spans.values() if s.attributes.get("gen_ai.operation.name") == "chat")
    assert REQUIRED <= set(chat.attributes)
    assert "gen_ai.input.messages" not in chat.attributes      # content capture stays off
    assert len({s.context.trace_id for s in spans.values()}) == 1
```

The same gate on exported data: `python3 scripts/trace_tree.py export.jsonl --require-genai --fail-under 100 --fail-on-pii`.
