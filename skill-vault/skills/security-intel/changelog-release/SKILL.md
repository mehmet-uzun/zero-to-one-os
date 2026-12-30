---
name: changelog-release
description: "Generate a changelog or release notes from commit history and cut a release: next semver, version bump, tag the release, hotfix release, roll back a release. TR: changelog üret, sürüm notu, sonraki sürüm numarası, versiyon artır, tag at, hotfix, sürümü geri al."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Changelog and release

Turn commit history into an auditable changelog entry, compute the next version from the commits, and, when asked, cut the release: bump every manifest that carries the version and prove it, open the release PR, tag the merge commit, follow every side effect of the tag, hand credential-bound publishing to the human as the last step, and run hotfix and rollback flows.

`SKILL_DIR` below is the folder that contains this file. The script does parsing, version arithmetic and rendering deterministically; the wording for users and every external action stay with you and the user.

## When to use

- "Generate the changelog", "release notes for v1.4.0", "what changed since the last release".
- "What version is next?", "does this need a major bump?", "bump the version".
- "Cut / tag / ship the release", "hotfix release", "roll back the release", "announce the release".

## When not to use

- An independent go/no-go verdict on a release candidate, or the minimum version derived from the diff itself (not the commit messages): `release-gate`. Run it before tagging when the stakes are high.
- Writing a PR body in general: `pr-open`. Watching CI and merging the release PR: `pr-shepherd`.
- Recovering from a git mistake that is not a release (lost commits, a bad rebase): `git-recovery`.
- Deploying an application to an environment (no versioned release): a deployment method.

## Requirements

- git and python3 3.9+ (`scripts/release_tool.py`, standard library only, no network).
- Optional: the platform CLI (`gh`) for the release PR, run lookups and the release object; the project's package manager and registry CLI. Publishing that needs the maintainer's credentials or 2FA is run by the human.

## Modes

| Mode | Output | Writes |
|---|---|---|
| Notes | changelog entry or release notes, shown first | `CHANGELOG.md` only after the user approves |
| Version | current, bump, next version and tag | nothing |
| Release | bumped manifests, release PR, tag, verified publication | branch, PR, tag (each approved) |
| Hotfix | patch release from the last tag with picked commits | notes commit, tag (approved) |
| Rollback | revert of a released change | revert commit or revert PR (approved) |
| Announcement | channel-specific write-ups | nothing is posted by the agent |

## Steps

1. **Use the repository's own tool if it has one.** Look for semantic-release, release-please, changesets, git-cliff, commitizen, GoReleaser or a release script ([references/tooling.md](references/tooling.md)). If one is configured, run it in dry-run mode and use the bundled script only to cross-check. Read the release docs and the tag-triggered workflows before anything else.

