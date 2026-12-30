# Deciding which directories earn a nested instruction file

Use this before proposing a nested `CLAUDE.md` or `AGENTS.md` (step 5 of the audit, or when bootstrapping a large repository). The root file always exists; a subdirectory file exists only when the directory is complex or a distinct domain, because every extra file is more context to keep true.

## Score matrix

Measure each candidate directory (depth up to 3 by default). `python3 "$SKILL_DIR/scripts/dir_score.py" --root <repo>` computes the first five rows and, optionally, the last three.

| Factor | Weight | High when | Source |
|---|---|---|---|
| File count | 3x | more than 20 | `dir_score.py` |
| Subdirectory count | 2x | more than 5 | `dir_score.py` |
| Code ratio (source files / all files) | 2x | above 70% | `dir_score.py` |
| Own configuration (its own manifest, lint or test config) | 1x | present | `dir_score.py` |
| Module boundary (`index.*`, `__init__.py`, `mod.rs`, `go.mod`, package manifest) | 2x | present | `dir_score.py` |
| Symbol density | 2x | more than 30 symbols | LSP or ast-grep, else `--symbols` (regex estimate) |
| Export count | 2x | more than 10 exports | LSP or ast-grep, else `--symbols` |
| Reference centrality (other directories that import it) | 3x | more than 20 references | LSP find-references or ast-grep import search; mark "unmeasured" when none is available |

Each factor scores 0 (not high), 1 (partly: at least half the threshold) or 2 (high), multiplied by its weight and summed. Optional rows that were not measured count 0 and are marked unmeasured in the report; they never block the decision.

## Decision

| Score | Action |
|---|---|
| root | always create (or keep) |
| above 15 | create a nested file |
| 8 to 15 | create only when the directory is a distinct domain with rules the parent does not cover |
| below 8 | skip; the parent covers it |

A high score is a candidate, not an order: the user approves each new file, and the file must contain something the code cannot show (invariants, gotchas, source of truth). A directory with nothing to say gets no file however high it scores.

## Size budget

| File | Lines | Content |
|---|---|---|
| Root | 50-150 (aim under 50, ceiling 100 for this skill's audit) | what applies to every task |
| Nested | 30-80 | overview in one line, where to look, conventions that differ from the parent, anti-patterns |

A nested file never repeats its parent. Use telegraphic lines. When an existing file is updated, edit it in place; do not regenerate it wholesale and lose what the owner added.

## Discovery scale for large repositories

When a repository is too large to read in one pass, split exploration across read-only subagents (one task each: structure, entry points, conventions, forbidden patterns, build and CI, tests). Scale the count with the repository, not a fixed number:

| Factor | Threshold | Extra explorers |
|---|---|---|
| Files | more than 100 | 1 per 100 files |
| Lines | more than 10,000 | 1 per 10,000 lines |
| Directory depth | 4 or more | 2 for deep modules |
| Files over 500 lines | more than 10 | 1 for hotspots |
| Monorepo | detected | 1 per package |
| Languages | more than 1 | 1 per language |

Cap it at what the host allows and what the user is willing to spend; small repositories need none. Explorers report, they do not write instruction files.

## Pitfalls

- Scoring by size alone: a 40-file directory of generated code scores high and needs no file (exclude generated and vendored trees).
- Treating "unmeasured" as zero evidence of low centrality; say it was not measured.
- Creating files for every directory above 8: the instruction set then costs more than it saves.
