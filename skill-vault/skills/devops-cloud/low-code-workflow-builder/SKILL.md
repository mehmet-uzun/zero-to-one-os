---
name: low-code-workflow-builder
description: "Design and build a new n8n workflow: pick a pattern (webhook, HTTP API, database, AI agent, scheduled), configure nodes, write expressions and Code node JS or Python, validate, build incrementally. TR: n8n akışı kur, düğüm ve ifade yaz."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Build an n8n workflow

Design and build n8n workflows from a request: choose one of five core patterns, configure nodes, write `{{ }}` expressions and Code node logic, validate, and grow the workflow in verified increments. Publishing or activating is the user's decision, never automatic.

## When to use

- A new n8n workflow, or a structural change to an existing one (webhook intake, API sync, database job, AI agent, scheduled report).
- Writing or fixing expressions, Code nodes (JavaScript or Python), IF, Switch, Merge or loop wiring.
- Validation errors on a node or a whole workflow.

## When not to use

- Operating a live instance (backup, activate, executions, promotion, debugging a failed run): use `low-code-workflow-ops`.
- Irreversible actions that should wait for human approval: stage them with `staged-action-queue` and keep this workflow to drafting and queueing.
- A single effect with no trigger and no reuse (copy these rows, one backfill): see "One-off tasks" below.

## Requirements

- An n8n instance, self-hosted is fine. Workflows are created as JSON through `n8n-cli` (see `low-code-workflow-ops`), the REST API, or the editor's import. Credentials are created in the n8n credential dialog, not in workflow JSON.
- Optional: a third-party n8n MCP server for node search and validation ([references/mcp-tools.md](references/mcp-tools.md)); everything here works without it.
- `python3` for `scripts/lint-workflow.py` (standard library only).

## Steps

1. **Pick the pattern** with the table below. Write the intended flow as one line: `trigger -> step -> step -> output`, plus the error path.
2. **Plan**: list nodes, data shape at each hop, credentials needed, failure behavior, and whether any step has an irreversible effect (then it needs the queue or an explicit human gate).
3. **Build the smallest first version** (see "Incremental building"): one trigger, at most two credentialed services. Prefer a Manual Trigger while testing, swap to the real trigger last.
4. **Configure nodes** minimal first, then add fields as validation or dependencies demand ([references/node-configuration.md](references/node-configuration.md)). Use native nodes before Code.
5. **Write expressions** per [references/expressions.md](references/expressions.md); Code nodes per [references/code-node-javascript.md](references/code-node-javascript.md) (default) or [references/code-node-python.md](references/code-node-python.md).
6. **Validate**: `python3 scripts/lint-workflow.py workflow.json`, then the editor or MCP validation, fixing errors first and warnings second ([references/validation.md](references/validation.md)). Usually 2 to 3 rounds.
7. **Trace the wiring**: follow each IF, Switch, Merge, loop and error branch from source to target; every requested side effect must sit on a wired branch.
8. **Run for real** on safe data (manual trigger, test recipient, test table) and read the actual output of the effect nodes. Only a run that exercised the path proves it.
9. **Hand over**: give the workflow id, the trigger URL if any (production URL, not the test URL), what was verified and what was not, and the activation decision to the user.

## Pattern selection

| Pattern | Use when | Skeleton | Detail |
|---|---|---|---|
| Webhook processing | an external system pushes events or forms | Webhook -> validate -> transform -> action -> respond | [patterns/webhook.md](references/patterns/webhook.md) |
| HTTP API integration | fetch or push to REST APIs, sync | Trigger -> HTTP Request -> transform -> action -> error handler | [patterns/http-api.md](references/patterns/http-api.md) |
| Database operations | sync, ETL, cleanup between stores | Schedule -> query -> transform -> write -> verify | [patterns/database.md](references/patterns/database.md) |
| AI agent | chat or tool-using assistant | Trigger -> AI Agent (model + tools + memory) -> output | [patterns/ai-agent.md](references/patterns/ai-agent.md) |
| Scheduled task | recurring reports, polling, maintenance | Schedule -> fetch -> process -> deliver -> log | [patterns/scheduled.md](references/patterns/scheduled.md) |

