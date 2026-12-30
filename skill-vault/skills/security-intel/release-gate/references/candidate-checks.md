# Final-candidate checks

Run these in final-candidate mode, in addition to the diff audit in `review-checklist.md`. Each failed check maps to a blocking trigger in `../SKILL.md`; report every check in the candidate table with its evidence.

## Contents

- Isolated worktrees for gates and probes
- Materialized candidate checkout
- Automated release PR candidates
- Version metadata agreement
- Old version string sweep
- Tag and registry existence
- Release workflow at the tagged commit
- Monorepo version consistency
- Staleness against the default branch
- Remote branch replacement

## Isolated worktrees for gates and probes

Never build, install or probe in the user's checkout. Use a detached worktree at the exact commit under review:

```bash
SHA="$(git rev-parse --verify '<ref>^{commit}')"
WT="$TMPDIR/release-gate-${SHA:0:12}"
git worktree add --detach "$WT" "$SHA"
test "$(git -C "$WT" rev-parse HEAD)" = "$SHA"
git -C "$WT" status --porcelain        # must print nothing
```

- Use the same pattern for BASE when a probe compares BASE and TARGET.
- Prefer offline, lockfile-based installs. Network installs only when the handoff allows network access.
- After any install or build, run `git -C "$WT" status --porcelain` again. Ignored output is fine; a changed tracked path or a new untracked path means the reviewed source changed. Stop and report it instead of reviewing the changed tree.
- For a probe that needs no git metadata, `git archive "$SHA" | tar -x -C "$TMPDIR/<dir>"` avoids registering a worktree at all.
- When finished, remove only the worktrees you created: `git worktree remove "$WT"` (never `--force`). If removal is refused, leave it and list the path in the report. Never remove a worktree the caller provided.

## Materialized candidate checkout

When the caller hands over a dedicated candidate checkout:

- Record root, branch, `HEAD` and `git status --porcelain` before auditing. Work only in that checkout; do not substitute another checkout that shares the same objects.
- Require the target to be the checked-out commit (`TARGET=HEAD`).
- Candidate inconsistency (blocking): detached `HEAD` where the process expects a release branch (not for an automated release PR, see below), a branch name whose version differs from the intended version, uncommitted changes to release-owned files, or unrelated changed paths.
- Inspect the exact release commit: `git show --stat HEAD`. When the release process defines a release-owned file set (version manifests, lockfile, release manifest, changelog), the release commit should change only that set.

## Automated release PR candidates

When a release bot (for example release-please or changesets) owns the version bump, changelog, branch and tag, review its PR instead of building a competing manual candidate: do not bump versions, create a release branch or tag.

- Read the PR read-only: open, same repository, expected bot branch, expected base. Record the full head SHA, the base-branch tip and the intended version.
- A detached checkout at the PR's exact head is the expected state, not an inconsistency. Inspect it in an isolated worktree, never in the user's checkout, with inherited tokens removed from build and test processes.
- The candidate must contain the current base-branch tip and change only release-owned files (version manifests, lockfile self-entry, release manifest, changelog).
- If a tracked baseline records the commit it was generated from (an API snapshot, for example), require that commit to be an ancestor of the candidate; do not require it to equal the candidate's parent, because an unchanged snapshot may survive metadata-only refreshes.
- Ignore a check that is expected to fail until a human approves (an approval-gate check); investigate every other failed or pending required check, and do not hand over a go call while one is open.
- Re-read the head and the required checks right before handoff; a changed head voids the call.

## Version metadata agreement

Find every declaration of the version and check that all of them agree:

- the intended version and the tag name without its prefix (`v1.4.0` versus `1.4.0`);
- package manifests (`package.json`, `pyproject.toml`, `Cargo.toml`, `setup.cfg`, `*.gemspec`, `pom.xml`, `build.gradle*`, `Chart.yaml`, plugin manifests);
- the runtime version constant (`__version__`, `VERSION`, a generated version file) when the code reports its own version;
- the lockfile entry for the project itself;
- release-tool manifests (for example a release-please or changesets state file);
- the release branch name when it carries the version.

A tag-triggered publish workflow often fails when package version, tag and runtime constant differ. Predict that failure now by reading the workflow's own checks.

## Old version string sweep

The previous version must not survive in any file that declared it:

```bash
OLD="<BASE version without prefix>"
NEW="<intended version without prefix>"
# Files that declared the old version at BASE (output is "<BASE>:<path>"):
git grep -l -F "$OLD" "$BASE" -- ':(exclude)*CHANGELOG*' ':(exclude)*HISTORY*'
# For each declaring file F found above (path without the "<BASE>:" prefix):
git grep -n -F "$OLD" "$TARGET" -- "F"    # declaration lines must be gone
git grep -n -F "$NEW" "$TARGET" -- "F"    # each declaring file must now carry NEW
```

