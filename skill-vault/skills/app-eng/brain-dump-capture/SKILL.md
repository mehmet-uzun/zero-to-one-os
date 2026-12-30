---
name: brain-dump-capture
description: "Structure a long, rambling, dictated or multi-topic message with zero loss and no action taken: brain dump, think out loud, capture this. Sesli düşünüyorum, beyin boşaltma, kafamdakileri dökeyim, dağınık not."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Brain Dump Capture

Turn a messy stream of thought into a structure the user can verify in seconds, losing nothing and doing nothing until they approve. Two output forms: an echo for a single-goal ramble, an inventory for a multi-topic dump.

## When to use

- A long, weakly punctuated message with restarts and reversals, often dictated ("switching to voice, sorry for typos").
- The user says "let me think out loud", "brain dump", "capture this", "let me ramble".
- A pasted block of mixed, unrelated ideas, tasks and plans with no organizing frame.

## When not to use

- Short, clear requests: just do them.
- The user wants a verbatim transcript, minutes, or dictation cleanup that keeps their exact words.
- Long but already structured text (a pasted spec, a document).
- A direct question that wants a direct answer.

## Contract (applies to both forms)

1. **Act on nothing** until the user approves: no edits, code, plans or solutions to fragments. Producing the structure itself is the only automatic action.
2. **Label every addition.** Your inferences and guesses live in their own section, apart from the user's content. Never present a guess in the user's voice.
3. **Surface every reversal.** Adopt the later position but flag the flip.
4. **Lose nothing.** Tangents are parked, not dropped. Trivial items go in; the user prunes.
5. **Resolve dictation artifacts silently** (typos, homophones, filler, restarts). Never comment on them. Keep the user's own vocabulary and names.
6. **Vague quantifiers are never silently resolved** ("the usual model", "standard size", "soon"): they go to Open or Guessed.
7. **Ask before persisting.** The approved result is offered a home, never saved unprompted.

## Choose the form

| Input | Form |
|---|---|
| One goal or project, a stream of thinking about it | Echo |
| Several unrelated projects, ideas and tasks | Inventory |
| Five or fewer unrelated items | Compressed inventory |

When unsure, use the echo for a single mission and the inventory otherwise. Do not ask the user which; the dump itself is the request.

## Form A: echo

One dense reply, well under 250 words for a ten-minute ramble. Nothing appears twice, one line per bullet, no "you said" recap (everything outside "My additions" is the user's by definition).

```markdown
## Mission
<one sentence: what the user is actually trying to achieve>
## Locked
- <decision or constraint; mark the stated top priority>
## Open
- <question the ramble raised but did not answer>
## Ledger
- Flipped: <A>, then <B>. Going with B.
- Parked: <tangent, one line>
## My additions (correct these first)
- Inferred: <implied but never stated>
- Guessed: <gap I filled>
```

Close with: "Correct anything that is off, especially My additions. Want the interview for the Open items?" Why an echo: questions verify what you doubt, the echo verifies what you believe. Confident misreadings never feel like doubt, so only the full audit exposes them. Worked example: [references/echo-format.md](references/echo-format.md).

Optional interview, only if accepted: ask only about Open and Guessed items, one question per message, highest information gain first, each with one clause on why it matters, at most 5 questions, stop early when answers stop changing the brief, then restate only the changed sections.

Capture mode (a ramble spread over several messages): acknowledge once ("Go ahead, say 'done' when you want the echo"), reply to each following message with one minimal varied line ("Listening."), do not solve or analyze mid-stream, answer a direct question in at most two sentences, then deliver the echo on "done", "echo" or an equivalent.

## Form B: inventory

```markdown
## Projects and ideas
### <project name in the user's words>
- <component or sub-idea>
- Q: <open question>
- Decide: <decision needed>
## Tasks
- <imperative task>  [Project: X]
- Decide: <...>
- Resolve: <...>
## Connections
<only verified file or doc matches; see rule below>
## How I can help
- <what I would produce> -> <where it goes>
Which of these should I tackle?
```

- Decisions and questions stay inside the relevant project, not in a separate top-level list. Conflicts inside the dump are stated: `Conflict: X says A, Y says B`.
- **Connections** come only from real lookups (glob, grep, reading the workspace). Never invent a plausible link. If nothing matches: "No connections found." If no workspace is accessible, say so plainly and ask where the work lives.
- **How I can help** offers are concrete: "I will draft the launch plan as a one-pager, in chat then `docs/launch.md` if you want it filed", never "you might consider planning". Nothing runs until the user picks.
- Compressed form for five or fewer unrelated items: `## What I heard` (bullets), `## How I can help`, then "Which should I tackle?".
- At most one mid-organization question, only when one item is genuinely either a task or a project and the choice changes the output. Never ask several questions up front.
- If the user says "go" without picking, proceed but list the items you were unsure about.

## Voice preservation

Keep the user's register, nouns, cadence, slang and profanity. Project names use their words ("Ferret app", not "Pet companion platform"). Imperative reframing in Tasks is fine ("I should email the vendor" becomes "Email the vendor"). Never add "explore", "leverage", "implement", "establish"; never replace nouns with "platform", "initiative", "solution". Test each line: would the user recognize it as something they would say? Details and examples: [references/voice-preservation.md](references/voice-preservation.md).

## Persistence

After approval, offer exactly three options: append the brief to the project memory file (for example `CLAUDE.md`), save it as `docs/rambles/<YYYY-MM-DD>-<topic>.md`, or keep it in the conversation only. The approved brief then governs the session: honor its decisions without re-asking.

## Verification

- Every distinct item from the input appears exactly once in the output.
- Inferences and guesses appear only under "My additions" (echo) or are flagged (inventory).
- Each reversal is in the Ledger with the adopted position.
- Every Connection was found by an actual lookup in this session.
- No action was taken before approval.

## Pitfalls

- Fabricating workspace connections.
- Dropping items that seemed unimportant.
- Corporate-izing casual language.
- Forcing the full inventory on a tiny dump, or the echo on an unrelated list.
- Starting work on a fragment while structuring.
- Averaging two conflicting positions instead of flagging the flip.
- Vague offers ("you might want to look into...").
