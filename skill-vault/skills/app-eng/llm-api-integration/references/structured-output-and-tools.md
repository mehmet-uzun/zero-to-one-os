# Structured output and tool calling patterns

Provider-neutral patterns. Message shapes, field names and helper names differ between SDKs and versions: map each pattern onto the installed SDK's documented API before using it. Code is illustrative Python; the same logic applies in TypeScript.

## 1. Order of preference for structured output

1. **Native schema constraint** of the API: structured-output or response-schema mode, or a strict tool whose parameters are the output schema. The provider guarantees shape.
2. **SDK or framework helper** that validates against a typed model and retries (a typed `parse` helper, a framework's output type, a validation-and-retry wrapper library).
3. **Prompted JSON plus your own validation loop** (section 2). Fallback only, when the API has no schema support.

Schema design rules:

- Write the schema before the prompt: types, `required`, enums for fixed categories, `maxLength` where it matters.
- Give every field a description; the model reads it. "Price in USD without currency symbol" beats `price: float`.
- Optional fields get defaults, so a missing value is not a validation failure when absence is legitimate.
- Keep schemas shallow. A schema that fails validation on most responses is usually too strict or too deep; simplify before adding retries.
- Strict mode commonly requires `additionalProperties: false` and every property listed in `required`; check the installed docs.

## 2. Validation-feedback retry (fallback path)

Send the validation error back to the model and retry a bounded number of times, then fail visibly.

```python
from typing import Literal
from pydantic import BaseModel, Field, ValidationError

class Ticket(BaseModel):
    category: Literal["billing", "bug", "other"]
    summary: str = Field(description="One sentence, no personal data")
    urgent: bool = False

def extract_ticket(call_model, text: str, max_retries: int = 2) -> Ticket:
    """call_model(messages) -> str is your thin wrapper over the SDK call."""
    messages = [{"role": "user", "content": f"Classify this ticket as JSON matching the schema.\n<ticket>{text}</ticket>"}]
    for attempt in range(max_retries + 1):
        raw = call_model(messages)
        try:
            return Ticket.model_validate_json(raw)
        except ValidationError as err:
            if attempt == max_retries:
                raise  # surface it; do not return a half-valid object
            messages += [
                {"role": "assistant", "content": raw},
                {"role": "user", "content": f"That JSON failed validation:\n{err}\nReturn only corrected JSON."},
            ]
```

- Business rules that types cannot express (value ranges that depend on other fields, cross-field dates) go into a validator that raises with a message the model can act on.
- Do not catch validation errors broadly and continue with defaults; that hides a broken prompt or schema.
- Count retries in logs. A rising retry rate is a schema or prompt regression.

## 3. Validate tool input before running the tool

Model-produced tool arguments are untrusted data. Streamed tool input may be truncated (output limit hit mid-call) or invalid JSON, and some SDKs' tolerant parsers return a partial object instead of raising.

```python
import json
from jsonschema import Draft202012Validator

def run_tool_call(name: str, raw_input, tools: dict, approve) -> dict:
    tool = tools.get(name)
    if tool is None:
        return {"is_error": True, "content": f"UNKNOWN_TOOL: {name}"}
    try:
        args = raw_input if isinstance(raw_input, dict) else json.loads(raw_input)
    except json.JSONDecodeError as e:
        return {"is_error": True, "content": f"INVALID_JSON: {e.msg}"}
    errors = sorted(Draft202012Validator(tool.schema).iter_errors(args), key=str)
    if errors:
        return {"is_error": True, "content": "INVALID_INPUT: " + "; ".join(e.message for e in errors[:5])}
    if tool.irreversible and not approve(name, args):
        return {"is_error": True, "content": "DENIED: this action needs human approval"}
    try:
        return {"is_error": False, "content": tool.fn(**args)}
    except Exception as e:  # a failing tool is a result for the model, not a crash of the loop
        return {"is_error": True, "content": f"TOOL_ERROR: {type(e).__name__}: {e}"}
```

Rules:

- Parse with a JSON parser; never match on the serialized string (escaping of unicode and slashes varies between models).
- Check the stop reason before running tools: if the response stopped on the output limit, the last tool call may be incomplete.
- Return every result of a parallel batch in one message, in the shape the API expects; splitting them across messages teaches the model to stop calling tools in parallel.
- A failed tool returns an error result with `is_error` (or the API's equivalent); never drop it, or the model loses track of the call.
- Catch only the SDK's JSON or validation errors around parsing, not its typed API errors.

## 4. Stop and finish reasons

Names differ by provider (`stop_reason`, `finish_reason`, `status`); map them once in a helper.

| Meaning | Typical names | Action |
|---|---|---|
| Normal end | `end_turn`, `stop`, `completed` | Read content |
| Output limit hit | `max_tokens`, `length` | Output is truncated: raise the limit, stream, or continue; never parse a truncated JSON as final |
| Tool requested | `tool_use`, `tool_calls` | Validate and run tools, send results, loop |
| Refusal or filter | `refusal`, `content_filter`, `safety` | Do not parse content; surface the reason or use a documented fallback |
| Paused long turn | `pause_turn` and similar | Send the response back unchanged to let it continue |

Guard every optional detail field (refusal category, explanation): it is usually null unless the matching reason fired.

## 5. Error classes

| Class | Examples | Retry? |
|---|---|---|
| Rate limit | 429 | Yes, backoff, honor `retry-after` |
| Server and overload | 500, 502, 503, 529, connection reset, timeout | Yes, backoff with jitter, bounded attempts |
| Conflict or timeout | 408, 409 | Yes, bounded |
| Bad request | 400 (schema, parameter, model not allowed) | No: fix the request; log the message |
| Auth | 401, 403 | No: fix credentials or permissions |
| Not found | 404 (wrong model ID, wrong endpoint) | No: check the ID against the live model list |

Write the handler most-specific-first with the SDK's exception classes. One broad `except APIError` loses the retryable versus non-retryable distinction. SDK clients usually retry some of these already; know the default count before adding your own loop, or the attempts multiply.

## 6. Manual agent loop skeleton

Use the SDK's tool runner or agent class when it exists. Write the loop yourself only when you need control its hooks do not give.

```python
MAX_TURNS = 12

def agent_loop(client_call, messages, tools, approve):
    for turn in range(MAX_TURNS):
        resp = client_call(messages=messages, tools=[t.definition for t in tools.values()])
        messages.append(assistant_message_from(resp))      # append the full content, not only text
        reason = normalized_stop_reason(resp)
        if reason == "tool_use":
            results = [run_tool_call(c.name, c.input, tools, approve) for c in tool_calls(resp)]
            messages.append(tool_results_message(resp, results))  # one message for the whole batch
            continue
        if reason == "max_tokens":
            raise TruncatedOutput(turn)
        if reason == "refusal":
            return handle_refusal(resp)
        return final_text(resp)
    raise LoopLimitReached(MAX_TURNS)
```

- Append the assistant's full content blocks back to history, not only the text; some APIs carry state (tool calls, compaction or reasoning blocks) that must round-trip unchanged.
- Cap turns and, if available, a token or cost budget; stop with a clear error instead of looping.
- Decide per tool what happens on error: retry, fall back, or stop and surface it.

## 7. Streaming

- Prefer the SDK's stream helper that also returns the final assembled message; do not wrap event emitters in hand-made promises.
- Accumulate partial JSON for tool input and parse it only when the block ends; guard the parse.
- When a UI needs progressive structured output, stream partial objects or list items with a helper that yields validated partials; still validate the final object.
- Large output limits usually require streaming to stay under HTTP timeouts.

## 8. Things not to rebuild

- Typed request and response classes: import the SDK's types instead of declaring `interface ChatMessage`.
- Retries and timeouts: configure the client; per-request overrides exist in most SDKs.
- Token counting: use the provider's token-count endpoint or tokenizer for that model family; a different family's tokenizer gives wrong counts.

## 9. Code-bearing output (when the model must produce code or edits)

Structured output is the right default for data. It is the wrong container for source code: asking the model to put code inside a JSON field or a tool argument lowers the quality of the code, even with strict schema modes. Measured effects (author benchmarks on 2023-2024 models, so re-measure on your model before turning this into a hard rule): more syntax errors from quoting and escaping, and lower pass rates even for a model that made no syntax error, which points at extra formatting load rather than only syntax.

Principles for a code-edit output format:

- **Familiar:** a shape the model has seen a lot (a unified diff, a fenced block with a file name line, a search/replace block).
- **Simple:** no escaping, no line numbers or line counts (models are poor at them); interpret a hunk as "find these context and removed lines, replace with the context and added lines".
- **High level:** ask for whole-function or whole-block rewrites, not minimal line surgery. Larger hunks match the file less ambiguously, and diffs without this instruction produced 30-50% more failed edits in the source experiment. Lazy placeholders ("...rest of the method...") also drop when the format feels like data for a program.
- **Tolerant parsing:** apply edits flexibly (normalize whitespace and indentation, tolerate a missing comment line or a missing `+` marker, retry with smaller hunks). Turning tolerance off raised edit errors roughly nine-fold in that experiment. On a hunk that still fails, send the model the failure and ask for a corrected hunk, with a retry bound.
- **Validate after applying:** parse the result (compile, AST parse, tests). A misapplied edit that yields invalid code is an error, not a success.
- **Keep data and code apart:** if you need both an explanation and code, return the explanation as a field and the code as a fenced block next to it, or as a separate call.

Prompt hygiene: emotional pressure lines (a fictional tip, a disability, threats about truncated code) made scores worse in the same benchmark. Do not add them; measure any prompt folklore on your own eval before keeping it.
