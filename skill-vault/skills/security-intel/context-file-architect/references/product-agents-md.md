# Product repository AGENTS.md

A product repository keeps one instruction source for every agent tool: the root `AGENTS.md`. `CLAUDE.md` imports it and adds only Claude-specific lines. Architecture lives in `docs/ARCHITECTURE.md` and `docs/adr/`; the boundary rules live only in the fitness config that ARCHITECTURE.md links to.

## Rules

1. `AGENTS.md` lists the test, lint and fitness commands from the project's single entry point (project-scaffold step 7) and links the module map in `docs/ARCHITECTURE.md`. Every command is one that CI runs; verify each before writing it.
2. When `CLAUDE.md` exists, its first line is `@AGENTS.md`. Do not symlink `CLAUDE.md` to `AGENTS.md`: a symlink breaks on checkouts without symlink support and leaves no place for Claude-only lines.
3. `docs/ARCHITECTURE.md` and the ADRs are linked, not imported. An `@` import loads the whole file every session; the agent opens them when a task touches a boundary.
4. `CLAUDE.md` stays under 200 lines, the hard limit; with the import it is usually under 20. The root budget of SKILL.md step 5 (aim under 50) applies to `AGENTS.md`.

Do not restate boundary rules or ADR decisions in either file; name the command that enforces them instead.

## AGENTS.md

```markdown
# <Product>
<One-line description: what it does and for whom.>

## Commands
| Command | Does |
|---|---|
| `make setup` | install dependencies from the lockfile |
| `make test` | unit and integration tests |
| `make lint` | lint and format check |
| `make lint-boundaries` | fitness: module boundary check from the fitness config; exit 1 on a forbidden import |
| `make check` | everything CI runs: lint, typecheck, test, lint-boundaries |

Run `make check` before declaring a change done.

## Architecture
- Module map and allowed dependency direction: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), section Module map.
- Decisions: [docs/adr/](docs/adr/); a change that adds a dependency or moves a boundary needs a new ADR.
- Boundary rules live only in the fitness config linked from ARCHITECTURE.md; `make lint-boundaries` enforces them.

## Rules
- <Critical override of default behaviour, with the mechanism that fails when it is broken.>
```

Replace the `make` targets with the project's runner (`package.json` scripts, `justfile`, pyproject tasks) and keep the same verbs. Without a boundary checker (stacks other than TypeScript and Python), the fitness row names the build-system or ratchet command that holds the boundary.

## CLAUDE.md

```markdown
@AGENTS.md

## Claude Code
- <Claude-only line, for example a skill or hook this repository relies on.>
```

## Verification

- `python3 "$SKILL_DIR/scripts/instruction_audit.py" --root <repo> --strict` exits 0 with no `TWO_SOURCES` finding.
- The audit's file list holds `AGENTS.md` and `CLAUDE.md` only; `docs/ARCHITECTURE.md` or an ADR in it means one was imported.
