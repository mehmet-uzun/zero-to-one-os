# Python observability

Structured logs, a correlation ID on every line, a small set of bounded metrics, and traces across service boundaries, so a production problem can be located without shipping new code.

## Structured logging

JSON in production, human-readable locally. With structlog:

```python
import logging
import structlog


def configure_logging(level: str = "INFO", json: bool = True) -> None:
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer() if json else structlog.dev.ConsoleRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(getattr(logging, level.upper())),
        cache_logger_on_first_use=True,
    )
```

The standard `logging` module with a JSON formatter is equally valid; keep whichever the project already uses. Log event names as constants (`"order_created"`) and data as fields, not interpolated into the message.

| Level | Use for |
|---|---|
| `DEBUG` | Internal state while developing |
| `INFO` | Request and job lifecycle, business events |
| `WARNING` | Handled anomalies: retry, fallback, limit approaching |
| `ERROR` | Failures that need attention |

A user typing a wrong password is `INFO`, not `ERROR`. Never log secrets, tokens, full payment data or unnecessary personal data.

## Correlation ID

Take it from the incoming header or create one, bind it to the context, and pass it on outbound calls.

```python
import uuid
from contextvars import ContextVar

correlation_id: ContextVar[str] = ContextVar("correlation_id", default="")


async def correlation_middleware(request, call_next):
    cid = request.headers.get("X-Correlation-ID") or str(uuid.uuid4())
    correlation_id.set(cid)
    structlog.contextvars.bind_contextvars(correlation_id=cid)
    try:
        response = await call_next(request)
    finally:
        structlog.contextvars.clear_contextvars()
    response.headers["X-Correlation-ID"] = cid
    return response

# outbound: client.post(url, json=data, headers={"X-Correlation-ID": correlation_id.get()})
```

## Metrics

Track the four golden signals per service boundary: latency, traffic, errors, saturation.

```python
from prometheus_client import Counter, Gauge, Histogram

REQUEST_LATENCY = Histogram("http_request_duration_seconds", "Request latency",
                            ["method", "route", "status"])
REQUEST_COUNT = Counter("http_requests_total", "Requests", ["method", "route", "status"])
DB_POOL_IN_USE = Gauge("db_pool_connections_in_use", "Connections checked out")
```

- **Bounded label values only.** Use the route template (`/users/{id}`), never the raw path, user IDs, emails or free text; each distinct value is a new time series. Per-user questions go to logs or an analytics store; bucket by tier if needed.
- Record the error status in the same counter (`status="500"`) rather than a separate counter with exception messages as labels.

## Timing a block

```python
from contextlib import contextmanager
import time

@contextmanager
def timed_operation(name: str, **fields):
    start = time.perf_counter()
    try:
        yield
    except Exception as exc:
        logger.error("operation_failed", operation=name, error_type=type(exc).__name__,
                     duration_ms=round((time.perf_counter() - start) * 1000, 2), **fields)
        raise
    else:
        logger.info("operation_completed", operation=name,
                    duration_ms=round((time.perf_counter() - start) * 1000, 2), **fields)
```

## Tracing

OpenTelemetry: one `TracerProvider` configured at start-up with an exporter (OTLP), framework auto-instrumentation where available, and manual spans around meaningful units of work with low-cardinality attributes. The Python API still evolves: check the current OpenTelemetry Python documentation for the exact setup calls of the installed version.

## Checklist

- Logs are structured, levelled correctly and carry the correlation ID.
- Metrics have bounded labels and cover latency, traffic, errors and saturation.
- Observability code lives in middleware, decorators or context managers, not inside business logic.
- Alerts exist for the metrics that matter; a metric nobody alerts on is decoration.
- Integration tests assert that the key log events and metrics are emitted.
