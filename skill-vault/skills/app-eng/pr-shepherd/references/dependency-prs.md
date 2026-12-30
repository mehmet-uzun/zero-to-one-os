# Landing dependency update PRs

Read when the user asks to evaluate or land automated dependency update PRs (Dependabot, Renovate or similar). Every merge is a user-approved action; this method evaluates, proposes and lands only what the user approves. No admin merge, no bypass of required reviews or checks.

## 1. Discover and categorize

```bash
gh pr list --state open --author "app/dependabot" --json number,title,headRefName,labels,files,mergeable
# Renovate and others: filter by author or label, e.g. --label dependencies
```

- **Workflow action bumps:** every changed file is under `.github/workflows/` or `.github/actions/`.
- **Library bumps:** lockfiles, manifests, version pins.

## 2. Baseline the default branch

Build and test the default branch first with the commands CI uses (read the workflow files). If the baseline is red, stop: "the default branch build or tests fail; fix it before landing dependency updates". Record the full dependency tree for comparison:

| Ecosystem | Tree command |
|---|---|
| uv / pip | `uv pip freeze` (after `uv sync`) / `pip freeze` |
| cargo | `cargo tree` |
| npm / pnpm | `npm ls --all` / `pnpm ls --depth=Infinity` |
| go | `go list -m all` |
| bundler | `bundle list` |

## 3. Group by transitive overlap

Two PRs overlap if one bumped package depends on the other (in either direction) in the transitive tree, or both touch the same lockfile section for a shared transitive dependency. Overlapping PRs form one batch; the rest are independent units. Workflow action bumps are always independent.

Sort units topologically: leaf dependencies first, shared core dependencies last. Print the plan (units, why they were grouped, order) before evaluating.

## 4. Evaluate in small parallel waves

Run at most five evaluations at a time, one subagent per unit, each in its own checkout of the PR head (`git fetch origin pull/<n>/head:pr-<n>`); for a batch, merge the PR branches into a temporary branch and report a conflict as FAIL.

Library unit, per evaluation:

1. Compare the new dependency tree with the baseline and report direct changes, transitive changes, new and removed transitive dependencies, and flags: DOWNGRADE, MAJOR BUMP.
2. Build and test with the CI commands. A test that also fails on the baseline does not count against the PR.
3. Matrix gap analysis: read `strategy.matrix` in the workflows and list what could not be tested locally (OS, runtime versions, dependency variants). High risk when the dependency has version-specific behavior (native extensions, ABI-sensitive numeric libraries, GPU builds) and CI covers versions you could not test.

Workflow action unit:

1. Diff `.github/`; identify patch, minor or major bumps. For a major bump, read the action's release notes for breaking changes (the user may need to provide them if web access is off).
2. Run `actionlint` if installed; only new errors count.
3. Prefer SHA pins with a version comment (`uses: owner/action@<40-char-sha>  # v4.2.2`); a tag-only pin is a WARN, not a FAIL.

Verdicts: **PASS** (build and tests green, no flags, no high-risk gaps), **WARN** (green but new transitive deps, a major transitive bump, high-risk matrix gaps or tag pins), **FAIL** (build fails, new test failures, merge conflict, new actionlint errors, unhandled breaking change).

## 5. Land approved units one at a time

For each PASS unit the user approved, in dependency order:

1. Merge with a repository-allowed method and `--match-head-commit`; confirm `state` is `MERGED`.
2. Update the local default branch.
3. Before the next unit, update it onto the new default branch (merge or the bot's own rebase command) and re-run build and tests. A unit that passed alone but fails now is SKIPPED: "failed after merging <PRs>".

WARN and FAIL units are not merged; include their full reports.

## 6. Report

```text
| PR | Title | Type | Verdict | Action | Notes |
Merged: N   Needs review (WARN): N   Failed: N   Skipped after earlier merges: N
```

Remove local `pr-<n>` and temporary batch branches you created. Configuration findings (missing ecosystems in the update config, no grouping, no cooldown) go into the report as suggestions; changing the config is a separate PR the user approves.
