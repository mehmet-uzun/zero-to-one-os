# Optional: syncing tokens and components into a design tool

Use only when the user asks to create or update variables, styles or components in a design tool connected through its MCP server. The code repository and `DESIGN.md` stay the source of truth unless the user says otherwise.

## Scope contract before the first change

Pick one primary scope from the request and write its acceptance checklist before any mutation. Never silently promote a narrow request into a full library build.

| Scope | Required work | Excluded unless asked |
|---|---|---|
| Tokens or foundations | requested variables, modes, scopes, code syntax, styles | components, documentation pages, full library structure |
| Single component or family | reuse compatible foundations, create only missing tokens the component needs, build variants, properties and bindings | unrelated foundations, other components |
| Full library | discovery, foundations, file structure, agreed component inventory, documentation, final QA | work outside the agreed inventory |
| Reconciliation | diff code against the design file, update only affected assets and their dependents | rebuilding valid assets |

**Definition of done:** the deliverable covers the locked inventory; variables, aliases, scopes, code syntax, properties and bindings are verified; requested states render as instances in one review frame inspected at normal scale (no clipped, truncated, low-contrast or detached content); temporary test frames and stray nodes are removed; limitations outside scope are reported without starting extra work. Once these hold, stop.

## Rules

1. **Discover before creating.** List the libraries available to the file before searching its design system; an empty library list does not excuse skipping the search. Reuse existing local assets, then subscribed libraries, then create new.
2. **Foundations before dependent components.** Bind fills, strokes, padding, radius and gap to variables by default; fixed geometry (icon pixel grids, static dividers) is the exception.
3. **Scopes and code syntax on every variable.** Never leave a variable usable everywhere; web code syntax uses the `var(--name)` wrapper with the real CSS variable name from the codebase.
4. **Alias semantics to primitives;** never duplicate raw values in the semantic layer.
5. **Icons swap by instance, never one variant per icon;** split any variant matrix larger than about 30 combinations.
6. **Sequential mutations only.** Never run two design-tool mutations in parallel.
7. **State ledger on disk.** Record every created or mutated object's name and returned ID in a JSON ledger file in the working directory (run ID, scope, current step, entities, pending validations, completed steps) and re-read it at the start of every turn; conversation context gets truncated, the file does not.
8. **Never guess IDs.** Read them from the ledger or from a read-only scan; never reconstruct an ID from memory.
9. **Delete only ledger IDs.** Cleanup removes exactly the IDs recorded in the ledger for this run; never delete by name prefix or fuzzy match, which removes user-owned objects.
10. **Ask at real forks only:** code and design file disagree on a value (show both with provenance), a library component is close but not exact (reuse and wrap, or rebuild), or scope is ambiguous. When one path is clearly correct from the source of truth, take it.

## Token architecture by size

| Tokens | Structure |
|---|---|
| under 50 | one collection, light and dark modes |
| 50 to 200 | primitives (one mode), colour semantics (light and dark), spacing, typography |
| over 200 | several semantic collections, modes for light/dark x contrast x brand |
