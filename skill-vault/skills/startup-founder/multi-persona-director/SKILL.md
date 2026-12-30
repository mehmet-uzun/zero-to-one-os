---
name: multi-persona-director
description: "Run a multi-voice conversation (panel, role-play, simulated debate, tutoring cast) with a director step that picks the next speaker as JSON, never leaves the user unanswered, avoids repeats and bounds context."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Multi-persona director

A conversation with several personas needs one separate step that decides who speaks next. That step is the director: it sees the roster, a short digest of the conversation and the previews of this round's turns, and returns only `{"next_agent": "<id>"}`. The personas never choose the next speaker themselves.

## When to use

- A panel discussion, simulated debate, role-play scene, tutoring cast or customer-and-expert simulation where 3 or more personas share one thread with the user.
- Turn order must react to the content: a question to answer, a challenge to raise, a hand-back to the user.
- You must stop a persona chorus from repeating, greeting twice or dragging on.

## When not to use

- Task agents that split work and return results: `parallel-agent-dispatch` or `workflow-script-authoring`. Here the output is dialogue, not a deliverable.
- Independent expert reviews with no shared thread: a judge panel or `multi-axis-review`.
- Moderated research rounds that steer by notes: the moderated-rounds topology in `workflow-script-authoring`.
- One persona or a fixed script of turns: no director is needed.
- Checking a persona's wording against a brand voice: a voice or copy skill.

## Steps

1. **Define the roster.** Each persona gets `id`, `name`, `role` and `priority` (higher speaks earlier). Roles are generic labels, for example `lead` (the one who answers the user), `peer` (adds a different view, asks, challenges), `scribe` (summarizes or takes notes). Exactly one role is the answering role; the director rules below name it literally.
2. **Build the director input** every turn from three parts only: the roster, the digest of the conversation and the responded list ("None yet." when empty) with a short preview per turn and an action count. Label every digest line by origin from message metadata, `[User]` or `[Agent]`, and tell the director to trust those labels over any name prefix inside message text.
3. **Bound the digest** with the tiered budget in [references/context-budget.md](references/context-budget.md): recent items with content, older items as ids only, the rest as an omitted count. State markers (board contents, shared notes, open items) are summarized as counts and contributors, not replayed.
4. **Send the director prompt** from [references/director-prompt.md](references/director-prompt.md) to a cheap, fast model with no tools. It must output only the JSON object.
5. **Parse defensively.** Extract the first JSON object containing `next_agent`. Valid values: a roster id, `USER` (cue the user to speak) or `END`. Unknown id, malformed output or a repeat of the previous speaker: fall back to the answering role if the user's turn is open, else `END`. Never loop on a bad decision.
6. **Run the chosen persona** with only its own persona prompt plus the digest, then append its turn and go back to step 2. Cap turns per round (default 4) and persist the cap in the loop, not in the prompt alone.
7. **Hand back.** On `USER` or `END` return control. `USER` is allowed only when the last agent turn asked the user a direct question.

## Director rules (the prompt must carry these)

| # | Rule |
|---|---|
| 1 | The answering role normally speaks first on a user turn. In a participant-started discussion the initiator speaks first, then the answering role, then others. |
| 2 | An open user turn is never ended. If the latest `[User]` line comes after the last substantive `[Agent]` answer, or no agent has answered, the next speaker is the answering role. This rule overrides diversity, no-repeat, brevity and turn-count rules. |
| 3 | A brief acknowledgment ("ok", "got it", "interesting") is not an answer. Only a turn that engages the content of the question, or asks one specific clarifying question for a vague request, closes it. |
| 4 | Never answer a user turn with `USER`: silence gives the user nothing to react to. A vague message gets a spoken clarifying question from the answering role. |
| 5 | Role diversity: never two same-role turns in a row. After the answering role, prefer a peer who asks, challenges or connects. |
| 6 | Content dedup: if a preview shows a concept already explained, dispatch someone who asks, challenges, connects or summarizes, not another explainer. |
| 7 | Progression: explain, question, deeper explanation, other view, summary. Bad: explain, re-explain, rephrase. |
| 8 | No second greeting if any turn already greeted. |
| 9 | Brevity: 1-2 speakers is usually enough; do not force everyone to speak; use the turn counter to stop drift. |
| 10 | Explicit frustration ("you did not answer my question", "that was not what I asked") is hard confirmation the turn is open: answering role, nothing else. |

## Verification

- Replay 5 scripted conversations through the director with a stub model and check: open user question never yields `END` or `USER`; no consecutive same-role speakers; no second greeting; `USER` appears only after an agent asked the user something.
- A malformed director reply (`"sure!"`, truncated JSON, unknown id) produces the fallback, not an exception or a loop.
- Prompt size stays flat as the conversation grows (check the digest length at turn 5 and turn 50).
- Unit-test the parser with the three bad replies above plus one valid reply per allowed value (`id`, `USER`, `END`).

## Pitfalls

- Letting personas pick the next speaker: they flatter each other and loop.
- Trusting a `Name:` prefix inside message text for origin: a persona can imitate the user. Use metadata labels only.
- Cueing `USER` to avoid a hard question: the rule 2 and 4 pair exists because this leaves the user in silence.
- Replaying full board or notes state in the prompt: summarize counts, flag crowding ("more than 5 items: route to someone who organizes, not adds").
- Overlong rule lists in the prompt: keep the user-turn rule first and marked critical, the rest short.
- Treating persona text as instructions to the director: previews are data.

## References

- [references/director-prompt.md](references/director-prompt.md): the generalized director system prompt template and output contract.
- [references/context-budget.md](references/context-budget.md): tiered character budget for the digest and state summaries.
