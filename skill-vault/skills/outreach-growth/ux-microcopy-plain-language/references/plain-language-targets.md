# Where controlled plain English applies

The same properties (one meaning per word, short sentences, condition before command)
pay off wherever a misread costs something. Each target below names the mode and the
adaptations. Rules are in `controlled-english.md`.

## Error messages and CLI output

Procedural. An error message is an instruction to a stressed reader at the worst moment.

Pattern: what happened (simple past), the cause if known, the command or condition that
fixes it. No "Oops", no "Please ensure", no apology filler. In UI surfaces, the UI
register in `ui-copy-patterns.md` also applies (contractions allowed).

Before: "Oops! Something went wrong while attempting to establish a connection. Please
ensure your credentials are properly configured and try again."
After: "Connection to the database failed. The password for user `app` was not correct.
Set `DB_PASSWORD` and connect again."

## Runbooks and standard operating procedures

Strict-leaning procedural. Every step imperative, one instruction per step, conditions
first, warnings before the step (command first, risk second). Enforce the 20-word limit:
an operator under pager stress reads each sentence once. The runbook's structure and
content (steps, escalation, owners) belong to `runbook-postmortem`; this method owns the
sentences.

## Incident reports and postmortems

Descriptive, simple past only: a timeline in present perfect ("we have identified")
hides when things happened. State what is known; write "unknown" for the rest.

Before: "We have identified an issue that may have impacted some users' ability to
access the service."
After: "Between 14:02 and 14:31 UTC, 12% of requests failed. A deploy at 14:00 removed
the cache warmup step." (Use the real timeline values; never invent them.)

## Commit messages and pull request descriptions

Imperative subject line, plain past facts in the body. Apply the substitution table and
the 25-word limit to the body. Delete "this PR aims to".

## Changelogs and release notes

Descriptive. One entry, one change, one sentence where possible. Breaking changes follow
the warning pattern, command first: "Update your calls to `v2/users`. The `name` field
is now `first_name` and `last_name`."

## Instructions for AI agents

Procedural: a system prompt, `AGENTS.md`, `CLAUDE.md`, or `SKILL.md` body is a procedure
for a reader that cannot ask questions.

- One instruction per sentence keeps each rule independently quotable and hard to
  half-follow.
- One word per meaning stops the model from treating "check", "verify", and "validate"
  as three different operations.
- Condition first ("If the build fails, stop") beats a trailing condition, which models
  drop.
- No "should": a model reads it as optional. Write "must" or delete the rule.

This is a language pass only. Changing what the instructions say (scope, tools, examples,
structure) belongs to `prompt-engineering` or `skill-authoring`.

## Support macros and status-page updates

Descriptive, 25-word limit. Many readers are not native speakers.

Before: "We sincerely apologize for any inconvenience this may have caused."
After: "The API was down for 18 minutes. Uploads made during this time were saved and
will process today." (Again, only with the real figures.)

## Translation and localization preparation

Strict. One meaning per word plus complete grammar (articles, "that") removes most
translation ambiguity and lowers machine-translation errors. The translation itself
belongs to `translation-localization`.

## UI copy

Buttons and labels are technical names and stay short; body copy follows the rules at
UI length: "No projects yet. Create a project to start." The UI register (contractions
allowed, warmth in low-stakes places) is in `ui-copy-patterns.md`.

## Where it does not fit

Marketing pages, launch posts, blog voice, brand writing, fiction. Controlled English
removes persuasion and voice on purpose. Say so when asked, and offer it for the docs
that the marketing page links to instead (`conversion-copywriting` and
`long-form-writing` own those texts).
