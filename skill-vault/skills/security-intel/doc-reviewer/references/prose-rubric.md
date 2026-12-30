# Default prose rubric

Use this rubric only when the project has no style guide of its own. When a guide exists, it wins on every point it covers; use this file for what the guide leaves open.

## 1. Preserve the complete proposition

Before proposing any rewrite, list the propositions in the passage. Keep every relevant:

- actor and action
- condition, timing and ordering
- modality (must, may, never)
- negative guarantee and exception
- ownership, side effect, failure mode and consequence

Remove adjectives, repetition and narration only when every factual clause survives and the result is clearer. Fewer words is not an improvement by itself.

| Kind | Example |
|---|---|
| Original | "The coordinator carefully serializes writes per session, flushes buffered events before disposal resolves, and reports backend failures to the caller." |
| Over-trimmed | "The coordinator serializes persistence." (loses per-session scope, flush ordering, failure visibility) |
| Balanced | "The coordinator serializes writes per session, flushes buffered events before disposal resolves, and reports backend failures to the caller." (only "carefully" removed) |

| Kind | Example |
|---|---|
| Current | "The adapter converts provider errors into the shared error type so callers can handle authentication, rate-limit and transient failures uniformly." |
| Shorter but worse | "The adapter normalizes provider errors." (loses the consequence and the categories) |
| Decision | Keep, unless a linked contract already lists the categories. |

Keep a complete local contract at the point of use (behavior, failure, ownership, consequence) and link rationale, history and algorithms to their owning page. One explanation has one home; essential contract facts may repeat locally.

## 2. Finding actions

| Action | Meaning |
|---|---|
| keep | Deliberately unchanged; say why if it looked like a candidate |
| add | A required fact is absent (missing failure mode, prerequisite, warning) |
| trim | Decoration, repetition, narration or hedging with no factual clause |
| restore | A fact was lost in an earlier edit and the reader now decides wrongly |
| restructure | Order, grouping or page split, not wording |
| defer | Needs an owner decision; state the decision needed |

A case is borderline only when two versions both preserve every proposition but trade accepted principles. Report the borderline case with both versions and a recommendation; do not weaken a proposition to make progress.

## 3. Required coverage by prose location

Raise an `add` finding when code, types and structure do not already communicate:

- **Public API docs and docstrings:** return distinctions, throws or rejections, side effects, ownership, timing, cancellation, durability.
- **Internal comments:** only non-obvious invariants, ordering, ownership, security boundaries and surprising failure behavior. Control-flow narration and code restatement are `trim`.
- **Module headers:** the module's role, dependencies, responsibilities and non-obvious architecture choices, linked to the rationale.
- **Test comments:** why a fixture, assertion or indirect observation is needed; never a walkthrough of the test body.
- **How-to and cookbook pages:** prerequisites, required actions, the real entry path, observable verification, concise warnings.
- **READMEs:** the consumer contract: configuration, semantics, failures, limitations, extension points. Not a backlog dump.
- **Postmortems:** incident sequence, evidence, causal chain, impact, prevention. Repeated persuasion and implementation detail that does not establish causality are `trim`.
- **Diagnostics and error text:** the failing subject or path, the violated rule, and the correction when it is not obvious.
- **Configuration comments:** consequences of order, access limits, security stance; not a narration of entries the file already shows.

## 4. Voice and sentences

- Address the reader as "you", not "the user" or "one". Limit "we" to deliberate project actions ("we recommend").
- Steps are imperative: "Run `make test`", not "You will need to run `make test`".
- Active voice where the actor matters. Test: if you can append "by zombies" after the verb and the sentence still parses, it is passive.
- Present tense unless describing future behavior.
- Aim for sentences under about 25 words; split a sentence a reader must read twice by naming the subject, the action and the consequence.
- No rhetorical questions in reference or how-to pages.

## 5. Openings and examples

