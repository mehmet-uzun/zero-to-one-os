# Restructuring instruction files

## What stays in the root file

| Keep in root (applies to every task) | Move out |
|---|---|
| One-line description of the project | language and framework conventions |
| Non-default package manager or toolchain | testing guidelines and fixtures |
| Custom build, test, lint, run commands | code style details |
| Critical overrides of default behaviour | framework patterns |
| Universal rules that apply to every task | documentation standards, git workflow details |
| Sources of truth and paths to topic files | anything that applies to one part of the tree |

Aim under 50 lines; treat 100 as the ceiling.

## Where moved material goes

| Material | Destination |
|---|---|
| A topic that applies everywhere but not to every task (testing, git workflow, security) | `.claude/rules/<topic>.md` without `paths:` |
| Rules that apply to part of the tree (API handlers, migrations, UI components) | `.claude/rules/<topic>.md` with `paths:` globs |
| Context for one boundary (a package, service or domain folder) | nested `CLAUDE.md` or `AGENTS.md` in that folder |
| Personal preferences for this project | `CLAUDE.local.md` (gitignored) |
| Preferences for all projects | `~/.claude/CLAUDE.md` or `~/.claude/rules/` |
| Long reference material needed only sometimes | a normal doc, linked by path (not `@`-imported) |

Aim for 3-8 topic files, each self-contained, named `<topic>.md`. Do not nest deeply.

## Deletion criteria

| Delete when | Example | Reason |
|---|---|---|
| Redundant | "Use TypeScript" in a TypeScript repo | the agent already knows |
| Vague | "Write clean code", "follow best practices" | not actionable |
| Obvious or default behaviour | "Use descriptive variable names" | wastes context |
| Outdated | references a removed API or folder | actively misleading |
| One-off | "We fixed the login bug in a1b2c3d" | will not recur |
| Duplicated | the same rule in three files | copies drift apart |

Present deletions as a table with the reason for each and get approval; a deletion is a change like any other.

## What to add, and what not to

Add, one line per item:
- commands discovered during the work, with what they do;
- gotchas and non-obvious ordering ("tests must run with `--runInBand`, they share a database");
- package relationships that are not visible from the code;
- testing approaches that worked (helpers, factories, where fixtures live);
- configuration quirks ("`NEXT_PUBLIC_*` variables are read at build time").

Do not add: what a class name already says, generic advice, one-off fixes, multi-paragraph explanations where one line does.

## Templates

Root file:

```markdown
# Acme Dashboard
Real-time analytics dashboard (Next.js, PostgreSQL).

## Commands
| Command | Does |
|---|---|
| `pnpm dev` | dev server on :3000 |
| `pnpm test` | unit tests (Vitest) |
| `pnpm e2e` | Playwright against a local build |
| `pnpm lint` | ESLint and type check |

## Rules
- Uses pnpm; never commit `package-lock.json`.
- Database access only through `src/db/client.ts`; the import-boundary lint rule enforces it.
- After any change to `src/api/schemas/`, run `pnpm test:contract`.

## More
- Testing: `.claude/rules/testing.md`
- API handlers (path-scoped): `.claude/rules/api.md`
```

Topic rule file:

```markdown
---
paths:
  - "src/api/**/*.ts"
---
# API handlers
- Validate request bodies with the schemas in `src/api/schemas/` (contract test: `pnpm test:contract`).
- Return errors through `src/api/errors.ts`; do not throw raw `Error` objects.
```

Boundary file (nested `CLAUDE.md` or `AGENTS.md`), only what the code cannot say:

```markdown
# billing/
Owns invoices and payment reconciliation.

## Source of truth
Prices come from `billing/prices.ts`; nothing else computes them.

## Invariants
- Amounts are integer cents. Mechanism: the `Money` type; the build fails on `number`.

## Gotchas and accepted debt
- `legacy_invoice.ts` stays until the 2023 exports are migrated; do not copy its pattern.

## Why
Reconciliation runs nightly, so handlers must be idempotent.
```

Shared source for several agent tools: keep the shared rules in `AGENTS.md`, and make `CLAUDE.md`

```markdown
@AGENTS.md

## Claude Code
- Use the `session-handoff` skill before ending long sessions.
```

## Examples of rules worth keeping at the root

These apply to every task and are concrete enough to check:
- "Any step that changes external state (publish, deploy, post, push) ends by reading the artifact back (fetch the URL, re-open the ticket) and comparing it with the intent; the tool's return value is not evidence."
- "Workers that produce more than a short status write results to a file and return the path."
- "Start answers with the finding; no sections for one or two paragraphs."

## Anti-patterns

| Avoid | Why | Instead |
|---|---|---|
| everything in the root | bloated, loads for every task | split by topic and scope |
| too many categories | fragmentation | consolidate related topics |
| deep nesting of imports | hard to follow, loads more than intended | flat structure with paths |
| duplicating defaults | the agent already knows | only override what differs |
| a separate wiki for agent context | goes stale unnoticed | context next to the code it describes |
| invariants without mechanisms | silent drift | add the test, lint rule or hook in the same change |

## Before and after

Before: a 400-line `CLAUDE.md` with code style, testing, TypeScript and git sections, three rules that contradict each other, and a "Current focus" line from last month.

After: a 30-line root with commands and four universal rules, `.claude/rules/testing.md`, `.claude/rules/typescript.md` (path-scoped to `**/*.ts`), `.claude/rules/git.md`, a deletion table with eleven entries the user approved, the contradictions resolved as the user decided, the dated line removed, and `instruction_audit.py --strict` wired into CI.
