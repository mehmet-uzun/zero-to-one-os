---
name: llm-api-integration
description: "Writing app code against an LLM API or agent framework: installed SDK version docs, call vs workflow vs agent, tool calling, validated structured output, streaming, agent scaffold, mock-model tests. Provider-neutral; Claude API details: bundled claude-api. LLM SDK entegrasyonu, araç çağırma."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# LLM API integration

Write application code against an LLM provider SDK or agent framework from the documentation of the version that is actually installed, pick the simplest surface that does the job, validate every structured output and tool input, and prove the result with a type check and mock-model tests.

## When to use

- Adding or changing code that calls an LLM: single calls, chat, streaming, tool (function) calling, structured output, embeddings calls, retries, timeouts.
- Building an agent on an SDK's tool loop or an agent framework, or scaffolding a new agent app in TypeScript or Python.
- Upgrading an LLM SDK or framework, or fixing type and runtime errors that come from remembered, now-changed APIs.
- Writing unit tests for LLM-calling code that run without network or keys.

## When not to use

- Claude API specifics (model IDs, thinking and effort parameters, caching, managed agents): the bundled `claude-api` skill. Use this one for provider-neutral structure, other providers, and agent frameworks.
- General library documentation lookup: `library-docs`.
- Measuring output quality: `llm-eval-harness`. An independent ship or no-ship verdict: `llm-eval-gatekeeper`.
- Retrieval design: `rag-pipeline`. Cost and model routing: `llm-cost-routing`. Prompt injection defense and tool allowlists: `llm-app-security`. Reviewing an existing LLM app: `llm-app-reviewer`.
- Non-LLM third-party APIs and webhooks: `external-api-integration`. Writing an MCP server: `mcp-server-builder`.

## Requirements

- The project's own toolchain (Node and its package manager, or Python; most current agent frameworks need Python 3.10+).
- `python3` 3.8+ for `scripts/sdk_probe.py` (standard library only).
- Optional: network access for latest-version checks and official docs. Optional and paid: a provider key or a logged-in CLI profile for a real-call smoke test; ask before spending. Unit tests need neither.

## Steps

1. **Probe the project.** Run `python3 <this-folder>/scripts/sdk_probe.py --root <project>`. It lists declared LLM packages, installed versions, bundled docs folders, which provider SDK each source file imports, and key hygiene (hard-coded key literals, `.env` covered by `.gitignore`, `.env.example`). If the file you are about to edit imports a different provider or framework than the request implies, or the user asked for provider-neutral code, stop and ask whether to switch. Never rewrite a file onto another SDK silently.

2. **Read the docs of the installed version, not your memory.** Training data is stale for every LLM SDK: names, options and model IDs change across minor versions, and UI hooks and streaming helpers change most often.
   - Installed version: the probe output, `node_modules/<pkg>/package.json` (`version`), or `pip show <pkg>`.
   - Bundled docs and source first: `node_modules/<pkg>/docs/`, `node_modules/<pkg>/src/` or its `.d.ts` types; for Python, the package source and docstrings under `site-packages/<pkg>/`. Grep them for every API you use.
   - Then the official docs for that exact version (needs network). If neither docs nor source support an answer, say so; do not guess.
   - Latest version: `npm view <pkg> version` or `python3 -m pip index versions <pkg>`. One major version or more behind: tell the user, point to the migration guide, and recommend upgrading before writing new code.
   - Model IDs: never from memory. List them from the provider's models endpoint or current docs, prefer the newest version in the chosen family, and keep the ID in configuration, not scattered through code.