Start with the simplest pattern that solves the problem. Do not mix patterns without clear boundaries; split into sub-workflows instead.

## Building blocks

- **Triggers**: Webhook (instant), Schedule (cron or interval), Manual (testing), service or polling triggers.
- **Sources**: HTTP Request, database nodes, service nodes, Code.
- **Transform**: Set (Edit Fields), Filter, IF, Switch, Sort, Remove Duplicates, Aggregate, Split Out, Limit, Merge; Code only when these cannot express it.
- **Outputs**: HTTP Request, database, messaging, storage.
- **Errors**: Error Trigger workflow, Stop and Error, per-node continue-on-fail or error output.

## Data flow shapes

```
Linear:     Trigger -> Transform -> Action
Branching:  Trigger -> IF -> [true path] / [false path]
Parallel:   Trigger -> [A] -> Merge <- [B]
Batch loop: Trigger -> Split in Batches -> Process -> back to loop until done
Errors:     Main flow, plus a separate workflow starting with Error Trigger
```

## Workflow rules

1. Zero items end a branch: downstream nodes do not run. Trust that default. Only when an outcome is mandatory even for empty input (a digest must still send) set "Always Output Data" on every node that can emit zero items before the effect, not on the formatter or notifier. It then yields one item with empty json `{}`, so the next Code node must treat empty-json items as zero rows.
2. A node that receives many items but must act once (summary message, report, shared lookup) needs "Execute Once". Duplicate notifications usually mean it is missing.
3. Pick the control-flow primitive deliberately: per-item loop with side effects is Split in Batches (batch size 1); drop non-matching items with Filter; two exclusive paths that both do work use IF with both outputs wired; many exclusive paths keyed by a value use Switch. A Filter or IF only selects items: the requested side effect still needs an action node on the matching path.
4. Input and output indices are zero-based.
5. Free-text fields (amounts, dates, priorities, intents) must be normalized before comparing ("1.5k", "in three weeks", currency symbols, ranges), and every classifier needs an explicit fallback bucket.
6. Inserting a write, create or send node in the middle of a chain replaces the payload with that node's API response. Branch it in parallel, move it upstream of the data producer, or have the next node reference the data node explicitly (`$('Data Node').item.json`).
7. Polling triggers re-deliver every still-matching item if the cursor resets (node recreated or renamed). When the action creates records, make each item processed once: filter to unprocessed items AND mark each handled after the record exists (mark read, move out of the watched folder, or label only if the trigger's query excludes that label), or look the id up in a table before creating and insert it after the create succeeds. Mark after the write: a rare duplicate is better than a lost item.
8. Inside an AI agent's sub-nodes or after fan-in (IF, Switch, Merge) `$json` may be unsafe; reference the source node explicitly. Never use `.first()` for per-item data in a multi-item flow: it always reads item 0.
9. Per-item upstream values: `$('Node Name').item.json.field`.
10. Never hardcode credentials, tokens or fake keys in parameters. Use the credential system; leave unresolved credentials for the user to attach.
11. Use unspecified values as placeholders to fill in later (recipient, channel, URL), but keep real values the user gave. Do not stop to ask for setup details before the first build.
12. Name nodes descriptively; give AI tool nodes concise snake_case action names without the service prefix (`get_email`, not `gmail_get_email`).

## Incremental building

- First version: one trigger and at most two credentialed services (an AI provider counts). Not a throwaway demo: a working part of the real request.
- State the goal, what this version does, and what comes next (Done/Next roadmap). Mark an outcome done only after execution evidence.
- Extend only after a successful real (not simulated) run of the current version covering every path added or changed. A saved workflow, a static validation pass, pinned data or the user's say-so is not that evidence. Repair failures before extending. Then wait for the user's go-ahead for the next increment.
- If the user gave a complete specification (an explicit node list, an attached workflow, a full step sequence) or asks to build everything now, build it in one pass. If the user declines setup or testing twice, finish the scope and say which parts are untested.
- A simulated or mocked check is reported as simulated, never as end-to-end success.
- If the same approach fails twice, stop and change approach or report the blocker.

## One-off tasks

A request is a one-off when the deliverable is a state change on bounded existing data (copy these rows, migrate, backfill, clean up) with no trigger, schedule or reuse wording ("when", "every", "whenever"). When in doubt treat it as reusable.

1. Prefer a single direct node execution if the whole effect is one node call on data already at hand.
2. Otherwise build with a Manual Trigger only (a one-off is never activated) and run it live once; the run itself is what was requested.
3. Read back the effect node's real input and output and, if cheap, the destination. Check each write node got the intended data, not an upstream API response. Report only numbers you read.
4. Ask whether to keep or delete the workflow afterwards; never delete without asking.

## Error workflows

n8n has no global error workflow: set the "Error Workflow" in each target workflow's settings to the id of a separate, published workflow whose first node is an Error Trigger. Build and publish the error workflow first, then reference its real id (never a name or placeholder). Do this after the main workflow is live and the user wants it. Error workflows are per target workflow and should notify, not retry blindly.

## Reference shapes

- Webhook production URL is `<instance>/webhook/<path>`, the test URL uses `/webhook-test/<path>`. Form Trigger lives under `/form/`, not `/webhook/`. A Chat Trigger has no end-user URL unless made public.
- Output shapes of AI nodes differ by node version (text may be under `output[0].content[0].text`, `message.content`, or an array of content blocks with text at `content[0].text`). Read the real output of a test run before mapping fields.
- Sub-workflows: a workflow starting with Execute Workflow Trigger and an explicit input schema, called by an Execute Workflow node by id. Split large flows this way only when parts are reusable or independently testable.
- Data Table column names are normalized to snake_case; read the table schema before use. Query tables with targeted filters and small limits, not full pulls; a zero-row result is evidence about the filter (case-sensitive equals on free text) before it is evidence about missing data.
- Periodic digests must read the period's rows back from where the workflow logs them, and be driven by the schedule or a stored last-sent timestamp, not by a weekday check.

## Verification

- `python3 scripts/lint-workflow.py workflow.json` exits 0 (errors fixed, warnings consciously accepted).
- Each branch traced; each requested effect present on a wired path.
- At least one real run of the changed path, with the effect nodes' actual output read back (`n8n-cli execution get <id> --include-data` or the editor).
- Webhook workflows tested with `curl` against the test URL before switching to production.
- Anything not exercised is listed as "not verified".

## Pitfalls

- Reading webhook fields at `$json.field` instead of `$json.body.field`.
- `{{ }}` inside Code nodes, or a Code node that returns nothing or the wrong shape.
- Expressions stored without the leading `=` in JSON, so they render as literal text.
- Calling a build or save a verified workflow.
- SQL built by interpolating expressions into the query string (use parameters).
- Unbounded queries, no batching, no rate-limit pause on large API loops.
- Overlapping scheduled runs on a long job; no timezone set on schedules.
- Giving an AI agent write access to a database or sending tools without a human gate.
- Publishing or activating without being asked.

## References

- Patterns: [webhook](references/patterns/webhook.md), [HTTP API](references/patterns/http-api.md), [database](references/patterns/database.md), [AI agent](references/patterns/ai-agent.md), [scheduled](references/patterns/scheduled.md)
- [references/expressions.md](references/expressions.md), [references/code-node-javascript.md](references/code-node-javascript.md), [references/code-node-python.md](references/code-node-python.md)
- [references/node-configuration.md](references/node-configuration.md), [references/validation.md](references/validation.md), [references/mcp-tools.md](references/mcp-tools.md)
- `scripts/lint-workflow.py`, `assets/webhook-to-notify.json` (valid example)
