# Domain: API reference, docstrings, code comments, limitations pages

Covers reference prose an engineer reads to find one fact: docstrings, field and function comments, README sections, limitations and security notes, warnings. Not tutorials or blog posts (`tech-articles.md`) and not release notes (`release-notes.md`). The reader wants what happens, when, and what it costs; nothing persuades or builds to a conclusion.

## Human baseline

Flat and specific. Leads with the fact. Names the mechanism, the parameter, the error type, the default value. Ends on the last fact, often on a qualifier or a noun phrase, not on a cadence. Docstrings are short: a field or comment 1 to 3 lines, a function or type docstring 5 lines or fewer. A docstring longer than the code it describes means one of them is wrong.

## Tells and fixes

| Tell | Fix |
|---|---|
| Significance in place of mechanism: "ensures the sandbox remains secure", "robust protection against runaway code" | The mechanism and its numbers: what is checked, how often, what happens at the limit. If the sentence fits any project's docs unchanged, it is empty |
| Throat-clearing: "It's worth noting that", "In essence", "At its core", "Let's take a look at" | Delete the opener; the sentence underneath is the content |
| "Not just X, but Y" reveal | State what the thing contains and what depends on it |
| Adjectives doing the work of facts: "reasonable size", "blazing fast", "significantly" | The number, the default, the error raised at the limit, or nothing |
| Docstring restates the signature ("Adds a mount to the table") | Say why it exists, what it costs or where it bites |
| Summarising itself: "In summary", announcing the next section | Delete; the section ends at its last fact |
| War stories: how the bug was found | Keep provenance only when it changes what the reader does |
| Smoothness: timing for suspense, telling the reader how to feel ("easy to miss", "you did not choose"), a triple whose third item is a "but" payoff, a quotable closer, matched paragraph lengths, every bullet opening with a bold term | Strip the rhythm, count the facts (usually one), write those facts plainly, cut what remains |
| Industry metaphor (tables below) | The plain verb, which also names the mechanism |
| One concept under several names (`worker`, `child`, `subprocess`) | Pick one term and repeat it |
| Noun stacks over three words ("parent-side mount table memory usage limit") | "the memory limit for a parent-side mount table" |
| Bulleted paragraph carrying a line of reasoning | Prose for reasoning, bullets only for real lists |

Smoothness is a different failure from padding: it dresses up real content, so it is harder to spot and easier to approve. Check it last and weight it high.

## Industry metaphor

Software written up as objects moving through space or as people with intentions. The metaphor also deletes the mechanism: "the error surfaces" does not say whether it raises, returns or logs.

| Motion and logistics | Write |
|---|---|
| lands, landing | merged, released in version N |
| ship, shipping | release |
| spin up, stand up | start, launch |
| wire up, plumb through, thread X through | pass, connect, pass X as a parameter |
| bubble up, surface (verb) | propagate, raise, return, report, log |
| hand back, hand off | return, transfer |
| bake in | built in, compiled in |
| punt on | defer, skip |

| Structure as furniture | Write |
|---|---|
| seam | interface, boundary |
| surface, surface area | API, the public functions |
| escape hatch | override, opt-out |
| knobs, dials | options, settings |
| load-bearing | required, relied on by X |
| X-shaped | with the same interface as X |
| lives in, sits on top of, under the hood | is defined in, wraps, internally |

| Code with intentions | Write |
|---|---|
| the checker is happy | the check passes |
| knows about, is aware of | reads, checks, has a field for |
| talks to | sends requests to |
| wants, expects (of code) | requires |
| reaches into | accesses, reads |

Also: "for free", "just works", "out of the box", "first-class", "table stakes", "opinionated", "non-trivial", "unlock", "blast radius", "paper over". Terms of art stay even when they began as metaphors (heap, stack, pointer, hot path, propagate, boilerplate, attack surface); the test is whether a plain verb says more than the metaphor does.

## Rules

1. Lead with the fact. The first line of a docstring says what the thing is; where the project convention is a subjectless first line ("Returns the host path."), keep it.
2. Warnings: condition or command first, then the consequence and the subtle path to it, then the safe alternative. No preamble. Put the warning before the thing it warns about.
3. One idea per sentence; split anything over about 30 words. Active voice; passive only when the actor is unknown or irrelevant. Do not drop articles or verbs to save space.
4. Hedges ("generally", "may") only for real uncertainty; if the behavior is defined, state it.
5. Length budgets are a target, not a license to cut information: keep the motivation and the foot-guns, delete tautology and narration of the obvious. Public examples stay short and must run in tests.
6. Never invent the mechanism a sentence is missing. When a fix needs a number, error type or default the source does not give, flag the gap and ask.
7. Do not change code to fix prose. If a comment is wrong because the code is wrong, say so rather than rewording the comment to match.

## Draft checks

- Could this sentence appear verbatim in another project's docs? Then it is empty.
- Can you point at the code each claim describes? If not, it is a guess.
- Delete the first sentence. Was anything lost?
- Read it aloud. Sentences that sound like a conference talk get cut.
- Strip a sentence's rhythm and count the facts left.
- Would a reviewer learn anything they could not get from the signature?

## Line wrapping (optional)

For Markdown reference files that use one sentence per line and a 120-character limit, `scripts/rewrap-md.py` reformats prose. It prints to stdout by default; `--write` rewrites the file in place and keeps a `.bak` copy. Run it only on a file the user named; it skips fences, tables, headings, blockquotes and frontmatter. It needs python3 and is not in the skill's `allowed-tools`, so expect a permission prompt.

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/rewrap-md.py docs/limits.md | diff docs/limits.md -
python3 ${CLAUDE_SKILL_DIR}/scripts/rewrap-md.py --write docs/limits.md
```
