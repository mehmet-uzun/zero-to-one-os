# Typed Python agent framework (Pydantic AI), condensed

A condensed guide to Pydantic AI, a typed Python agent framework. Everything here is version-sensitive: confirm each name against the installed package (`pip show pydantic-ai`, the source under `site-packages/pydantic_ai/`) before writing code. Model strings are shown as `'<provider>:<model-id>'`; take real IDs from the provider's current model list.

## Load one reference at a time

Framework skills work best with a task-family table: for each request, load only the one reference that matches, and a second one only when the task spans both. The families for this framework:

| Task family | What to read in the installed docs or source |
|---|---|
| Agent setup, output types, dependencies, run methods | Agent class, `output_type`, `deps_type`, `run` / `run_sync` / `run_stream` / `iter` |
| Tools and toolsets | `@agent.tool`, `@agent.tool_plain`, toolsets, tool server (MCP) clients |
| Advanced tools | approval, retries, `ModelRetry`, validators, timeouts, rich tool returns |
| Message history and multimodal input | `message_history`, history processors |
| Testing and debugging | test models, request inspection, run message capture |
| Multi-agent and graphs | delegation, hand-off, graph workflows |

## Core shapes

```python
from dataclasses import dataclass
from pydantic import BaseModel
from pydantic_ai import Agent, RunContext, ModelRetry

class SupportReply(BaseModel):
    message: str
    escalate: bool

@dataclass
class Deps:
    orders: "OrderStore"      # injected service, replaced by a fake in tests
    user_id: str

support = Agent(
    '<provider>:<model-id>',
    deps_type=Deps,
    output_type=SupportReply,
    instructions='Answer support questions. Escalate refunds over the policy limit.',
    retries=2,                 # bound retries on validation failures
)

@support.tool
async def recent_orders(ctx: RunContext[Deps]) -> list[dict]:
    """Return the user's five most recent orders (id, date, total)."""
    return await ctx.deps.orders.recent(ctx.deps.user_id, limit=5)

@support.output_validator
async def check_reply(ctx: RunContext[Deps], out: SupportReply) -> SupportReply:
    if len(out.message) > 1200:
        raise ModelRetry('Keep the reply under 1200 characters.')
    return out

result = support.run_sync('Where is my order?', deps=Deps(orders=store, user_id='u-1'))
print(result.output, result.usage())
```

- `@agent.tool` takes `RunContext` as its first parameter; `@agent.tool_plain` must not. Mixing them up fails at run time.
- The tool function's docstring is the tool description the model sees; a vague docstring is the usual reason a tool is never called.
- Dependencies are passed per run (`deps=`); they are not global. A tool that sees `None` means the run was started without `deps`.
- `ModelRetry` raised in a tool or output validator sends the message back to the model and counts against `retries`.
- Agents can also be defined from a YAML or JSON spec (`Agent.from_file(...)` in versions that support it): model, instructions and capabilities live in a reviewed config file instead of code.

## Testing without the network

```python
import pytest
from pydantic_ai import models, ModelResponse, TextPart
from pydantic_ai.models.test import TestModel
from pydantic_ai.models.function import FunctionModel

models.ALLOW_MODEL_REQUESTS = False   # any real request in tests now fails loudly

def test_reply_is_schema_valid():
    with support.override(model=TestModel()):
        result = support.run_sync('cancel my account', deps=Deps(orders=FakeOrders(), user_id='u-1'))
    assert isinstance(result.output, SupportReply)

def test_scripted_response():
    def scripted(messages, info):
        return ModelResponse(parts=[TextPart(content='{"message": "ok", "escalate": false}')])
    with support.override(model=FunctionModel(scripted)):
        result = support.run_sync('hi', deps=Deps(orders=FakeOrders(), user_id='u-1'))
    assert result.output.escalate is False
```

- `TestModel` produces automatically valid outputs and calls every tool once; inspect what the agent offered the model through its recorded request parameters (for example the function tools list).
- `FunctionModel` returns exactly what your function builds: use it to script tool calls, validation failures and retries.
- Always swap models with `agent.override(model=...)`; do not assign `agent.model` directly.
- To debug one failing run, wrap it in `capture_run_messages()` and print the captured messages when the run raises.

## Silent failures

| Mistake | Effect |
|---|---|
| `str` in the output union, or no output type | The model may end the run with free text instead of the schema |
| Model string without the provider prefix | Provider cannot be resolved |
| `history_processor=` (singular) | Wrong parameter name; the correct one is plural |
| Hook decorators repeating `on_` (`hooks.on.on_run_error`) | Wrong name; the `.on` namespace already implies it |
| One agent instance shared across concurrent requests with different dependencies | Cross-request leakage; pass `deps` per run |
| `asyncio.run(agent.run(...))` inside a running event loop (web handlers) | Runtime error; `await agent.run(...)` directly |
| Catching `ValidationError` broadly | Hides output failures that `ModelRetry` and `retries` would have fixed |

## Drift seen between published guides

Two published guides for this framework disagree on names, which is exactly the drift the installed docs resolve. Older material uses `result_type=`, `result.data` and `@agent.result_validator`; newer material uses `output_type=`, `result.output` and `@agent.output_validator`, and `instructions=` alongside or instead of `system_prompt=`. Check which names the installed version documents and record the answer in the project's drift log.

## Production notes

- Keys come from environment variables, never from `Agent(...)` arguments in code.
- Tools that mutate data (write to a database, send messages, take payments) require explicit confirmation before the agent may call them in production.
- Log the full message history of consequential runs for audit, with personal data redacted.
- Instrumentation for traces of runs, tool calls and model requests is available (OpenTelemetry-based); keep full payload capture off where prompts contain personal data.
- Delegation between agents is a tool that runs another agent; pass the parent's usage object so limits are shared.
