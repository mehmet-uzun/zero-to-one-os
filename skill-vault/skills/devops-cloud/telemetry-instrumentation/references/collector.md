# OpenTelemetry Collector

A Collector between applications and the backend centralizes credentials, privacy enforcement, sampling and fan-out to several backends. Applications export OTLP to the local Collector; only the Collector knows backend endpoints and keys.

Use the contrib distribution (`otel/opentelemetry-collector-contrib` image or `otelcol-contrib` binary) for the attributes, redaction and tail sampling processors. Pin the version.

## Pipeline

```yaml
# collector.yaml
receivers:
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317
      http:
        endpoint: 0.0.0.0:4318

processors:
  memory_limiter:              # first: protects the Collector under load
    check_interval: 1s
    limit_percentage: 80
    spike_limit_percentage: 20

  attributes/privacy:          # drop content, hash identifiers (defense in depth)
    actions:
      - key: gen_ai.input.messages
        action: delete
      - key: gen_ai.output.messages
        action: delete
      - key: gen_ai.system_instructions
        action: delete
      - key: http.request.header.authorization
        action: delete
      - key: user.email
        action: delete
      - key: enduser.id
        action: hash

  redaction:                   # mask values that look like personal data or secrets
    allow_all_keys: true
    blocked_values:
      - '[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}'     # email
      - '\b(?:\d[ -]?){13,19}\b'                             # card-like numbers
      - 'Bearer [A-Za-z0-9._~+/-]{16,}'                      # bearer tokens
    summary: info

  tail_sampling:               # keep every error and slow trace, sample the rest
    decision_wait: 10s
    policies:
      - name: keep-errors
        type: status_code
        status_code:
          status_codes: [ERROR]
      - name: keep-slow
        type: latency
        latency:
          threshold_ms: 2000
      - name: sample-rest
        type: probabilistic
        probabilistic:
          sampling_percentage: 10

  batch: {}                    # last before export

exporters:
  otlp/traces:
    endpoint: traces-backend:4317
    tls:
      insecure: true           # only inside a private network; use TLS otherwise
  debug:
    verbosity: basic

service:
  pipelines:
    traces:
      receivers: [otlp]
      processors: [memory_limiter, attributes/privacy, redaction, tail_sampling, batch]
      exporters: [otlp/traces]
```

```bash
docker run --rm -p 4317:4317 -p 4318:4318 \
  -v "$PWD/collector.yaml:/etc/otelcol-contrib/config.yaml:ro" \
  otel/opentelemetry-collector-contrib:${OTELCOL_VERSION:?pin a version}
```

Validate before deploying: `otelcol-contrib validate --config=collector.yaml`.

## Processor notes

| Processor | Use | Watch out |
|---|---|---|
| `memory_limiter` | refuse data before running out of memory | always first in the list |
| `attributes` | `delete`, `hash`, `upsert`, `insert`, `extract` on span attributes | the `hash` action is a plain hash: fine as a second line of defense, not as anonymization of low-entropy IDs; HMAC in the app |
| `redaction` | mask values matching patterns, or drop keys not on an allowlist | regexes cost CPU on every attribute; keep the list short; `allow_all_keys: false` with `allowed_keys` is the strict mode |
| `transform` | OTTL statements to rewrite names or truncate values | test statements on sample data first |
| `tail_sampling` | decide per trace after seeing all its spans | needs all spans of a trace on one Collector instance; put a `loadbalancing` exporter keyed by trace ID in front when running several |
| `batch` | fewer, larger export requests | last processor |

## Sampling strategy

| Situation | Choice |
|---|---|
| Development, low traffic | `always_on`, no tail sampling |
| Production, no Collector | apps use `parentbased_traceidratio` with a ratio sized to budget; errors are sampled at the same ratio, which is the main drawback |
| Production with Collector | apps send 100% (or a generous ratio) to the Collector; tail sampling keeps errors, slow traces and a share of the rest |
| LLM apps | keep 100% of model and tool spans while traffic is modest; cost and token analysis needs complete data |

Metrics are not sampled; compute rates and latency percentiles from metrics, use traces for examples and diagnosis.

## Fan-out and secrets

- Several backends (a self-hosted store plus an optional hosted one): add exporters to the same pipeline.
- Backend credentials live only in the Collector's environment or secret mounts, referenced as `${env:BACKEND_TOKEN}` in the config, never in application code or images.
- A `debug` exporter with `verbosity: basic` in a temporary pipeline shows what arrives without storing it.
