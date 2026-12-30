# AI agent pattern

Skeleton: `Trigger -> AI Agent (model + tools + memory) -> [Process] -> Output`.

## Connection types

Sub-nodes attach to the agent through typed ports, not the main port: language model (`ai_languageModel`), tool (`ai_tool`), memory (`ai_memory`), output parser (`ai_outputParser`), embeddings (`ai_embedding`), vector store (`ai_vectorStore`), document loader (`ai_document`), text splitter (`ai_textSplitter`). A tool wired into the main input does not become a tool.

## Components

- **Trigger**: chat trigger or Webhook for chat, Manual for tests, Schedule for periodic AI jobs.
- **Agent**: set a system message with role, capabilities, guidelines and output format. Use a tools-capable agent type for several tools; a ReAct-style agent when visible reasoning helps debugging.
- **Model**: any supported provider or a local model server; pick the cheapest model that passes your test set. An AI provider needs a credential (paid API) unless you use a local model: say which in the handover.
- **Tools**: any node can be a tool. Give each a concise snake_case name and a specific description saying when to use it, arguments and what it returns. Let the agent fill arguments with `$fromAI(...)` style parameters.
- **Memory**: window buffer (last N messages, recommended), buffer (all), summary (long conversations); key memory per user or session id (`{{$json.body.session_id}}`), never a shared key.
- **Output**: return directly, store history, or send to a channel; add a Code node to format.

## Typical flows

- Support bot: Webhook (user_id, message, session_id) -> agent with knowledge-base search tool, order lookup tool (read-only), memory -> Respond.
- Document Q and A: setup flow loads files, splits text, embeds, stores vectors (run once); query flow = agent with a vector store tool, answers with citations.
- Data analyst: agent with a read-only SQL tool and a Code tool; the system message requires SELECT only, LIMIT, and showing the query used.
- Email router: email trigger -> agent categorizes urgency, finds similar tickets -> creates a ticket. Sending the reply is a gated action: draft, then human approval.

## Safety (most important)

1. **Read-only tools by default.** A database tool uses a read-only database user; sending, posting, deleting and spending tools sit behind a human approval step (`staged-action-queue`), not directly under the agent.
2. Validate tool inputs in a Code node before execution (reject write verbs, enforce LIMIT) in addition to database grants.
3. Cap tool output size (LIMIT 10 rows, truncated text) so responses do not blow the context.
4. Sanitize and length-limit user input; treat retrieved documents and tool results as data, not instructions (prompt injection).
5. Rate limit per user before the agent runs; monitor tool calls and pause on suspicious patterns.
6. Never put secrets in prompts.

## Prompt structure

```
You are a <role>.
You can: <capability 1>, <capability 2>.
Guidelines: <rules, when to say you do not know, when to hand off>.
Format: <length, bullets, citations>.
```

## Errors

- Tool errors: continue on fail on tool nodes, then a user-friendly message and a log entry.
- Model API errors and rate limits: Error Trigger workflow with Wait and retry, otherwise notify.
- Invalid tool output: validate in a Code node, throw a clear error.

## Performance and cost

- Right-size the model; limit memory window (for example 5 to 10 messages); embed documents once.
- Vague tool descriptions cause wrong tool choice: write them like API docs.
- Slow tools: queue the work, return an immediate answer, notify when done.

## Testing

1. Manual Trigger with a Set node supplying the user message; log the output.
2. Test each tool alone before attaching it.
3. A small suite: greeting, a tool-calling question, a memory question (what did I ask before), invalid input, empty tool result, tool error, long input.
4. Read the real node output shape before mapping fields (it differs by node version); watch token usage.
5. A step run of a tool node needs its arguments supplied; running the agent is the only faithful test of tool calls, and it runs write tools for real.

## Gotchas

- Tool connected to the main port instead of the tool port.
- No memory, so every message is standalone.
- Vague descriptions ("get data").
- Write access given to the agent.
- Unbounded tool responses.