- The first sentence of a page or section states the concept or the benefit. No throat-clearing.
- Tutorials and how-to pages put a minimal runnable example early, then explain what just happened.
- Each code block is explained in prose; do not drop a block and move on.
- Examples are complete in their stated context (imports, setup) and omitted parts are marked with `...` or a comment.
- Show expected output where it teaches something.
- A dangerous flag or setting gets a one-line warning right after the example.
- Placeholders are descriptive and recognizable as fake (`your_api_token`, `example.com`); flag unclear ones (`xxx`, `foo`, a real-looking value).

## 6. Words to flag

- **Hedges and filler:** "in order to", "basically", "simply", "just", "very", "really", "it might be the case that". Cut or commit.
- **Pressure words describing the reader's work:** "easy", "simple", "quick", "obviously". Replace with a concrete description ("one command", "default settings").
- **Vague intensifiers:** "seamlessly", "powerful", "robust", "blazing-fast", "cutting-edge", "world-class". Replace with a concrete claim or delete.
- **Weasel words:** "significantly", "many", "often", "typically", "generally". Replace with a number or a specific claim.
- **Vague quantifiers without a figure:** "near-zero", "sub-second", "most requests". Give the figure and its source.
- **Metaphor verbs:** "moves through", "lands", "carries", "hits". Name the literal step.

## 7. AI-writing tells

- **Summary transitions:** a paragraph opening by recapping the previous one ("With this setup complete...", "Now that we've explored..."). Pivot straight to the next point.
- **Stop-start fragments:** one dependent idea split into choppy sentences ("Previously this was manual. Now it's automatic. This saves time."). Join them; short sentences for emphasis are fine.
- **Spec-sheet voice:** "provides", "is configurable", "is explicitly labeled". Say what the reader does or gets.
- **Cold-open paragraphs:** a body paragraph whose first sentence would work as a standalone heading, with no link to what came before.
- **Personified artifacts:** machines performing human-physical actions ("hand the browser a URL"). Use the literal mechanism ("the browser fetches the URL").
- **Template framing:** an angle that could open any page ("The question most teams face is whether...").

## 8. Slop checklist

- Duplicated rules: search a distinctive phrase; keep one home and link the rest.
- History outside its home: current-state pages narrate changes ("used to", "no longer", "the old X") instead of stating present behavior.
- Implementation-status annotations in prose or diagrams ("implemented!", "future: ..."); status rots.
- Hand-restated catalogs, API signatures or inventories of tests, packages or status when a generator or the source is authoritative.
- Reasoning transcripts: step-by-step derivations, proofs of obvious branches, rejected local alternatives. Keep the resulting contract; delete the path to it.
- Rationale repeated beside sibling functions instead of once at the owning capability.
- Paragraph walls: one paragraph carrying several rules and asides. Split, or move detail to its home.
- Emphasis inflation: bold, capitals or "critically" everywhere. Reserve emphasis for the clause that changes behavior.
- Spec-speak ("should", migration plans, acceptance checklists) in a page that describes shipped behavior.

## 9. Formatting

- Heading case consistent within a page; descriptive headings.
- Backticks for every code identifier, command, flag, parameter, path and filename.
- Code fences carry a language tag.
- Acronyms spelled out on first use; terms defined on first use.
- Three or more parallel items become a list, introduced with a colon; numbered lists only for ordered steps.
- Warnings, version notes and gated features are callouts, not buried prose.
- Bold marks UI elements or critical facts, not general emphasis.
- Link text names the destination; no bare URLs or "click here".
- Units consistent across the corpus (`64 KB`, `200 ms`).
- Punctuation house rules (dash bans, curly quotes, ellipsis characters) apply only when the project's guide states them.

## 10. Finding line format

```
- `path:line` · [Category] <rule> · Action: <keep|add|trim|restore|restructure|defer>
  Quote: "<exact text>"
  Rewrite: "<text in the target voice>"
```

Give a real rewrite, never "consider revising". End with a patterns line for repeated issues ("'the user' used 11 times; switch to 'you'").
