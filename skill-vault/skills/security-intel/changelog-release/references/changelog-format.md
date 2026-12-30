# Changelog format and writing rules

## Keep a Changelog layout

```markdown
# Changelog

All notable changes to this project are documented in this file.
The format follows Keep a Changelog and the project uses Semantic Versioning.

## [Unreleased]

## [1.2.0] - 2026-01-15

### Breaking changes
- **api**: `/v1/users` removed (#123). Migration: call `/v2/users`; the response field `id` is now `userId`.

### Security
- Parser updated for CVE-XXXX-YYYY (#130)

### Added
- **auth**: sign in with an OAuth provider (#120)

### Changed
- Checkout page loads 40% faster (p95, same dataset) (#115)

### Deprecated
- Old authentication API; use v2. Removal planned for 2.0.0.

### Removed
- Legacy payment gateway (#110)

### Fixed
- Login no longer times out after 30 s idle (#118)

[Unreleased]: https://example.com/acme/app/compare/v1.2.0...HEAD
[1.2.0]: https://example.com/acme/app/compare/v1.1.0...v1.2.0
```

Breaking changes always come first. Omit empty sections. Version headers link to compare URLs through the reference lines at the bottom. Keep `[Unreleased]` at the top for hand-curated notes; when releasing, move its content into the new version by hand (the script never deletes it).

## Commit type to section

| Type | Section | Bump |
|---|---|---|
| any with `!` or a `BREAKING CHANGE:` footer | Breaking changes (plus its own section) | major (minor while 0.y.z with `--major-version-zero`) |
| `feat` | Added | minor |
| `fix` | Fixed | patch |
| `perf`, `refactor` | Changed | patch |
| `security` | Security | patch |
| `deprecated` | Deprecated | patch |
| `remove` | Removed | patch |
| `revert` / `Revert "..."` | Removed, unless the reverted commit is in the same range (then both drop out) | patch |
| `docs`, `test`, `build`, `ci`, `chore`, `style` | Internal (only with `--include-internal`) | none |

Override per repository with `--type-bump type=level` (for example `refactor=none`). Merge commits and revert-of-revert pairs never appear as entries.

## Writing rules

- One bullet is one user-visible change. Lead with impact, in the user's words: "You can export reports to CSV", not "Refactor ExportService".
- Combine related commits and all commits of one PR into a single bullet; cite `(#PR)` or the short SHA.
- Every breaking change states the migration step; `TODO(migration)` left by the script must be replaced before the notes ship.
- Security fixes go in Security, described without exploit details.
- Numbers beat adjectives; cite how a performance number was measured.
- Describe deltas, not repeats: read the previous release's notes first. If the previous release introduced a feature, this one says what changed about it ("now the default", "now also supports X").
- Exclude purely internal refactors, CI and docs-only work unless they affect users.
- Unclear commit subject: read `git show --stat <sha>` (and the diff if needed) before writing the bullet.
- Attribution only on an exact match (PR number or commit author). Use `@username` or the author name; never e-mail addresses; skip bots.
- Date every version header (`YYYY-MM-DD`).

## Quality check before writing to the file

- [ ] Each bullet is user-meaningful, not implementation noise.
- [ ] Breaking changes have migration actions; no `TODO(migration)` left.
- [ ] No duplicate bullets across sections.
- [ ] Non-conventional commits reported by the script were reviewed and either rewritten into bullets or consciously left out.
- [ ] The entry was shown to the user before `--write`.

## Calendar versioning

Some projects version by date (`YYYY.MDD.P`, `YYYY.MM.DD`) instead of semver. Then do not compute bumps from commit types: take the version from the project's release script or the maintainer, and keep stable notes keyed to the stable version even when pre-release builds (`-canary.N`, `-beta.N`) exist. The `notes` subcommand still works with any `--version` label.
