# Oversized tool results: preview, pointer, spill

## Where cuts happen

A tool result can be cut in several places. Know which ones leave a copy of the original.

| Site | Where | Original kept? | In the recorded result? |
|---|---|---|---|
| 1 | executor, per-tool or global cap, before the result object is built | yes, in the spill file | recorded already cut |
| 2 | per-turn aggregate budget after parallel calls | yes, in the spill file | recorded already cut |
| 3 | a post-processor applied when building the message for the model, often a smaller per-agent cap | no | recorded before the cut, so the record holds the full body |

Consequences: the record is not a second copy of what spill holds at sites 1 and 2 (it holds the same preview), so do not delete spill in favour of the record. At site 3 the record is the only copy: give that cut a footer with a `(turn, tool_call_id)` handle and an in-process recovery tool. If the record is switched off or the handle cannot be resolved, degrade to a plain "N chars cut" marker; never make the recovery path load-bearing.

## Preview algorithm

Inputs: body, cap (characters), tool name, reader tool name, store directory, shape.

1. If `len(body) <= cap`, return it unchanged.
2. Compute the spill path from `sha256(tool + "\0" + body)[:16]`; write only if absent (atomic write: temp file then rename).
3. Build the footer, for example `[output truncated: N chars total; full text: <path>; read it with <reader> if the elided part is needed]`.
4. Budget = cap minus footer minus gap marker. If the budget is not positive, return the footer cut to the cap.
5. Shape `head`: first `budget` characters. Shape `middle`: about half the budget from the start, the rest from the end, joined by `... N chars elided ...`.
6. Result = preview + footer. Assert `len(result) <= cap`.

Shape selection: tag each tool as ranked (results ordered by relevance) or sequential. Ranked uses `head`, everything else `middle`. Offer `auto`, `head` and `middle` as a setting so an A/B can force one shape per arm; nothing else in the pipeline should read it.

Why the tail matters: a test run states its verdict in the last lines, a build in its last error, a script in its exit status. A head-only cut removes the lines the tool was called for, and the model then spends a turn reading the file to get them back. Offline check: label the load-bearing lines of several real outputs (head, middle, tail) and report what survives each shape at several caps; fail the script if `middle` does not beat `head` on tail recall.

Do not use the preview for a tool whose caller needs a valid structured result; have that tool paginate (cursor, limit) itself and whitelist its own output from post-processor caps so its continuation pointer is not cut off.

## Aggregate budget

After the gather of a parallel batch:

1. Sum the sizes. If under budget, done.
2. Spill and preview the largest results first with a smaller per-result cap until the sum fits.
3. Only then truncate anything else.

Add a test that calls the enforcing function through the real executor path. A budget function that nothing calls is the common failure.

## Spill store location and protection

Put the store in one root outside every directory the agent can write: an environment-configured directory, else a run directory, else a per-user temp directory. Expose it under a canonical path that is a sibling of the workspace, outputs and inputs, not a child of the workspace.

| Backend | What protects the store |
|---|---|
| Namespace sandbox with bind mounts | read-only bind of the root at the canonical path; no overlap with writable binds, so bind ordering stops mattering |
| Container reusing the task container's mounts | cannot mount; ownership does the work: model commands drop to an unprivileged uid and only workspace and outputs are handed to it, so the store is unwritable. Test that the store is never added to the writable-prepare call |
| Native (no isolation) | nothing structural; keep lexical guards on every write path (file tools, shell redirects and copies, grep and glob excludes) |
| Remote backend | advertise no path |

Rules:

- One predicate decides "is this a spill path", keyed to the real root; no hardcoded directory name checked in several places. Any standalone script that runs where the shared module is not importable carries a copy, cross-checked against the authority by a test under several root configurations.
- Write refusal falls out of path authorization: the store is in no write root. Reads are authorized explicitly, like inputs.
- Isolation between conversations: authorize only this conversation's scope plus stores this process created (a sub-agent's spill path can come back in a fan-in report). A uid in the root name separates accounts but is not a permission boundary.
- Cleanup removes only directories this process created. Assumption: one conversation per process; a server multiplexing sessions cleans up per scope.
- Verify end to end on each backend you ship: a model command can read the store and cannot write it. Unit assertions over mount arguments are not enough.

## Footer text

Keep it short, imperative and truthful: how much was cut, where the full text is, which tool reads it, and when to bother. Do not tell the model to "re-run with a focused query" when it could simply fetch the rest.
