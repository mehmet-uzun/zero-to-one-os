# Ecosystem commands

Per-ecosystem commands for inventory, frozen installs, known-vulnerability audits, integrity checks and SBOMs. Run audits from files; never run an install that executes lifecycle scripts as part of an audit.

Flags change between tool versions. When a flag is rejected, check `<tool> --help` for the current name instead of guessing.

## Data egress

| Tool | What leaves the machine |
|---|---|
| `npm audit`, `pnpm audit`, `yarn npm audit` | The dependency tree (names and versions) to the npm registry |
| `pip-audit` | Package names and versions to PyPI or OSV |
| `osv-scanner` (default mode) | Package names and versions to the OSV API; it also has an offline database mode |
| `govulncheck` | Module paths to the Go vulnerability database; `-db file:///path` uses a local mirror |
| `composer audit`, `dotnet list package --vulnerable` | Package ids to the package registry |
| `trivy`, `grype`, `cargo audit`, `bundle audit` | Nothing about the project: they download an advisory database and match locally |
| `scripts/typosquat_screen.py enrich` | The given names to the public registry |

For a project with private package or module names, say which tool sends what to which service before running it and wait for a yes. Prefer the local-database scanners.

## JavaScript and TypeScript

| Task | npm | pnpm | yarn (berry) | bun |
|---|---|---|---|---|
| Frozen install | `npm ci` | `pnpm install --frozen-lockfile` | `yarn install --immutable` | `bun install --frozen-lockfile` |
| Skip install scripts | `npm ci --ignore-scripts` or `ignore-scripts=true` in `.npmrc` | v10+ blocks dependency build scripts unless allowed via `onlyBuiltDependencies` | `enableScripts: false` in `.yarnrc.yml` | runs scripts only for `trustedDependencies` |
| Known vulns | `npm audit --omit=dev --json` | `pnpm audit --json` | `yarn npm audit --json` | use osv-scanner, trivy or grype |
| Why is X installed | `npm explain X` | `pnpm why X` | `yarn why X` | `bun pm ls` |
| Exact versions by default | `save-exact=true` in `.npmrc` | `save-exact=true` | `defaultSemverRangePrefix: ""` | `exact = true` in `bunfig.toml` |

- Registry signatures and provenance attestations: `npm audit signatures` (after `npm ci`).
- Packages with install scripts in the lockfile: `python3 scripts/supply_chain_check.py .` lists them (`SC-INSTALL-SCRIPTS`), or `npm query ':attr(scripts, [postinstall])'` on npm 8.16+.
- Private scopes: map each one explicitly in `.npmrc` (`@acme:registry=https://npm.acme.example/`) so a public package with the same scope name is never picked. Reserve your scope on the public registry.
- Forcing a fixed transitive version: npm `overrides`, pnpm `pnpm.overrides`, yarn `resolutions`. Test after every override; remove it once the parent releases a fix.
- Yarn Berry (2+): scope a `resolutions` entry to the vulnerable descriptors, not to the package name. Read `yarn.lock`, find every descriptor line for the package (`"qs@npm:^6.5.2, qs@npm:^6.11.0":`), and add one entry per vulnerable range, e.g. `"qs@npm:^6.5.2": "^6.14.2"` and `"qs@npm:^6.11.0": "^6.14.2"`. A bare `"qs": "^6.14.2"` forces every dependent onto the new version, including consumers that need an older major. Run `yarn install` and then `yarn why <name>` to confirm only the intended ranges moved.

## Python

- Pinned, hashed requirements: `pip-compile --generate-hashes requirements.in` or `uv pip compile --generate-hashes requirements.in -o requirements.txt`; install with `pip install --require-hashes -r requirements.txt`.
- Lock-based projects: `uv lock` then `uv sync --locked`; `poetry lock` then install from `poetry.lock`; `pdm lock`; `pipenv lock`.
- Known vulns: `pip-audit -r requirements.txt -f json -o pip-audit.json` (for an environment, run `pip-audit` inside it).
- One index only. `--extra-index-url` lets pip take the highest version from any index (dependency confusion). Use a single proxy index that serves both private and public packages.
- Downloading an sdist with `pip download` can run its build backend to read metadata. To inspect a suspicious package, fetch the file URL from `https://pypi.org/pypi/<name>/json` and list the archive instead.

## Go

- `go mod verify` checks the module cache against `go.sum`.
- `govulncheck ./...` reports only vulnerabilities whose vulnerable functions are reachable from your code (call graph), which makes it the reference for reachability.
- Builds should use `-mod=readonly` (the default for most commands) so `go.mod` is not silently changed.
- Private modules: set `GOPRIVATE` so their paths are not sent to the public proxy or checksum database.

## Rust

- `cargo audit` (advisories), `cargo deny check` (advisories, bans, licenses, allowed sources), `cargo build --locked`.
- Optional: `cargo vet` for recording human audits of third-party crates.

## Java and Kotlin

- OWASP dependency-check: `mvn org.owasp:dependency-check-maven:check` or the Gradle plugin task `dependencyCheckAnalyze`.
- Gradle dependency verification: `./gradlew --write-verification-metadata sha256 help` writes `gradle/verification-metadata.xml`; commit it. Dependency locking: `dependencyLocking { lockAllConfigurations() }` and `./gradlew dependencies --write-locks`.
- Inventory: `mvn dependency:tree`, `./gradlew dependencies`.

## Ruby, PHP, .NET

- Ruby: `bundle config set frozen true`, then `bundle install`; known vulns `bundle audit check --update` (bundler-audit).
- PHP: `composer install` from `composer.lock`; `composer audit`; `composer validate --strict`.
- .NET: `<RestorePackagesWithLockFile>true</RestorePackagesWithLockFile>` and `dotnet restore --locked-mode`; known vulns `dotnet list package --vulnerable --include-transitive`.

## Multi-ecosystem scanners (all optional, open source)

| Need | Command |
|---|---|
| Filesystem scan, all lockfiles | `osv-scanner scan source -r .` (v2) or `osv-scanner -r .` (v1); `trivy fs .`; `grype dir:.` |
| Container image | `trivy image <image>`; `grype <image>` |
| SBOM (CycloneDX) | `syft dir:. -o cyclonedx-json > sbom.cdx.json`; `cdxgen -o bom.json` |
| SBOM (SPDX) for an image | `syft <image> -o spdx-json > sbom.spdx.json` |
| Scan an existing SBOM | `grype sbom:sbom.cdx.json`; `trivy sbom sbom.cdx.json` |
| Repository practices score | OpenSSF Scorecard (`scorecard --repo=<host>/<owner>/<repo>`, needs an API token) |

Generate the SBOM for each release artifact in CI and attach it to the release, so "are we affected?" for a new advisory is a lookup, not a rebuild.

## Licenses (only when asked)

List strong copyleft (GPL, AGPL) dependencies in software that is distributed or offered as a network service under a proprietary license, and every dependency with an unknown license. Tools: `cargo deny check licenses`, `pip-licenses`, `go-licenses report ./...`, or the license fields in the SBOM. The decision belongs to the owner or legal counsel; report, do not decide.
