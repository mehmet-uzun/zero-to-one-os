# Ecosystem commands

Run read-only commands first. Check the tool's version flags for your installed version.

## Inventory and audit

| Ecosystem | Outdated | Audit | Why installed | Duplicates |
|---|---|---|---|---|
| npm | `npm outdated` (`--json`) | `npm audit` | `npm ls <pkg>` | `npm dedupe --dry-run` |
| yarn | `yarn outdated` | `yarn audit` | `yarn why <pkg>` | `yarn dedupe --check` |
| pnpm | `pnpm outdated` | `pnpm audit` | `pnpm why <pkg>` | `pnpm dedupe --check` |
| pip | `pip list --outdated --format=json` | `pip-audit` (if installed) | `pip show <pkg>` | `pipdeptree` (if installed) |
| Poetry | `poetry show --outdated` | `pip-audit` | `poetry show --tree` | - |
| Cargo | `cargo outdated` (plugin) | `cargo audit` (plugin) | `cargo tree -i <pkg>` | `cargo tree -d` |
| Go | `go list -u -m all` | `govulncheck ./...` | `go mod why <pkg>` | - |
| Maven | `mvn versions:display-dependency-updates` | OWASP dependency-check | `mvn dependency:tree` | - |
| Bundler | `bundle outdated` | `bundle audit` (plugin) | `bundle viz` / `bundle info <gem>` | - |
| Composer | `composer outdated` | `composer audit` | `composer why <pkg>` | - |

The `npm-check-updates` tool (`npx npm-check-updates`) previews upgrades without writing; only add `-u` on a branch and review the manifest diff.

## Pinning and lock files

```bash
# npm: exact pin, lock file only, clean install from lock
npm install pkg@x.y.z --save-exact
npm install --package-lock-only
npm ci
# yarn (classic): frozen install for CI
yarn install --frozen-lockfile
# pip: exact pin in requirements, hashes if used
pip install "pkg==x.y.z"
# workspaces (npm)
npm install pkg@x.y.z --workspace=packages/app
```

Peer conflicts: prefer fixing ranges. `--legacy-peer-deps`, `--force` and `overrides` are last resorts; record each with the reason in the commit message.

## Framework helpers (run on a clean branch, dry run first)

| Framework | Helper | Notes |
|---|---|---|
| Angular | `ng update <pkg> --dry-run`, then `ng update` | Needs clean git tree; one major at a time |
| React | Official codemods from the React repository, read before running | Pin the transform, use `--dry` first |
| Vue | The framework's official migration build or codemod | Check the guide for the version pair |
| Java and Spring | OpenRewrite `mvn rewrite:dryRun` | Headless, emits a patch to review |
| Python | `pyupgrade` for syntax; check the framework's deprecation warnings (`python -W error::DeprecationWarning -m pytest`) | `2to3` is removed in 3.13 |
| .NET | `dotnet list package --outdated`; upgrade assistant on a scratch copy | Needs restore and often network |

## Compatibility matrix (keep as data)

```json
{
  "react": {
    "18.x": {"react-dom": "^18.0.0", "react-router-dom": "^6.0.0", "@testing-library/react": "^13.0.0"}
  }
}
```

Validate that paired packages share a version (for example the framework core and its renderer), and that the lock file contains no peer warnings after install (`npm ls` exits non-zero on problems).

## Rollback

```bash
git tag pre-upgrade-<package>            # before the first change
# rollback
git checkout pre-upgrade-<package> -- package.json package-lock.json
npm ci && npm test
```

For other ecosystems restore the manifest and lock file from the tag and reinstall from the lock file. Never delete the lock file as a rollback.

## Scheduled update bots (optional)

Dependabot and Renovate can open grouped pull requests. A conservative policy: auto-merge only patch and minor updates that pass CI, never auto-merge majors, label majors for review, and limit open pull requests (for example 5). These bots are optional and the configuration lives in the repository, so it is a persistent change: propose it, do not add it unasked.
