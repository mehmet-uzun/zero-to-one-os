# Durable agent sessions: resume after a crash

For an agent that runs longer than one request, or on a worker that can die mid-run. The durable checkpoint is the message transcript, rewritten after every message, turn and tool boundary. Resume means turning a crash-truncated transcript back into one the provider accepts, without re-running finished work and without letting the agent answer its own question.

## 1. Provider invariant

Strict providers reject a history in which an assistant message with tool calls is not followed by one contiguous result per call. Every resume path must restore this invariant at the read boundary, not in storage.

- Keep the stored transcript append-only (an audit trail). Repair a copy at read time and send the copy to the model.
- A healthy transcript is returned unchanged (same object), so a no-op repair is provably byte-identical.
- Run the same repair again after any context transform (summarize, mask, trim) that rebuilds the history from the raw store; otherwise a transform silently reintroduces the orphan.

## 2. Classify the tail

First drop the incomplete suffix: assistant frames that ended with `aborted`, `length` or `error`, frames with an error message, and empty assistant frames (no text, no thinking, no tool call). Keep a frame whose stop reason is a normal `stop`: the worker may have died after checkpointing it but before marking the run finished, and stripping it would re-run a finished answer.

| Tail after the drop | Meaning | Action |
|---|---|---|
| empty | nothing ran | start with the original prompt |
| `user` | prompt recorded, no assistant turn completed | continue |
| `toolResult` | a tool committed, next model turn never finished | continue (exception below) |
| `assistant` with tool calls, no results | died during tool execution | continue after synthesizing interrupted results (section 3) |
| `assistant`, no tool calls, non-empty | the model had already stopped | already complete |
| unknown trailing role | custom frame | cut back to the longest prefix ending in `user` or `toolResult` |

Unknown or future content blocks (image, audio, custom) count as content, never as empty: deleting evidence you do not understand is the unsafe direction in crash recovery. A text block counts as empty only when its payload is a string that trims to nothing; a missing or malformed payload is preserved.

Exception: a trailing successful `ask_user` result (and any other tool that by design ends the run after a side effect) is a terminal state. Scan the whole trailing run of tool results, so a batch where it was issued together with another tool is still caught. The run settles as complete and waits for the human; a takeover worker must not continue the agent past that gate. An erroring `ask_user` is an ordinary tool result the model recovers from.

## 3. Interrupted results

For every tool call id with no result anywhere in the context, synthesize one error result: same call id and tool name, `isError: true`, body such as `{"ok": false, "error": "interrupted", "message": "This tool call was interrupted before a result was recorded."}`. Also repair the middle of the history, not only the tail: parallel tools can finish while an aborted frame unwinds, leaving `assistant(A,B), result(A), assistant(aborted), result(B)`. Move each existing result next to its owning call in call order, drop the incomplete unwind frame, drop duplicate receipts (keep the first verbatim), and synthesize only the genuinely missing ones.

Persist abort receipts through the same fenced storage path as normal messages. If the write fails because the run lost its lease (another worker took over), stop writing and let the new owner repair; do not treat it as an ordinary failure.

## 4. At-least-once tools

The repair makes tool execution at-least-once: a tool that ran but whose result was never stored will be re-issued by the model. Therefore every tool with a side effect must be idempotent.

- Derive ids from stable inputs (an outline entry, a request key), never mint a fresh random id inside the tool.
- Write with an upsert on the natural key instead of insert.
- For tools that cannot be idempotent (send, pay, publish), require an approval step that records a decision id before the call, and check that id on retry.
- A tool call's persistence transaction carries the call's abort signal and rejects the commit when the signal fired: a call aborted mid-flight must not commit after the run was declared interrupted.

## 5. Ask-user as a terminal state

An "ask the user" tool validates its input (non-empty question, options with non-empty unique ids, labels present), returns the full question envelope in its result, emits a durable question event, and ends the run. The user's answer arrives as the next ordinary message that requeues the conversation. The agent never answers its own question and never continues after the tool succeeded.

## 6. Tests

Mock-model tests, no network:

1. Transcript ending in an assistant frame with two tool calls and no results: resume reports both ids, the model view contains two interrupted results, stored transcript unchanged.
2. `assistant(A,B), result(A), assistant(aborted), result(B)`: the model view has contiguous results and no aborted frame.
3. Tail with a successful `ask_user`: resume reports already complete and makes no model call.
4. Tail ending in an empty assistant frame: dropped, then classified by what is left.
5. A tool run twice with the same input leaves one record, not two.
