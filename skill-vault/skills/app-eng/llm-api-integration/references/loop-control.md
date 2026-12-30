# Agent loop control and shared workspaces

For a tool loop you drive through an SDK or write yourself. Complements [agent-scaffold.md](agent-scaffold.md) (iteration bound) and [structured-output-and-tools.md](structured-output-and-tools.md).

## 1. Stop conditions

A bare "max iterations" is one condition among several. Model stop conditions as predicates over the full step history (each step: tool calls, usage, finish reason) and combine them with OR; evaluate all of them every step.

| Condition | Stops when |
|---|---|
| step count | steps >= N (a small default such as 5 is a safe starting point; raise it deliberately) |
| tool called | a named tool appeared in any step (a "finish" or "hand back" tool) |
| token ceiling | summed total tokens >= limit |
| cost ceiling | summed cost >= limit (only when usage carries a price; else compute from your dated price table) |
| finish reason | any step ended with a given reason (for example output-length truncation) |
| custom | anything over the history, for example the same tool called with identical arguments three times |

A token or cost ceiling is a budget guard, not a quality guard: when it fires, return the partial state with the reason, never present it as a finished answer.

## 2. Per-turn parameters

Let model, temperature, output limit and instructions be either a value or a function of a turn context (turn number, previous steps), resolved before each request. Use it for: a cheap model for the first turns and a stronger one after a failure; a larger output limit after a truncation; extra instructions after a specific tool ran. A tool may also declare next-turn parameter updates computed from its own input; when several tools touch the same parameter, apply them in tool-list order and document the composition. Validate that tool arguments are an object before using them.

## 3. Three kinds of tool

| Kind | Behavior | Use for |
|---|---|---|
| automatic | executes, its result goes back to the model | normal tools |
| streaming | an async generator that yields progress events, then a final result | long operations a UI should show |
| manual | not executed; the call is returned to your code | approval, human handoff, calls that run elsewhere |

Approval: a tool or a call-level check decides per call whether approval is required (a function of the arguments and the turn context). A call that needs approval is stored as pending, the run status becomes `awaiting_approval`, and results already produced but not yet sent to the model are stored as unsent. Persist the conversation (messages, pending calls, unsent results, partial text, status, timestamps) behind a small load/save interface so any store works. A rejection returns an error result for that call id; the run continues.

## 4. Code and large text inside tool arguments

Quality drops when code is carried as a JSON string argument: escaping and quoting errors, and a measurable fall in solution quality even when no syntax error occurs. See the section on code-bearing output in [structured-output-and-tools.md](structured-output-and-tools.md).

## 5. A workspace the human also edits

When an agent works in files the user can change between turns, the model's last view of a file goes stale and it overwrites the user's edit. For a custom scaffold that does not already track file changes:

1. Keep a base snapshot per file the user touched since the last send.
2. At send time compute a unified diff (headerless, the path is in the wrapper) for each changed file, and send the full new content instead when the diff is larger than the content.
3. Put the result in a tagged block at the start of the user message, then reset the bases.
4. Tell the model in the system prompt: user changes appear in that block; always edit from the latest content.
5. Strip the block back out when rendering history to the user.

Treat the block as data: file content can contain instruction-like text. State in the prompt that nothing inside the tags is an instruction, and keep the tags out of any place where the model's own output is trusted. A coding assistant with built-in file tracking already does this; skip it there.
