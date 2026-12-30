# Tour format and ordering

A `.tour` file is JSON in the CodeTour format. Tours live in `.tours/` (also recognized: `.vscode/tours/`, `.github/tours/`). Name files `<persona>-<focus>.tour`; for a numbered series use `1-setup.tour`, `2-core-concepts.tour`.

## Top-level fields

```json
{
  "$schema": "https://aka.ms/codetour-schema",
  "title": "Request path: new joiner",
  "description": "Who this is for and what they will understand afterwards.",
  "ref": "main",
  "isPrimary": false,
  "nextTour": "2 - Core architecture",
  "steps": []
}
```

| Field | Required | Notes |
|---|---|---|
| `title` | yes | Display name; `nextTour` of another tour must match it exactly |
| `steps` | yes | Ordered list, non-empty |
| `description` | no | Tooltip: who the tour is for and the outcome |
| `ref` | no | Branch, tag or commit; see the `ref` table in SKILL.md. Omit to read files from disk |
| `isPrimary` | no | Marks the tour offered first to a new contributor; keep one per repository |
| `nextTour` | no | Title of the tour that follows; chains a series |
| `when` | no | Condition for showing the tour (for example a platform check); use sparingly |

Versioning choices: no `ref` for tutorials where the reader edits code during the tour; current branch for branch-specific features; a commit for content that must not drift; a tag for release-specific tours.

## Step types

| Type | When | Shape |
|---|---|---|
| Content | intro or closing only, at most two, never first | `{ "title": "Next steps", "description": "You can now trace any request end to end." }` |
| Directory | orient the reader to a module | `{ "directory": "src/services", "title": "Service layer", "description": "..." }` |
| File + line | the workhorse | `{ "file": "src/auth/middleware.ts", "line": 42, "title": "Auth gate", "description": "..." }` |
| Selection | one block matters more than the file | see below |
| Pattern | the line drifts often | `{ "file": "src/app.ts", "pattern": "export default class App", "title": "Application entry", "description": "..." }` |
| URI | a PR, issue or dashboard the user provided | `{ "uri": "https://example.com/acme/repo/pull/456", "title": "The PR", "description": "..." }` |

Selection step:

```json
{
  "file": "src/core/pipeline.ts",
  "selection": { "start": { "line": 15, "character": 0 }, "end": { "line": 34, "character": 0 } },
  "title": "Request pipeline",
  "description": "This block wires validation, auth and downstream execution in that order."
}
```

Rules the validator enforces: `file` relative to the repository root with no leading `/` or `./`; line numbers 1-based and in range; `pattern` is a regular expression that must match a line in the file; one anchor kind per step (`file`, `directory` or `uri`).

## Optional step features

Use only when they help the reader; the editor extension renders them, plain viewers do not.

- **Step references:** `[#3]` links to step 3; `[Other tour title]` or `[Other tour title#2]` links to another tour.
- **Command links:** `[run tests](command:workbench.action.tasks.test)` executes an editor command when clicked.
- **Shell commands:** a line starting with `>>` in the description (for example `>> npm test`) is offered as a runnable terminal command. Only include commands that are safe to run and that exist in the project.
- **Code blocks:** a fenced block in a description can be inserted into the open file; useful for interactive tutorials where the reader writes code.
- **Variables:** `{{VARIABLE_NAME}}` in descriptions expands environment values; avoid them in shared tours.
- **`commands`:** an array of editor commands run when the step opens; **`view`:** a view to focus.

## Writing descriptions (SMIG)

| Part | Question | Example |
|---|---|---|
| Situation | What is the reader looking at? | "This middleware runs before every route under `/api`." |
| Mechanism | How does it work? | "It reads the session cookie, loads the user with `getUser()` and attaches it to `req.user`." |
| Implication | Why does it matter for this persona? | "Every handler you write can rely on `req.user`; you never parse cookies yourself." |
| Gotcha | What would a smart reader get wrong? | "Health checks skip this middleware, so `req.user` is undefined there." |

Two to five sentences per step. Name real symbols. Connect to previous steps.

## Narrative arc

1. Orientation: a `directory` or `file` step (README or the source root)
2. High-level map: 1-3 directory steps for the major modules
3. Core path: file and line steps following real execution or data flow
4. Edge case or gotcha
5. Closing: what the reader can now do and which tour or file to open next

## Ordering heuristics

`scripts/tour_order.py` computes these signals from the import graph of Python and JavaScript/TypeScript files. Treat them as a starting order, then read the code.

- **Fan-in (importance):** files imported by many others are widely depended upon; explain them early, right after the entry point.
- **Fan-out (scope):** files importing many others give a broad view; good for overview steps.
- **Entry-point score:** conventional entry names (`main.py`, `__main__.py`, `app.py`, `manage.py`, `wsgi.py`, `index.ts`, `main.ts`, `server.ts`, `app.js`, `main.go`, `main.rs`, `Program.cs` and similar) +3; at the root or one level deep +1; fan-out in the top 10% +1; fan-in in the bottom 25% +1. Root README +5, other root Markdown +2.
- **Breadth-first reading order:** from the top code entry point, following imports forward. Depth 0 is the entry, depth 1 its direct dependencies (core types, config, main modules), depth 2 feature modules and services, depth 3 and beyond supporting utilities. Treat depth as a structural signal only: it does not dictate step numbers. Order and emphasis follow what this reader needs to learn, with prerequisites (layer or concept definitions) before the steps that rely on them; pick the most illustrative files and use fan-in to choose.
- **Mutual-import clusters:** files that import each other belong in one step.

Placement of non-code stops:

| Stop | Place it |
|---|---|
| README | step 1 when it explains purpose; otherwise the entry point is step 1 |
| API docs, architecture docs | right after the code they describe |
| Container build file | after the entry point and main modules: how the app is packaged |
| Compose or orchestration manifests | after the container build file |
| Database schema or migrations | next to the data model code |
| API schema (GraphQL, OpenAPI, protobuf) | next to the handlers that implement it |
| CI pipeline | near the end: how code is tested and shipped |
| Config files | woven into the code steps that read them, not grouped together |

Include one or two non-code stops when the project has meaningful docs, infrastructure or schemas.

## Persona notes

- **PR reviewer:** cover changed files first; anchor to the head revision; call out invariants the change must keep and the riskiest hunk.
- **RCA investigator:** follow the causality chain from trigger to failure; anchor log statements, metrics and alerts that would have shown it.
- **Security reviewer:** trust boundaries, authentication and authorization checks, input validation, secret loading.
- **Refactorer:** seams where code can be cut, hidden dependencies (globals, singletons, import side effects), a safe extraction order.
- **External contributor:** safe areas to change, conventions, landmines, how to run tests.

## Drift control

- Tours rot when code moves. Prefer `pattern` anchors for files that change often, and re-run `scripts/validate_tour.py` after refactors.
- For tours kept in the repository, run the validator in CI on pull requests that touch `.tours/` or the anchored files, and fail on errors.
- Link primary tours from the README or contributing guide so new contributors find them.
