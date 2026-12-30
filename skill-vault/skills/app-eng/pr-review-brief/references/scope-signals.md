# Scope, noise and breaking-change signals

`scripts/scope_creep.py` uses cheap, deterministic signals. They are review prompts, not proof that a change is wrong, unrelated or breaking. Name the evidence; never turn a heuristic label into a claim about the author's motivation.

## Relatedness

The script tokenizes the intent and each changed path, drops common branch words (`fix`, `feat`, `change`, `update`, ...) and computes:

`relatedness = shared intent/path tokens / usable intent tokens`

A file with at least one shared token goes to `in_scope`; a file with none goes to `likely_creep`. This favors recall. A zero score can mean a vague intent or an indirect but necessary file: verify the connection before recommending a split.

## Subsystems

The first path component is the subsystem; root files are `(root)`. Name three or more subsystems in the brief even when every path is justified. Subsystem count is context, not a failure threshold.

## Added dependencies (`new_deps`)

Read from added lines in `requirements*.txt`, the dependency sections of `package.json`, and PEP 621 or Poetry sections of `pyproject.toml`. A package removed and re-added in the same diff is a version or constraint edit, not a new dependency. Lockfiles are not parsed: transitive churn hides the direct addition.

## Public API renames (`api_renames`)

A removed `def`, `async def` or `class` paired with a nearby added declaration of the same kind in one hunk, within 12 diff lines. A declaration removed and re-added under the same name counts as an edit, not a rename. Adjacent unrelated delete-and-add can still look like a rename: check call sites before calling it an API break.

## Breaking candidates (`breaking_candidates`)

Removed surface that callers, clients or running deployments may still depend on. A removed item that reappears anywhere in the diff under the same name (moved, reformatted) is not reported. Test files are ignored.

| Kind | Detected from | Confirm with |
|---|---|---|
| `route_removed` | Removed `app/router/server.get|post|...('path'`, `@GetMapping("path")`, `@x.get("path")` | grep the route in clients, docs, API specs |
| `export_removed` | Removed `export interface|type|class|function|const|enum Name` | grep importers of `Name` |
| `public_symbol_removed` | Removed top-level Python `def`/`class` without leading underscore | grep `from module import Name` and `module.Name` |
| `graphql_type_removed` | Removed `type|input|enum|interface|union Name` in `.graphql`/`.gql` | query usage in clients |
| `env_var_removed` | An env var no longer read anywhere in the diff (`process.env.X`, `os.environ`, `os.getenv`, `import.meta.env.X`, `System.getenv`) | deployment config still setting it is harmless; code elsewhere still reading it is not |
| `file_deleted` | A deleted source file | grep importers of the module |
| `destructive_sql` | Added `DROP TABLE`, `DROP COLUMN`, `DROP INDEX`, `TRUNCATE`, `RENAME COLUMN`, `SET NOT NULL` | two-phase migration plan, default for NOT NULL, backup |

`env_added` lists variables the change starts reading. Each one must be set in every environment before deploy, and documented in the env example file.

## Config, CI and build edits (`config_edits`)

- `.github/`, `.gitlab-ci*`, `.circleci/` paths: CI
- `Dockerfile`, Docker Compose, Make, CMake, Meson, Procfile: build
- `.toml`, `.yml`, `.yaml`: config

These often have legitimate cross-cutting reasons. Prefer **justify** when the change cannot build, test or deploy without the edit; prefer **split** when the edit changes infrastructure policy on its own.

## Oversized hunks

Hunk churn is added plus removed lines; context lines do not count. Default threshold: more than 80 changed lines in one hunk. It exposes mixed or hard-to-review edits; it is not a PR size limit. Change `--hunk-threshold` only for a documented repository reason, never to silence the warning.

## Formatting-only files

Same number of removed and added lines, and each pair is identical after removing all whitespace. Intentionally narrow: reordered imports, quote-style changes and formatter rewrites that move lines may not qualify.

## Noise ratio

Counted in code files only:

- `comment_only`: changed lines that are only a comment
- `blank_only`: changed blank lines
- `whitespace_only`: removed/added line pairs in one hunk that differ only in whitespace (exact moves do not count)

`noise_ratio = noise lines / changed code lines`. Under 0.10 is `CLEAN`, under 0.30 is `NOISY`, otherwise `VERY_NOISY`. A comment the intent required (documenting the fix) is not noise; a reformatted neighbor function is. Report noisy files as candidates to drop from the PR.

## Source and test counts

`source_files` and `test_files` in `stats`. Source changes with no test changes are worth one line in the brief; deleted tests without deleted code are worth a flag.

## Recommendation matrix

| Evidence | Default action |
|---|---|
| Path overlaps intent, no independent signal | Keep |
| No path overlap, separate subsystem | Split |
| New dependency unrelated to the intent | Split |
| Public API rename or breaking candidate not required by the intent | Split |
| CI or build edit required for the change to work | Justify |
| Formatting-only or noisy file mixed into a behavior change | Split |
| Oversized hunk holding one coherent algorithm | Keep or justify |
| Oversized hunk holding separable concerns | Split by hunk or file |

When evidence is ambiguous, prefer split. Empty arrays are evidence too: say "no signal detected", not "the diff is in scope".