2. **Fix the range.** Pin the end to the release source commit (a tested pre-release's commit, or the commit you will tag), not a moving HEAD:

   ```bash
   python3 "$SKILL_DIR/scripts/release_tool.py" range --to <source-ref> [--tag-pattern 'v*']
   ```

   Without a previous tag the range starts at the root commit. To regenerate notes for an existing tag pass `--to <tag>`; the range then ends at that tag and starts at the tag before it. For a stable release after pre-release tags (`v1.4.0-rc.1`), add `--tag-exclude '*-*'` to every subcommand so the range and the current version start at the last stable tag; `--from <tag>` sets both explicitly.

3. **Lint and read the commits.**

   ```bash
   python3 "$SKILL_DIR/scripts/release_tool.py" lint --to <source-ref>
   git log --no-merges --format='%h %s' <from>..<source-ref>
   ```

   Non-conventional commits are not errors for the release; you write their bullets by hand after `git show --stat <sha>`. Also collect merged PRs in the range (`gh pr list --state merged --search "merged:>=<last-tag-date>" --json number,title,author,labels`) to combine commits per PR.

4. **Compute the next version.**

   ```bash
   python3 "$SKILL_DIR/scripts/release_tool.py" next --to <source-ref> [--prerelease rc] [--major-version-zero]
   ```

   Breaking (`!` or `BREAKING CHANGE:` footer) is major, `feat` minor, `fix`/`perf`/`refactor`/`security`/`revert` patch, docs and CI changes none. `release_needed: false` means there is nothing to release. Confirm the version with the user before any write; check that no open release branch or PR already claims it ([references/release-execution.md](references/release-execution.md), section 1). Calendar-versioned projects take the version from their release script instead.

5. **Draft the notes and show them.**

   ```bash
   python3 "$SKILL_DIR/scripts/release_tool.py" notes --to <source-ref> --version <X.Y.Z> --repo-url auto [--contributors]
   ```

   The script puts Breaking changes first, maps types to Keep a Changelog sections, drops merge commits and revert pairs, collapses commits of one PR into one bullet, links the version to a compare URL and lists contributors without e-mail addresses. Then edit for readers: one user-visible change per bullet, impact first, migration step for every breaking change (replace each `TODO(migration)`), deltas against the previous release's notes ([references/changelog-format.md](references/changelog-format.md)). Present the draft before writing anything.

6. **Write the changelog without clobbering history.** Read the existing file first. If it already has a section for this version, ask: keep it, update specific sections, or regenerate (`--replace`). Never overwrite silently.

   ```bash
   python3 "$SKILL_DIR/scripts/release_tool.py" notes --to <source-ref> --version <X.Y.Z> --repo-url auto --write CHANGELOG.md
   ```

   The entry is prepended below `[Unreleased]` (which is left intact; move its curated content by hand) and the compare link is added to the reference lines. Exit code 3 means the section exists.

7. **Release mode** (each external action approved by the user): follow [references/release-execution.md](references/release-execution.md): clean tree and green default branch; bump every version carrier and prove it with `refs --verify`; release branch and PR (body per `pr-open`, checks and merge per `pr-shepherd` with `--match-head-commit`); tag the PR's merge commit with an annotated tag after checking package version = tag = runtime version and that the tagged commit contains the release workflow; push the tag only right after explicit approval; follow every workflow the tag triggers; hand a credential-bound publish to the human as one final command; verify the published chain by content.

8. **Hotfix or rollback**: [references/hotfix-and-rollback.md](references/hotfix-and-rollback.md). Hotfix: cherry-pick the chosen commits onto the last tag, mark commits already picked in earlier hotfixes, patch bump only, notes commit on the default branch first and then onto the tag. Rollback: revert according to the merge shape that actually landed, stop when unsure, revert PR if protection blocks a push, report with evidence-based status words.

9. **Announcements** (optional): [references/announcements.md](references/announcements.md). Separate external and internal notes; one write-up per audience and channel; the user posts them.

10. **Keep state for multi-step work.** Write each step's output to a file in a release work directory (session scratch by default, never committed) and record progress in `state.json` there:

    ```json
    {"version": "1.4.0", "source_ref": "<sha>", "status": "in_progress",
     "steps": {"range": "done", "notes": "approved", "bump": "done", "release_pr": "#57 merged",
               "tag": "pending-approval", "publish": "pending", "verify": "pending"},
     "artifacts": ["notes-1.4.0.md", "refs-verify.json"]}
    ```

    On a new session read it, show where the release stopped, and ask whether to resume or start over. Stop at the approval points: version, notes before writing, tag push, publish.

## Verification

- `release_tool.py next` output matches the version in every manifest, and `refs --version <new> --old <old> --verify` exits 0 (remaining hits explained or excluded).
- The changelog diff shows one new section, older sections unchanged, no `TODO(migration)` left.
- Release mode: the tag points at the PR's merge commit (`git rev-list -n1 vX.Y.Z` equals `mergeCommit.oid`); every tag-triggered run is terminal and green, or each failure is reported; the registry, feeds and docs serve the new version by content check.
- Report states exactly what was proven ("tagged and published", "merged, not published", "revert PR open").
- Script health: `python3 -m unittest discover -s "$SKILL_DIR/scripts" -p 'test_*.py'` passes.

## Pitfalls

- Notes for `..HEAD` when the release ships an earlier source commit; commits after it belong to the next release.
- Parsing merge commits or reverted work into the notes; treating docs and chore changes as features.
- Breaking changes without a migration step.
- Overwriting or reordering earlier changelog sections; deleting the `[Unreleased]` content.
- Tagging HEAD after other merges landed behind the release PR; lightweight tags.
- Reusing or moving a tag whose version was published; republishing the same version after a partial failure.
- Calling a release done from a green tag workflow alone; a docs deploy or feed update can still be broken.
- Running a credential-bound publish yourself, printing secrets, or reading keys from dotfiles.
- `git add -A` in a release commit; stage the bump and changelog files explicitly.
- Planning a keyless (trusted publisher) release for a package that does not exist on the registry yet: the first publish is manual, see release-execution section 6.
- Bumping independently versioned packages together or tagging them with the core's tag scheme.

## References

- [references/changelog-format.md](references/changelog-format.md): Keep a Changelog layout, type-to-section mapping, writing rules, quality check, calendar versioning.
- [references/release-execution.md](references/release-execution.md): state checks, version carriers, monorepo strategies, release PR, tagging, tag side effects, human publish handoff, published-chain verification, tag immutability, pre-release promotion.
- [references/hotfix-and-rollback.md](references/hotfix-and-rollback.md): severity and rollback triggers, hotfix from a tag, rollback by merge shape, reverting a logical unit.
- [references/announcements.md](references/announcements.md): audience and channel table, external and internal notes, templates.
- [references/tooling.md](references/tooling.md): detecting existing release tools, monorepo changelogs, optional CI automation.
- `scripts/release_tool.py` (`range`, `lint`, `next`, `notes`, `refs`), `scripts/test_release_tool.py`.