The old string can legitimately remain in changelog history, in pins of unrelated dependencies that happen to share the number, and in lockfile entries of other packages. Judge each remaining line; a leftover in a version declaration is a metadata inconsistency.

## Tag and registry existence

- Local tag: `git rev-parse -q --verify "refs/tags/<tag>"`.
- Remote tag, only when network is allowed: `git ls-remote --tags <remote> "refs/tags/<tag>"`.
- Registry, only when network is allowed and only with read-only lookups, for example:
  - npm: `npm view <package>@<version> version`
  - PyPI: `curl -fsS -o /dev/null -w '%{http_code}' https://pypi.org/pypi/<package>/<version>/json` (404 means absent)
  - crates.io: `curl -fsS -o /dev/null -w '%{http_code}' https://crates.io/api/v1/crates/<crate>/<version>`
- If the lookup is unavailable, record `unverified` in Notes. That alone does not block.

Outcomes:

| State | Gate |
|---|---|
| Neither tag nor published version exists | pass |
| Version already published | BLOCKED: a published version is immutable; never reuse or move its tag; release the next version |
| Tag exists, nothing published | BLOCKED pending a release-owner decision (see below) |
| The proposed bump skips a version that was tagged but never published | BLOCKED pending a release-owner decision |

For a tag that never published, separate mechanics from policy before proposing anything:

- Re-pushing a tag that already points at the same commit changes no ref, so it starts no workflow run.
- CI runs the workflow files as they exist at the tagged commit: `git ls-tree -r --name-only <tag> -- <ci-config-dir>`. A tag on a commit that predates the publish workflow never publishes, however it is pushed.
- A tag that never published may still have triggered other tag workflows (for example a docs deploy that moved a public alias).
- Releasing the next version from a commit that carries the current workflow is usually simpler and safer than resurrecting the old tag. Recommend it; the release owner decides.

## Release workflow at the tagged commit

When the project publishes from a tag-triggered CI workflow:

- Confirm the commit to be tagged contains that workflow: `git ls-tree -r --name-only <sha> -- <ci-config-dir>` and `git show <sha>:<workflow-file>`.
- Read its tag trigger pattern and check that the intended tag name matches it.
- List every workflow the same tag push starts (package publish, docs deploy, container push). Each is a public side effect the release owner must expect.
- Missing workflow or non-matching trigger at the tagged commit is a blocking trigger.

## Monorepo version consistency

- List packages and versions from the workspace configuration (`pnpm-workspace.yaml`, `workspaces` in `package.json`, `[workspace]` in `Cargo.toml`, `lerna.json` and similar).
- Identify the strategy from configuration and tag history: fixed (one shared version), independent (per-package versions and tags such as `@acme/core@1.3.0`), or grouped.
- Blocking: under a fixed strategy, packages whose versions differ; under any strategy, an inter-package dependency range that does not admit the version being released of that dependency (for example `@acme/cli` requires `@acme/core@^1.2.0` while core is released as `2.0.0`).
- Blocking: a `workspace:` protocol specifier that will reach a published manifest. pnpm and Yarn rewrite it at pack and publish time; npm does not support the protocol, so with plain `npm publish` any `workspace:` specifier in a published package's manifest is already a failure. For pnpm or Yarn, verify by packing in a worktree (`pnpm pack` or `yarn pack`) and reading the packed manifest: `tar -xOzf <tarball> package/package.json`.

## Staleness against the default branch

The verdict applies only to the reviewed SHA. Check whether the default branch moved after the candidate was cut:

```bash
git fetch <remote> <default-branch>      # only when network is allowed
git merge-base --is-ancestor "<remote>/<default-branch>" "$TARGET" && echo current || echo stale
```

For a single release commit on top of the default branch, compare `git rev-parse "$TARGET^"` with the current default-branch tip.

When the release process expects the candidate to sit on the current default-branch tip (the usual case; a hotfix line cut from an older tag is the exception), a stale candidate is BLOCKED. Unblock condition: rebuild the candidate on the current tip, regenerate the release-owned files, and request a new full gate. Any earlier green call is void.

## Remote branch replacement

The gate never pushes. When an existing remote release branch must be replaced by the reviewed candidate:

1. Read its tip: `git ls-remote --heads <remote> <branch>` and record it as `<observed-sha>`.
2. Give the user this exact command to run themselves:

   ```bash
   git push --force-with-lease=refs/heads/<branch>:<observed-sha> <remote> <branch>
   ```

A plain `--force`, or a lease without the expected SHA, can overwrite work the gate never saw; never suggest them. If the remote tip changes after inspection, the explicit lease rejects the push, which is the intended outcome.
