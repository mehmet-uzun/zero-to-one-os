# Compacting message history in your own agent loop

For an LLM application that owns its message list (a custom agent loop, a chat product, a long-running worker). Not for a coding assistant's own session handoff. The persisted transcript never changes; compaction only changes what is sent to the model.

## 1. When to compact

Trigger at `min(threshold x context window, absolute cap)`; start with 80% and a cap around 250k tokens. The cap exists because quality and latency degrade well before the nominal limit of a very large window. Unknown window: assume a conservative default (128k) rather than the maximum. Make the threshold a per-model setting.

Signal: the provider's reported usage when it exists, else `characters / 4` over the serialized messages. Also treat a provider "context length exceeded" error as a compaction trigger (match the several phrasings in use) instead of surfacing it; a context-overflow error is not retryable without changing the request.

## 2. What stays verbatim

- The newest slice, sized as a token budget (about a quarter of the trigger), not a turn count: one huge tool loop must not starve the working set.
- Boundary choice: the earliest user-turn start whose suffix fits the budget. If the newest turn alone exceeds it, cut at an assistant-iteration boundary inside that turn, keeping at least the latest assistant step. Never let a tool result head the outbound view.
- User messages: pin the first one whole (the mandate and standing constraints), then fill backwards from the newest with a budget of roughly 8% of the trigger (bounded 2k to 20k tokens). Never drop the newest user message even if it alone exceeds the budget: clip it. State how many middle messages were omitted so the gap is visible.

## 3. The summary

One non-tool call, with an output budget large enough that a reasoning model's thinking does not consume it (start near 16k). Sections, in order: primary request and intent (including standing constraints), key concepts and decisions with their reasons, artifacts and files, errors and fixes (including user corrections), all user messages, pending tasks, current work, next step. Rules for the prompt: do not carry file contents as truth (note that a file was read; re-read it when needed), be concrete (paths, names, ids).

Render the span for the summarizer compactly: clip each tool result hard (about 400 characters; stale file reads are better re-read), clip tool arguments, and when the render exceeds its budget drop the oldest lines first.

The transcript ends on a raw tool result, so the model tends to continue the session in its own voice instead of summarizing it. Defend against that: delimit the transcript, then restate the instruction after it, in bold, with the exact first line to start from.

On repeated compaction the previous summary heads the new span and is folded in.

## 4. Validate before accepting

"Not empty" is too low a bar for the only memory of dozens of turns. Reject and retry when the summary is shorter than about 400 characters, lacks the first section heading, or contains fewer than half of the required headings. If retries fail, fall back to a no-summary trim: advance the boundary past about 10% of the messages, keep the mechanical state and the user-message list, and say in the block that older turns were trimmed and files must be re-read.

## 5. Mechanical state, added by code

Not by the model: files written or edited (most recent first, deduplicated), the last commands with exit status, artifacts produced, tools used. Zero hallucination risk, cheap, and it survives a thin summary.

## 6. The compacted block

One user-role message that replaces everything before the boundary: a tag-delimited block holding the summary, the mechanical state, the preserved user messages and a continuation contract ("continue where you left off, do not re-ask answered questions, do not recap, re-read files you need"). Write the full text of the compacted turns (without private reasoning) to a file and name that file in the block, so the model can read back a detail the summary dropped instead of guessing. Provider-private sidecars (reasoning signatures) in the summarized span vanish with it; replay chains restart legally after the boundary.

## 7. Tests

Pure functions, no provider: trigger arithmetic with and without a cap; boundary on user turns and inside a giant turn; first user message pinned whole; summary validator rejecting the three bad shapes; trim fallback keeps the user list; the outbound view never starts with a tool result; stale state (boundary past the end) is a no-op.