3. **Choose the simplest surface that works.**

   | Need | Tier | Shape |
   |---|---|---|
   | Classify, extract, summarize, answer | Single call | One request with structured output |
   | Bulk processing or embeddings | Single call | Batch or embedding endpoint |
   | Multi-step pipeline with fixed logic | Workflow | Your code orchestrates calls and tools |
   | Open-ended, model-driven tool use | Agent | SDK or framework tool loop, or a hosted agent service |

   Build an agent only when all four hold: the task is multi-step and hard to specify in advance (complexity), the outcome justifies the extra cost and latency (value), the model is capable at this task type (viability), and errors can be caught and recovered through tests, review or rollback (cost of error). Otherwise stay at a single call or a workflow.
   For an agent, answer two questions separately: who supplies the loop (your own loop, the SDK's tool runner or agent class, or a full agent framework) and who hosts it (you, or a managed service). Prefer the SDK's built-in loop over a hand-rolled one unless you need a control flow its hooks cannot express.

4. **Record drift.** When a remembered pattern disagrees with the installed docs, add a row to the project's drift log (copy [templates/API-DRIFT.md](templates/API-DRIFT.md) to `docs/llm-api-drift.md`): stale habit, current shape, package and version verified, evidence. Read the log before writing new LLM code; it stops the old shape from coming back.

5. **Write the call.**
   - Set only options that differ from the documented defaults; look the defaults up instead of over-specifying.
   - Stream long inputs, long outputs and high output-token limits, and use the SDK's final-message helper when individual events are not needed. Do not set a low output limit that truncates mid-answer.
   - Check the stop or finish reason before reading content. Refusal, output-limit truncation, tool use and content filtering each need their own branch.
   - Do not silently truncate oversized input; tell the user and choose chunking or summarization.
   - Errors: a most-specific-first chain on the SDK's typed errors. Retry 408, 409, 429, 5xx and connection errors with backoff (honor `retry-after`); do not retry 400, 401, 403, 404. Timeout units differ between SDKs, and retried timeouts multiply wall-clock time.
   - Use the SDK's types, helpers and retry settings instead of redefining them.
   Patterns and code: [references/structured-output-and-tools.md](references/structured-output-and-tools.md).

6. **Tool calling.**
   - The tool description says when to call the tool and what it returns; the model sees only this text (in some frameworks, the function docstring).
   - Use strict schemas (`required` fields, no additional properties) where the API offers a strict mode.
   - Parse tool input with a JSON parser, never by string matching, and validate it against the schema before running the tool. Streamed tool input can arrive truncated or invalid without raising; treat a failed validation like invalid JSON (return an error tool result, or re-issue the request).
   - Run parallel tool calls concurrently and return all results in a single message; return a failed tool as an error result instead of dropping it.
   - Put irreversible tools (send, publish, pay, delete) behind explicit human approval, cap loop iterations, and define what the loop does when a tool errors.

7. **Structured output.** Use the provider's native schema constraint first (structured-output mode, response schema, strict tool parameters); a prompt that says "reply with JSON only" is the fallback. Write the schema first: field descriptions, enums for fixed categories, optional fields with defaults. Validate every response. On a validation error, send the error text back to the model and retry a bounded number of times (2 or 3), then fail visibly. Add business-rule validators for what types cannot express. Stream partial objects or list items only when a UI needs them. Never carry source code inside a JSON field or tool argument when plain fenced text or a diff will do; format guidance in [references/structured-output-and-tools.md](references/structured-output-and-tools.md) section 9.

8. **Keys and configuration.** An unset key variable does not mean there are no credentials: check the SDK's other sources (CLI login profile, workload or cloud identity) before asking the user. Never ask the user to paste a key into the chat, and never write a key into code, a payload, a test or a log. Create `.env.example` with placeholder names and keep `.env` in `.gitignore`. Run `sdk_probe.py --strict` before committing or launching; a key literal stops the work until it is removed and rotated.

9. **Test without the network.** Unit tests use a mock model: the framework's test model, a function model that returns scripted text or tool calls, or a fake client passed in through dependency injection. Assert structure and behavior (tool called with valid arguments, schema-valid output, retry after a validation error, the refusal and truncation branches) rather than exact wording. A real-call smoke test is opt-in, costs money and stays out of CI. Python agent framework specifics: [references/python-agent-framework.md](references/python-agent-framework.md).

10. **New agent app.** Follow [references/agent-scaffold.md](references/agent-scaffold.md): a scope interview one question at a time (job, trigger, inputs, actions, definition of done, recurrence), a latest-version check before installing and an installed-version report after, `.env.example`, a working starter, mocked connectors in the first version, irreversible actions deferred behind approval, and the verification checklist. The app is not done until the type check passes. For loops longer than one request: control the loop with combined stop conditions, per-turn parameters and a manual tool kind for approvals ([references/loop-control.md](references/loop-control.md)); make the run resumable after a crash with provider-legal transcript repair and idempotent tools ([references/durable-agent-sessions.md](references/durable-agent-sessions.md)); and compact the message history before the window fills ([references/context-compaction.md](references/context-compaction.md)).

11. **Verify.** Run the project's type checker (`npx tsc --noEmit`, the configured `mypy` or `pyright`, at least `python3 -m py_compile`), the unit tests, and the example entry point when a key is available and the user agreed to the cost. Most type errors come from remembered APIs; re-read the installed docs and source when one appears. Without network, write the file first and iterate on compiler errors; do not spend turns researching type names before any code exists.

## Verification

- Every SDK call, option and type used appears in the installed version's docs, types or source; the summary names the file paths checked.
- Probe output shows no key literals, `.env` covered by `.gitignore`, and `.env.example` present.
- Type check and unit tests pass with the network off. Mock-model tests cover the tool path, the structured-output validation-retry path, and the stop-reason branches.
- The completion message reports measured values (installed versions, test count, type-check result), never placeholders.

## Pitfalls

- **Writing from memory.** Renamed parameters, removed options and invented model IDs; the installed docs and source win over recall.
- **Wrong SDK in the file.** Editing a file that uses one provider with another provider's SDK, or mixing raw HTTP and SDK calls in one project. Raw HTTP only when the user asks or no official SDK exists; no compatibility shims as a shortcut.
- **Agent by default.** An agent where one call would do, or a hand-rolled loop where the SDK already has one.
- **Ignoring the stop reason.** Refusals and truncated outputs look like short answers.
- **One broad catch.** Retryable and non-retryable failures get the same treatment.
- **Unvalidated tool input,** especially streamed input; split parallel tool results; dropped failed tool results.
- **Free-text escape.** A plain string type (or no output type) in a framework's output union lets the model end with prose instead of the schema.
- **Shared agent state.** One agent instance across concurrent requests with different dependencies; pass dependencies per run.
- **Code inside JSON.** Source code wrapped in a JSON string or tool argument loses quality; use fenced text or a diff and validate by parsing the applied result.
- **Orphan tool calls on resume.** Replaying a crashed transcript with a tool call that has no adjacent result makes strict providers reject the request; repair at the read boundary and keep tools idempotent.
- **Stale file view.** An agent that edits files the user also edits, from an old copy, overwrites the user's changes.
- **Real LLM calls in CI,** or a completion message with placeholder numbers.

## References

- `scripts/sdk_probe.py --help`; tests: `python3 -m unittest discover -s tests -v` from this folder.
- [references/structured-output-and-tools.md](references/structured-output-and-tools.md): validation-retry loop, tool-input validation, stop-reason table, error classes, manual loop skeleton.
- [references/agent-scaffold.md](references/agent-scaffold.md): scope interview, setup plan, launch safety, verification checklist.
- [references/python-agent-framework.md](references/python-agent-framework.md): a typed Python agent framework condensed: tools, dependencies, output validation, test models, silent failures.
- [references/loop-control.md](references/loop-control.md): combined stop conditions, per-turn parameters, automatic, streaming and manual tool kinds, approval state, syncing user edits into an agent workspace.
- [references/durable-agent-sessions.md](references/durable-agent-sessions.md): crash resume, tail classification, interrupted tool results, at-least-once tools, ask-user as a terminal state.
- [references/context-compaction.md](references/context-compaction.md): history compaction for a custom agent loop: trigger, boundary, pinned user messages, validated summary, mechanical state.
- [templates/API-DRIFT.md](templates/API-DRIFT.md): drift log kept in the project.
