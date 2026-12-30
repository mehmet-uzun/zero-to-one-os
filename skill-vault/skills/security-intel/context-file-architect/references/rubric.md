# Instruction file rubric and report

## Score (100 points per file)

| Criterion | Points | Full marks | Partial | Zero |
|---|---|---|---|---|
| Commands and workflows | 20 | build, test, lint, run and deploy commands present, copy-paste ready, verified | basic commands only (10), several missing (5) | none |
| Architecture clarity | 20 | entry points, key directories, module relationships and sources of truth named | directory list only (10), vague (5) | none |
| Non-obvious patterns | 15 | gotchas, workarounds, edge cases, the why behind unusual choices | some (10), minimal (5) | none |
| Conciseness | 15 | every line adds information, no filler, no repetition of code or other files | some padding (10), verbose (5) | mostly filler |
| Currency | 15 | commands run, paths exist, stack is current (audit has no errors) | minor staleness (10), several stale references (5) | severely outdated |
| Actionability | 15 | instructions are concrete and executable, paths are real | mostly (10), some vague lines (5) | theoretical |

Grades: A 90-100 comprehensive, current, actionable; B 70-89 minor gaps; C 50-69 missing key sections; D 30-49 sparse or outdated; F 0-29 missing or severely outdated.

Score a path-scoped rule file on the criteria that apply to its scope; it does not need architecture or command sections.

## Red flags

- Commands that would fail: wrong paths, missing scripts or targets, missing dependencies.
- References to deleted files or folders; links and `@` imports that do not resolve.
- Two instructions that contradict each other, inside one file or across user, project and rule files.
- The same instruction repeated in several files (one copy goes stale first).
- Template text that was never adapted; generic advice that is not specific to the project.
- Dated or session-specific values ("current task", "as of", dates) in files loaded every session.
- TODO items that were never completed.
- A root file over 100 lines; topic material that applies to one part of the tree loading for every task.
- Invariants stated with no mechanism that would catch a violation.
- Run-it procedures with no read-back check, or environment exported in one step and assumed in the next (see [executable-subset.md](executable-subset.md)).

## Report format (before any edit)

```markdown
## Instruction file report: <repo>

### Summary
- Files: <n> (root <lines> lines; rules <n>; nested <n>; imports <n>)
- Average score: <n>/100; files needing changes: <n>
- Audit: <errors> errors, <warnings> warnings (`instruction_audit.py --strict`)
- Where a cold reader would guess: <one or two sentences>

### Contradictions (need your decision)
1. "<A>" (<file:line>) vs "<B>" (<file:line>): which wins, or conditional?

### Per file
#### ./CLAUDE.md (root): 64/100, C
| Criterion | Score | Notes |
|---|---|---|
| Commands | 10/20 | `npm run e2e` does not exist |
| ... | | |
Issues: <list>
Dead references: <file:line, claim, actual state>
Proposed: <moves, deletions, additions, mechanisms>

### Proposed change set (in order)
1. <change>, mechanism: <test, lint rule, hook, review-only>, reason: <why first>
```

## Mechanism map

| Claim kind | Example | Mechanism that fails when it stops being true |
|---|---|---|
| Reference to a file, command or symbol | "Auth lives in `src/auth/`", "run `npm run e2e`" | doc-reference test: `instruction_audit.py --strict` in CI |
| Structure and convention | "Handlers go in `src/api/handlers/`" | lint rule or import-boundary rule that cites the convention |
| Type-level rule | "Never import the legacy client" | banned import or path mapping that breaks the type check |
| Behaviour | "The endpoint answers within 200 ms", "the export format is stable" | performance or contract test in the repository |
| Process | "Every external mutation is read back before reporting success" | hook or required check; otherwise review-only, marked as such |
| The checks themselves | "Tests may not be deleted to pass" | protected paths or code owners on tests and CI config, a check that fails if they shrink |

A mechanism must be able to fail: a test that never exercises the path it guards does not count. Review by an agent counts only when its verdict can block the change.

CI snippet for the doc-reference test (adapt the path to where the script lives in the repo):

```bash
python3 tools/instruction_audit.py --root . --strict
```
