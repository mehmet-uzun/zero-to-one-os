# Cutting a release safely

Read before bumping versions, pushing a release tag or publishing anything. Each external action (commit, push, PR, merge, tag push, release object, package publish) needs the user's authorization; ask immediately before the irreversible ones (tag push, publish).

## 1. Establish the release state

1. Repository root, current branch, remotes; a clean working tree including untracked files (`git status --porcelain`). Never release from a dirty tree.
2. Canonical repository and its allowed merge methods: `gh repo view OWNER/REPO --json nameWithOwner,defaultBranchRef,mergeCommitAllowed,rebaseMergeAllowed,squashMergeAllowed`. Identify remotes by URL, not by assumed names.
3. Read the release contract: the workflow files triggered by tags (`on: push: tags:`), any release script, and every file that carries the version.
4. The default branch is green at its current commit: check the check runs of that exact commit, not a recent-runs list. A release branch inherits every failure on the default branch.
5. The target version exists nowhere yet: not as a tag (`git ls-remote --tags <canonical> "refs/tags/v<X.Y.Z>"`) and not in the registry (for example `npm view <pkg>@<X.Y.Z> version`, the registry's JSON API). Stop for a human decision when a tag exists without a published version, or when the bump would skip a version that was tagged but never published.
6. Parallel workspaces: before choosing the number, list versions already claimed by open release branches and PRs (`gh pr list --state open --search "release in:title"`, `git branch -r --list '*release*'`, version files on those heads). If another branch holds the same or a higher number, advance past it or stop and sync; never take a version someone else's open PR already uses.

## 2. Bump every version carrier

```bash
python3 "$SKILL_DIR/scripts/release_tool.py" refs --version <OLD>        # inventory before editing
# edit every manifest that should move (package.json, pyproject.toml, Cargo.toml, VERSION, __init__.py,
# plugin and marketplace manifests, Chart.yaml ...); use the ecosystem tool when there is one
python3 "$SKILL_DIR/scripts/release_tool.py" refs --version <NEW> --old <OLD> --verify
```

`--verify` exits 1 while the old version still appears outside changelogs and lockfiles. Review every remaining hit: some are legitimate (a dependency that happens to have the same number, a doc that cites an old release); exclude those with `--exclude <glob>` and say why. Regenerate lockfiles with the package manager instead of editing them. A bump script that writes several files can fail halfway: inspect `git diff` after any failure and reconcile all files before retrying, so the version is not advanced twice.

Monorepo strategies (decide before bumping):

| Strategy | Meaning | Tags |
|---|---|---|
| Fixed | all packages share one version | one tag `vX.Y.Z` |
| Independent | each package versions on its own | one tag per package, e.g. `pkg@X.Y.Z` |
| Grouped | packages in a group share a version | one tag per group |

Align inter-package dependency versions with the bump. Workspace protocol references (`workspace:*`) must resolve to real versions before publishing. Use `--path <pkg-dir>` or `--scope <pkg>` and `--tag-pattern 'pkg@*' --tag-prefix 'pkg@'` with the script for per-package notes.

Independent packages in one repository (for example runtime adapters next to a core library):

- Versions do not move together: do not bump an adapter when the core is released. Compatibility is expressed by the peer dependency range, so raise its lower bound only when the package starts using something newer.
- Tag per package (`<scope>/<name>@<version>`), and keep the core's `v<version>` tags separate; the release workflow routes by tag prefix and resolves the package directory from the tag.
- Per-package notes come from the commits that touched that directory since that package's previous tag (`--path <dir> --tag-pattern '<scope>/<name>@*'`).
- Packages also published to a second registry keep their in-repo version placeholder and receive the version from the tag at publish time.

## 3. Release PR

Branch from a freshly fetched default branch (`git switch -c release/vX.Y.Z <remote>/<default>`), commit the bump and the changelog (`chore(release): vX.Y.Z` or the repository's convention), push, open the PR with the pr-open body rules, and follow its required checks with pr-shepherd. The PR's checks are the verification gate; reproduce a failing check locally only when its log is not enough. Merge with a permitted method and `--match-head-commit <reviewed head>`.

## 4. Tag the merge commit, not HEAD

```bash
git switch <default> && git pull --ff-only <canonical> <default>
gh pr view <pr> --json mergeCommit --jq .mergeCommit.oid        # the commit this PR produced
git rev-parse HEAD                                              # may already be past it
```

If HEAD moved past the merge commit, tag the merge commit explicitly. Before tagging:

- Package version = tag without its prefix = runtime version string (read the files directly).
- The commit being tagged contains the release workflow with its tag trigger: platforms run the workflow file **as it exists at the tagged commit** (`git ls-tree --name-only <commit> .github/workflows/`).
- Re-check that the tag and the registry version are still absent.

```bash
git tag -a vX.Y.Z -m "vX.Y.Z" <release-commit>
git push <canonical> vX.Y.Z          # or: git push <canonical> <default> --follow-tags
```

Annotated tags only. The tag push usually starts publication: get explicit authorization immediately before it.

## 5. A tag push has several side effects

One tag can trigger package publication, documentation deployment with a moving `stable` alias, container images, a release object, update feeds. List every workflow the tag triggers and follow each run to a terminal state, looked up by workflow and tag rather than from an unfiltered list:

```bash
gh run list --workflow <file>.yml --branch vX.Y.Z --event push --limit 1
gh run watch <run-id> --exit-status
```

Confirm each run used the expected tag commit. A green package job with a failed docs job is a half-finished release: report both outcomes and URLs.

## 6. Publication the human runs

When publishing needs the maintainer's credentials or 2FA (registry publish, store upload, signing with a personal key), the agent never runs it. Finish every agent-owned step first (tag, release notes, build verification, a clean tree), then hand over exactly one final action: the working directory and the single command, for example `npm publish`. After the user confirms, verify, and do not ask for further human steps.

Secrets for scripted publishing come only from the user's secret manager by reference (for example a temporary env file that maps names to secret-manager references, run through the manager's own runner, then deleted). Never print key material, never scan the environment for secrets, never read keys from profiles or dotfiles.

Keyless publishing (OIDC trusted publisher) and the first-release trap: a registry usually lets you register a trusted publisher (repository plus workflow file name) only for a package that already exists. A new package therefore needs a one-time manual first publish by the maintainer (build first, then publish with their 2FA), after which the trusted publisher is registered in the registry's package settings and every later release goes through the tag workflow. Some registries also stage the upload so a human approves it with 2FA before it becomes public; report such a release as "staged, awaiting approval", never as published. The agent prepares the version, the build check and the exact one-line command; the human runs the first publish and the approval. Prefer the provenance option of the registry client in the workflow so consumers can trace the artifact to the tag.

## 7. Verify the published chain by content

Do not count a release done until what users receive checks out:

- The registry serves the exact version with the expected artifacts (wheel and sdist, tarball, image digest); the `latest` (or equivalent) channel points where intended.
- Signed or notarized artifacts pass verification; checksums and sizes match; update feeds (appcast, Homebrew formula or cask, index files) reference the new artifact with the right length and signature.
- Versioned docs: fetch the versioned page and the `stable` alias and compare content (or a release-specific marker such as the version selector). A 200 response from `stable` alone does not prove the alias moved; redirects are not required.
- The release object, if requested, exists with the reviewed notes.

## 8. Tags are immutable once published

- Never move, delete-and-recreate or reuse a tag whose version reached a registry: consumers who resolved it would silently get different code. Fix forward with a new version.
- Pushing an existing tag that points at the same commit changes no ref and starts no workflow; creating, moving or recreating a tag does. A tag on a commit that predates the release workflow never publishes.
- A tag that never published is a decision for the release owner, informed by why it failed (it may still have deployed docs or moved an alias). Releasing the next version from a commit with the current workflow is usually simpler and safer than resurrecting the old tag.
- If the package published but the tag push or release object failed, fix the git side from the same release; never republish the same version. Report partially completed surfaces separately.

## 9. Pre-release channels

When the project promotes tested pre-releases (canary, beta, rc) to stable, cut the stable from the exact source commit of the tested pre-release, not from the current tip; commits after that source ship in the next release. Notes describe that source commit's range from the last stable tag: `release_tool.py notes --to <pre-release-tag> --tag-exclude '*-*' --version X.Y.Z`. Smoke-test the pre-release before promotion; a bad pre-release is fixed by another pre-release, not by shipping stable.

## 10. Report wording is evidence-based

Say exactly what was proven: "tagged, publish workflow green, registry serves 1.4.0 with wheel and sdist", "merged, not yet published", "published, docs deploy failed". Never infer publication from a merge or from an HTTP 200.
