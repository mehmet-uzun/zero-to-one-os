# Existing release tools and optional automation

## Use the repository's configured tool first

If the repository already has a release or changelog tool configured, run that tool instead of the bundled script, and use the script only to cross-check (`next`, `refs --verify`). Detect it from configuration files:

| Signal in the repository | Tool | Typical command |
|---|---|---|
| `.releaserc*`, `release.config.*`, `"release"` key in `package.json` | semantic-release | runs in CI on push; locally `npx semantic-release --dry-run` |
| `release-please-config.json`, `.release-please-manifest.json` | release-please | CI opens a release PR; merge it to tag |
| `.changeset/` directory | changesets | `npx changeset version`, then publish |
| `cliff.toml` | git-cliff | `git cliff --unreleased`, `git cliff -o CHANGELOG.md` |
| `[tool.commitizen]` in `pyproject.toml`, `.cz.toml` | commitizen | `cz bump --changelog --dry-run` |
| `.versionrc*` | standard-version style | `npx standard-version --dry-run` |
| `goreleaser.yml` / `.goreleaser.yaml` | GoReleaser | `goreleaser release --snapshot --clean` (dry run) |
| a release script in `scripts/` or a `release` Makefile target | project script | read it before running |

Prefer the dry-run or preview mode first and show the output. Never install a new release tool into the project as part of a release; proposing one is a separate change.

Quick comparison for choosing a tool (only when the user asks to set one up):

| Need | Good fit |
|---|---|
| Fully automatic release on every merge to the default branch | semantic-release |
| Reviewable release PR that accumulates changes | release-please, changesets |
| Monorepo with per-package intent written by contributors | changesets |
| Changelog only, fast, highly templated | git-cliff |
| Python project with version files and commit checks | commitizen |

## Monorepo changelogs

| Approach | When | Trade-off |
|---|---|---|
| One root changelog | product-wide releases, small teams | simple, loses package detail |
| Per-package changelogs | independent versions, large teams | clear ownership, harder overview |
| Hybrid | root summary plus package details | most informative, most upkeep |

Scope commits by package (`feat(payments): ...`); unscoped commits go to the root changelog; a change touching several packages gets one scoped commit per package. The root changelog aggregates breaking changes from every package.

## Optional CI automation (separate PR, user-approved)

- Lint commit subjects or PR titles in CI, for example a job running `python3 <path>/release_tool.py lint --from origin/<default> --to HEAD --strict`, or a PR-title check in conventional format when the repository squash-merges.
- Generate draft release notes on tag push; require human approval before notes are written into `CHANGELOG.md` on the default branch.
- Release note categories for the platform's generated notes (for GitHub, `.github/release.yml` with label-based categories and exclusions for bots).
- Keep an `[Unreleased]` section for curated notes; document the bump rules in the contributing guide.
- Recommend branch protection with required checks and reviews; do not change repository settings yourself.
