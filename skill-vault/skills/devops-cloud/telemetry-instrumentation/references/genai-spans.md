# GenAI spans

Model, embedding, tool and agent calls follow the OpenTelemetry GenAI semantic conventions. They are still in development status: attribute names have changed between releases (`gen_ai.system` became `gen_ai.provider.name`; prompt and completion events became the opt-in `gen_ai.input.messages` and `gen_ai.output.messages` attributes). Pin the convention version your instrumentation libraries emit, record it in the service README, and use the instrumentation's documented switch (often `OTEL_SEMCONV_STABILITY_OPT_IN`) when migrating.

## Span shapes

| Operation | Span name | Kind | Key attributes |
|---|---|---|---|
| Chat or completion | `chat {model}` / `text_completion {model}` | CLIENT | operation, provider, request and response model, usage tokens, finish reasons |
| Embeddings | `embeddings {model}` | CLIENT | operation, provider, request model, input tokens |
| Tool execution | `execute_tool {tool name}` | INTERNAL | `gen_ai.tool.name`, `gen_ai.tool.call.id`, `gen_ai.tool.type` |
| Agent run | `invoke_agent {agent name}` | INTERNAL (CLIENT for remote agents) | `gen_ai.agent.name`, `gen_ai.agent.id`, conversation ID |
| Retrieval | `retrieve {index}` (application span) | INTERNAL or CLIENT | `app.retrieval.top_k`, `app.retrieval.results`, `db.system.name` when a vector database is called |

Parent-child structure for an agent request: entry point span, then `invoke_agent`, under it alternating `chat` and `execute_tool` spans, with retrieval and HTTP or database spans under the tools.

## Attributes

Defined by the conventions:

| Attribute | Type | Requirement | Notes |
|---|---|---|---|
| `gen_ai.operation.name` | string | required | `chat`, `text_completion`, `generate_content`, `embeddings`, `execute_tool`, `invoke_agent`, `create_agent` |
| `gen_ai.provider.name` | string | required | use the well-known value for the provider; older versions used `gen_ai.system` |
| `gen_ai.request.model` | string | required when known | model name as requested |
| `gen_ai.response.model` | string | recommended | model that actually answered (aliases resolve to versions) |
| `gen_ai.response.id` | string | recommended | provider's response ID, joins with provider logs |
| `gen_ai.response.finish_reasons` | string[] | recommended | `stop`, `length`, `tool_calls`, content filter reasons |
| `gen_ai.usage.input_tokens` | int | recommended | prompt tokens, including cached ones unless reported separately |
| `gen_ai.usage.output_tokens` | int | recommended | completion tokens |
| `gen_ai.usage.cache_read.input_tokens`, `gen_ai.usage.cache_creation.input_tokens` | int | when reported | defined only in recent convention versions; confirm in the attribute registry of the version you pin, otherwise use the `app.` fallback below |
| `gen_ai.request.max_tokens`, `gen_ai.request.temperature`, `gen_ai.request.top_p` | number | recommended when set | request parameters |
| `gen_ai.conversation.id` | string | when available | groups turns of one conversation |
| `gen_ai.tool.name`, `gen_ai.tool.call.id`, `gen_ai.tool.type` | string | tool spans | |
| `gen_ai.agent.name`, `gen_ai.agent.id` | string | agent spans | |
| `error.type` | string | on error | exception class or provider error code (`rate_limited`, `timeout`) |
| `server.address`, `server.port` | string, int | recommended | endpoint host |
| `gen_ai.input.messages`, `gen_ai.output.messages`, `gen_ai.system_instructions` | JSON | opt-in only | content; off by default (see privacy) |

Application namespace (not in the conventions; keep the prefix consistent):

| Attribute | Example | Purpose |
|---|---|---|
| `app.llm.cost_usd` | `0.00213` | cost of this call from a versioned price table |
| `app.llm.usage.cache_read_tokens` | `1800` | cached input tokens, if your convention version has no attribute for it |
| `app.prompt.id`, `app.prompt.version` | `support-answer`, `14` | which prompt template produced the call |
| `app.retrieval.top_k`, `app.retrieval.results` | `8`, `5` | retrieval shape without content |
| `user.id` | HMAC of the user ID | follow one user without storing who they are |
| `session.id` | opaque session ID | follow one session |

`service.version` on the resource ties every call to a deployment; together with `app.prompt.version` a quality or cost change can be traced to a release or a prompt edit.

## Model call (Python, manual)

Use the provider's or framework's OpenTelemetry instrumentation when it exists and add only the application attributes in a parent span or via the current span. Manual instrumentation for a client without one:

