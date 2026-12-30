# The feature map

Written for the next agent, read cold, mid-task, by someone who has never seen the app. Every entry answers from the user's point of view: what the feature is, how a user reaches it, how to drive it with the control CLI, and what observable end state proves it works.

## 1. Inventory user-facing surfaces

Require a concrete source path for each candidate. Sources, roughly by yield:

1. Routes: every route is reachable by URL; most also from navigation. Both entry points count.
2. Navigation and chrome: sidebar, command menu, settings navigation, onboarding, every button that opens a dialog, drawer, popover or menu.
3. Per-item menus, context menus, confirmation modals and edit forms. Modals are features even without a route.
4. The main work surface (editor, composer, canvas): its controls, rendering of content types, panels.
5. Keyboard shortcuts: grep key handlers; a shortcut is an entry point.
6. Modes and backends: local versus hosted, public versus local auth, partial stacks, desktop shell, container, embeddable library.
7. Docs and specs describe intended behavior; existing end-to-end suites reveal selectors and behaviors the map lacks. Map those behaviors with their own live recipes; never cite a test suite as proof (it proves a commit, not this run).
8. Translation strings: they reveal empty, error, disabled and confirmation states.

Measure what is still unmapped (routes and feature directories no entry references) and drive it to zero, or list each exclusion with its reason in the index.

## 2. Group into families

One file per user-facing job, not per component: 4 to 15 sub-features, up to about 30 for a dense page. `Fnn-short-slug.md`, family ID `Fnn`, sub-feature IDs `Fnn.lowercase-hyphenated`, unique across the map and stable forever: when a label or route moves update the text, not the ID; a removed feature is marked `retired` with the authorizing change. Settle the IDs before taking evidence, because ledger rows are filed under them. An entry point shared by several families is mapped once, by the family that owns the destination.

## 3. Entry template

```markdown
# Secrets

Users add, list and delete named secrets for later use.

Source: `src/routes/secrets.tsx`, `src/components/secrets/` (`form.tsx`, `list/`)

## Sub-features
- `F14.create`: add a dummy secret; it persists after reload.
- `F14.delete`: delete it from the row menu.

## How to get to it (user POV)
Sidebar > Settings > Secrets; direct URL `/settings/secrets`; command menu "Secrets".

## Driving it with <control-cli>
Preconditions: fresh run, onboarding done, desktop viewport.
- **Create (`F14.create`).** Click the add button, fill name `QA_TMP` and a dummy value, submit, reload, count rows named `QA_TMP`. The count is `1` after reload.

## Gotchas
Save is debounced; the value field masks input; empty list shows a hint, not a table.
```

Rules for the `Source:` line: backticked paths that exist; a directory ends with `/`; names in parentheses after a directory are relative to it; `name-*.tsx` matches by prefix; for a large family list route modules and top-level directories, not every file. A backticked token with no `/` and no extension is a symbol and is ignored.

## 4. Writing the driving bullets

Commands are literal, rerunnable top to bottom on one stack:

- All arrange steps go in `Preconditions:` in execution order; a short-lived precondition says when to create it.
- A bullet never depends on state a later bullet creates, and never deletes a fixture a later bullet needs.
- Prefix fixtures with `QA_`; restore shared state after mutations unless the next recipe depends on it, and say so.
- Include the read-only second view for every mutation (reload, reopen, a GET), the empty, error and disabled states that matter, a screenshot where the proof is visual, and a phone-viewport check where the layout changes.
- After picking an option and saving, read the stored value back.
- Environment-dependent results are conditionals, checked from observed requests, not from memory.
- Assert deterministic text (what the UI sent, a file the agent wrote, a tool observation), not a model's wording. Secret checks assert tool output, not the model's reply (models refuse to echo secrets).
- Per-run values (ids) are `<id>` placeholders next to the command that prints them.

## 5. Prove, then check

Run every command in order on a fresh launch. Then run the whole file again from the top. For each sub-feature record a ledger row. Failure kinds: wrong instructions (map drift, fix and re-drive), a recipe the CLI cannot express (harness gap), an app that is broken (record fail, report separately), a missing prerequisite (blocked).

`blocked` is the most common wrong verdict. Before writing it, check whether another family already creates the precondition through the UI, whether a public read-only fixture exists, whether the "every X needs Y" claim holds for each X on its real attributes, and whether the CLI gained a verb since.

Check with `scripts/map_affected.py --check --root <repo>`. The index file lists families with entry points, prerequisites and ID counts, and holds a `Not mapped` section and the line `Maintenance baseline: <branch>@<sha> (<date>)`.
