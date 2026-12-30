# Compaction

## Tiers

| Tier | What it does | Model call | Typical use |
|---|---|---|---|
| 1 | replace old tool bodies with a short placeholder that keeps the spill reference | no | first response to pressure |
| 2 | model summary of old turns, recent user messages kept verbatim (size-capped) | yes | when tier 1 does not relieve enough |
| Last resort | fresh window with initial context re-injected | no | instead of blanking all tool bodies to a few hundred characters |

In a measured run the crude "blank everything to 300 characters" fallback was selected on about a fifth of all compactions, so treat the last resort as a reachable path and make it good. Candidates compete: choose the one with enough relief and the least loss. A tier can run and still lose to a cheaper candidate; record the label that won, not the one that ran.

Trigger around 80% of the window, relieve to around 60%. Shrinking the window in an experiment scales how soon both are reached, which is a cheap way to exercise compaction.

## Typed state, not prose

Keep spill references in a field on the message (a list of paths) and render text for the model separately. Both producers (tier 1 placeholder and the recovery index) set the field; readers use the field. Put the index in its own message, so updating it never means finding where it starts inside prose a model wrote. Failure modes this removes: a summary that echoes the index header gets truncated at the quote, dropping later findings, and its bullets get harvested as dead references that evict real ones from a bounded index.

Keep legacy reads only while old checkpoints can still resume (a fixed-prefix line in placeholders), then delete them.

## Prompt shapes

| Shape | Preserve | Sections |
|---|---|---|
| research | entity names, ruled-out candidates, source URLs, verbatim queries | candidates, sources consulted, queries already run |
| handoff | exact commands, exact paths, whether each succeeded, concrete returned values and error text, decisions settled versus open, forward plan, spill paths seen in history, claims earlier steps made but never verified (mark them unverified) | none fixed; a first-person note to the next window |

Write the handoff shape as a first-person, present-tense note from the agent to itself. Instruct it to quote errors verbatim, never to restate an unverified claim as fact, and to keep the recent user messages out of the summary (they are kept verbatim elsewhere). Nine lines can do the job for simple loops; the 75-line form earns its length on long coding runs.

## Dispatch

Auto-select on the conversation's own tool mix using a category on each tool: a majority of compute, file, search-in-repo or finance calls picks handoff; a majority of web calls picks research. Meta and orchestration calls cast no vote. Ties, empty histories and a missing message list go to research. Offer forced `research` and `handoff` settings for A/B arms.

## Event record

Write one record per compaction: turn, selected tier label, tokens before and after, `relief_met`, spill-ref count, the full summary, the messages replaced, and `rollback_reason` when the summariser failed (`llm_error`, `empty_summary`). The summariser should hand its summary up to the compactor, and the loop (which knows turn and sequence) stamps and emits the event through a passive observer hook. Traps to test:

- Summary stash cleared per compaction, so an earlier summary is never reported as this turn's.
- Event keyed to the selected label, not to whether the stash is populated.
- A failed summariser falls back to a deterministic slice that can be the smallest candidate and win under the tier-2 label; record the failure reason so it reads as "ran and broke", not "summarised nothing".
- A test loop must call a tool: compaction runs at turn end and a stop turn returns before reaching it.

## Redone calls

Count identical tool calls reissued after a compaction as an instrument for "did the summary keep what was already done". It needs many compactions per run (this fired on 2 of 20 tasks at about 1.4 compactions per task); use a tighter window or longer tasks to make it usable.
