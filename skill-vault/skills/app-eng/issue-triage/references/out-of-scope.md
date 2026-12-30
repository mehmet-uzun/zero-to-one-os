# The `.out-of-scope/` knowledge base

The `.out-of-scope/` directory in a repo keeps durable records of rejected feature requests. It does two jobs:

1. **Memory**: why a feature was rejected, so the reasoning survives after the issue is closed.
2. **Dedup**: when a new request matches a past rejection, triage surfaces the earlier decision instead of re-arguing it.

## Layout

```
.out-of-scope/
├── dark-mode.md
├── plugin-system.md
└── graphql-api.md
```

One file per **concept**, not per issue. Every request for the same thing is grouped under one file.

## File format

Write it like a short design note, not a database row: paragraphs, a code sample if it helps, so someone meeting the topic for the first time understands the decision.

````markdown
# Dark Mode

This project does not support dark mode or user-facing theming.

## Why this is out of scope

The rendering pipeline assumes a single color palette defined in `ThemeConfig`.
Supporting multiple themes would require:

- a theme context wrapping the whole component tree
- theme-aware style resolution in every component
- a persistence layer for user theme preferences

That is a large architectural change that does not fit the project's focus on
content authoring. Theming belongs to downstream consumers who embed the output.

```ts
// ThemeConfig is resolved at build time and is not designed for runtime switching
interface ThemeConfig {
  colors: ColorPalette;
  fonts: FontStack;
}
```

## Prior requests

- #42: "Add dark mode support"
- #87: "Night theme for accessibility"
- #134: "Dark theme option"
````

### Naming the file

Short, descriptive kebab-case concept name: `dark-mode.md`, `plugin-system.md`, `graphql-api.md`. Someone browsing the directory should recognize what was rejected without opening the file.

### Writing the reason

The reason is substantive ("why"), not "we don't want this". Good reasons cite:

- Project scope or philosophy ("this project focuses on X; theming is a downstream concern").
- Technical constraints ("supporting this needs Y, which conflicts with our Z architecture").
- Strategic decisions ("we chose A over B because ...").

The reason must be durable. "We're too busy right now" is a deferral, not a rejection; do not record it here.

## When to check it

During triage step B.2, read every file in `.out-of-scope/`. For each new item:

- Check whether the request matches an existing concept.
- Match by concept, not keyword: "night theme" matches `dark-mode.md`.
- On a match, ask the user: "This resembles `.out-of-scope/dark-mode.md`. We rejected it because <reason>. Do you still feel the same way?"

The user may:

- **Confirm**: append the new item to the file's "Prior requests" list, comment with a link to the file, close as `wontfix`.
- **Reconsider**: delete or update the file; the new item continues through normal triage.
- **Disagree that it matches**: the items are related but distinct; continue normal triage.

## When to write to it

Only when an **enhancement** (not a bug) is **rejected** as `wontfix`. This applies to enhancement PRs exactly as to issues: a rejected PR is recorded so the same request does not come back as fresh code.

Do **not** write here when an item is closed because it is **already implemented**. That is a built feature, not a rejection; recording it would plant false rejections in later dedup checks. The closing comment points to where the feature lives instead.

Flow (every write after user approval):

1. The user decides the request is out of scope.
2. Check whether a matching file exists.
3. If yes, append the new item to "Prior requests".
4. If no, create a file with the concept name, decision, reason and the first prior request.
5. Post a comment (with the AI disclaimer) that explains the decision and links the file.
6. Close the item with the `wontfix` role.

The `.out-of-scope/` change is a repo commit: follow the repo's normal commit or PR flow for it.

## Changing a past decision

If the user changes their mind about a rejected concept:

- Delete the file (or rewrite it if part of the rejection still stands).
- Do not reopen old issues; they are historical records.
- The item that triggered the change continues through normal triage.