```python
import hmac, hashlib, os, time
from opentelemetry import trace, metrics
from opentelemetry.trace import SpanKind, Status, StatusCode

tracer = trace.get_tracer("acme.llm")
meter = metrics.get_meter("acme.llm")
token_usage = meter.create_histogram("gen_ai.client.token.usage", unit="{token}")
op_duration = meter.create_histogram("gen_ai.client.operation.duration", unit="s")

PRICES_PER_MTOK = {"acme-large-2": (3.00, 15.00)}   # input, output; versioned with the code
_SALT = os.environ["TELEMETRY_ID_SALT"].encode()      # secret, from the secret store

def pseudonym(value: str) -> str:
    return hmac.new(_SALT, value.encode(), hashlib.sha256).hexdigest()[:16]

def chat(client, model, messages, *, prompt_id, prompt_version, user_id, session_id, **params):
    attrs = {"gen_ai.operation.name": "chat", "gen_ai.provider.name": "acme", "gen_ai.request.model": model}
    with tracer.start_as_current_span(f"chat {model}", kind=SpanKind.CLIENT, attributes=attrs) as span:
        span.set_attribute("app.prompt.id", prompt_id)
        span.set_attribute("app.prompt.version", prompt_version)
        span.set_attribute("user.id", pseudonym(user_id))
        span.set_attribute("session.id", session_id)
        for k in ("max_tokens", "temperature", "top_p"):
            if k in params:
                span.set_attribute(f"gen_ai.request.{k}", params[k])
        start = time.monotonic()
        try:
            resp = client.chat(model=model, messages=messages, **params)
        except Exception as e:
            span.set_attribute("error.type", getattr(e, "code", type(e).__name__))
            span.record_exception(e)
            span.set_status(Status(StatusCode.ERROR))
            op_duration.record(time.monotonic() - start, {**attrs, "error.type": type(e).__name__})
            raise
        usage_in, usage_out = resp.usage.input_tokens, resp.usage.output_tokens
        span.set_attribute("gen_ai.response.model", resp.model)
        span.set_attribute("gen_ai.response.id", resp.id)
        span.set_attribute("gen_ai.response.finish_reasons", [resp.finish_reason])
        span.set_attribute("gen_ai.usage.input_tokens", usage_in)
        span.set_attribute("gen_ai.usage.output_tokens", usage_out)
        price = PRICES_PER_MTOK.get(resp.model)
        if price:
            span.set_attribute("app.llm.cost_usd", (usage_in * price[0] + usage_out * price[1]) / 1e6)
        metric_attrs = {**attrs, "gen_ai.response.model": resp.model}
        token_usage.record(usage_in, {**metric_attrs, "gen_ai.token.type": "input"})
        token_usage.record(usage_out, {**metric_attrs, "gen_ai.token.type": "output"})
        op_duration.record(time.monotonic() - start, metric_attrs)
        return resp
```

The client and response field names are placeholders; map them to the SDK in use.

## Tool and agent spans

```python
def run_tool(tool, call_id, arguments):
    with tracer.start_as_current_span(f"execute_tool {tool.name}", attributes={
        "gen_ai.operation.name": "execute_tool",
        "gen_ai.tool.name": tool.name,
        "gen_ai.tool.call.id": call_id,
        "gen_ai.tool.type": "function",
    }) as span:
        result = tool.run(**arguments)          # arguments and result are content: not recorded
        span.set_attribute("app.tool.result_size", len(str(result)))
        return result

def run_agent(agent, task, conversation_id):
    with tracer.start_as_current_span(f"invoke_agent {agent.name}", attributes={
        "gen_ai.operation.name": "invoke_agent",
        "gen_ai.agent.name": agent.name,
        "gen_ai.conversation.id": conversation_id,
    }):
        return agent.loop(task)                 # chat and execute_tool spans nest inside
```

## Streaming

- Start the span before the request, keep it current while the stream is consumed, end it after the last chunk or on cancellation.
- Record time to first token as an attribute (`app.llm.time_to_first_token_ms`) or as a span event; total duration is the span duration.
- Usage often arrives in the final chunk, sometimes only when the request asks for it (a "include usage" stream option); without it, usage attributes stay empty and coverage checks flag the span.
- A consumer that stops early must still end the span (use `try/finally`).

## Cost

- Compute from tokens and a price table checked into the code with a date; prices change and cached or batch tokens are priced differently.
- Alternatively let the backend compute cost from model and tokens; then do not also set `app.llm.cost_usd`, or the two will disagree.
- Aggregate cost by `app.prompt.id`, `gen_ai.request.model`, route and tenant in the backend, not by user.

## Content capture and privacy

Default: no prompts, completions, system instructions, tool arguments or tool results in telemetry. When debugging needs content:

1. Enable it explicitly and temporarily, in non-production first (instrumentations usually expose a flag such as `OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT=true`).
2. Redact before the value is set: emails, phone numbers, card numbers, keys and tokens, free-text personal data; truncate large values.
3. Enforce in the Collector as well (delete or hash the content attributes for production pipelines), see [collector.md](collector.md).
4. Restrict access and retention on the backend project that holds content.
5. Never put API keys or authorization headers in attributes or logs; mask them in error messages before recording exceptions.

## Instrumentation checklist per call site

- [ ] span exists with the right name and kind
- [ ] operation, provider, request model set before the call
- [ ] response model, response ID, finish reasons, input and output tokens (and cached input tokens when reported) set after the call
- [ ] error path sets `error.type`, records the exception, status ERROR
- [ ] prompt ID and version, cost, hashed user ID, session or conversation ID
- [ ] no content attributes unless explicitly enabled and redacted
- [ ] token usage and duration metrics recorded with low-cardinality attributes
