# Stack matrix: generator, pins, lint, tests, CI per ecosystem

Use the ecosystem's own generator first, then fill the gaps from this table. Versions change: confirm current major versions and flags with `library-docs` before pinning, and write the version you chose into the version file, not into prose.

## Generators

| Ecosystem | Library | App / CLI | Notes |
|---|---|---|---|
| Node / TypeScript | `npm init -y` (or `pnpm init`) then add TypeScript | `npm create vite@latest acme-web -- --template react-ts` (web), `npm init -y` (CLI or service) | Pin the generator version in the command (`create-vite@<version>`) when reproducibility matters |
| Python | `uv init --lib acme` | `uv init --app acme` or `uv init --package acme` (installable CLI) | Creates `pyproject.toml`, `.python-version`, `README.md`, `.gitignore`, and git init when not inside a repo |
| Rust | `cargo new --lib acme` | `cargo new acme` | Creates `Cargo.toml`, `src/`, `.gitignore`, git init |
| Go | `go mod init example.com/acme/acme` | same, plus `cmd/acme/main.go` | Module path is the import path; use the real repository path |
| JVM | `gradle init --type java-library` | `gradle init --type java-application` | Commit the wrapper (`gradlew`, `gradle/wrapper/`); Maven: `mvn archetype:generate` plus `mvnw` |
| .NET | `dotnet new classlib -n Acme` | `dotnet new console -n Acme` or `dotnet new webapi -n Acme` | Add `dotnet new sln` and `dotnet sln add` for multi-project |
| Deno / Bun | `deno init` | `bun init` | Built-in formatter, linter and test runner |
| Shell | none | none | Layout and lint in `shell-scripting` |

Generators reach the network (package registries); list them as `network` in the pre-run brief.

## Pins, lockfiles and exact installs

| Ecosystem | Runtime pin | Package manager pin | Lockfile (commit it) | Exact install (CI and setup) |
|---|---|---|---|---|
| Node | `.nvmrc` or `.node-version`; `engines.node` in `package.json` | `"packageManager": "pnpm@<x.y.z>"` (corepack; install corepack separately if your Node no longer bundles it) | `package-lock.json`, `pnpm-lock.yaml`, `yarn.lock` or `bun.lock`; exactly one | `npm ci`, `pnpm install --frozen-lockfile`, `yarn install --immutable`, `bun install --frozen-lockfile` |
| Python | `.python-version` (`uv python pin 3.12`) plus `requires-python` | uv version in CI setup step | `uv.lock` (`poetry.lock` or `pdm.lock` if the team uses those) | `uv sync --locked` |
| Rust | `rust-toolchain.toml` with `channel` and `components = ["rustfmt", "clippy"]` | n/a | `Cargo.lock` (commit for libraries too) | `cargo build --locked` |
| Go | `go` and optional `toolchain` lines in `go.mod` | n/a | `go.sum` | `go mod download`; CI fails if `go mod tidy` changes files |
| JVM | Gradle toolchain: `java { toolchain { languageVersion = JavaLanguageVersion.of(21) } }` | Gradle wrapper version | dependency locking optional (`gradle dependencies --write-locks`) | `./gradlew build` |
| .NET | `global.json` (`sdk.version`, `rollForward`) | n/a | `packages.lock.json` with `RestorePackagesWithLockFile=true` | `dotnet restore --locked-mode` |

## Lint, format, types, tests

One tool per job. Fewer tools that run fast beat a pile of overlapping linters.

| Ecosystem | Format | Lint | Types | Tests |
|---|---|---|---|---|
| Node / TS | Prettier, or Biome for both format and lint | ESLint flat config (`eslint.config.js`) | `tsc --noEmit` with `"strict": true` | Vitest (`vitest run`) or `node --test` |
| Python | `ruff format` | `ruff check` | mypy (`--strict` for new code) or pyright | pytest |
| Rust | `cargo fmt --check` | `cargo clippy --all-targets -- -D warnings` | compiler | `cargo test --locked` |
| Go | `gofmt -l .` (fail on output) | `go vet ./...`, golangci-lint (`.golangci.yml`) | compiler | `go test -race ./...` |
| JVM | Spotless | Checkstyle or detekt (Kotlin) | compiler | JUnit 5 via `./gradlew test` |
| .NET | `dotnet format --verify-no-changes` | analyzers with `TreatWarningsAsErrors` | compiler, `<Nullable>enable</Nullable>` | `dotnet new xunit`, `dotnet test` |
| Shell | `shfmt -d` | `shellcheck` | n/a | bats |

Dev dependencies install with the project's package manager (`npm i -D`, `uv add --dev pytest ruff mypy`), never globally.

## One entry point

Expose the same verbs everywhere so humans, hooks and CI run identical commands:

| Verb | Does |
|---|---|
| `setup` | install from lockfile, create `.env` from `.env.example` if missing |
| `format` | rewrite files |
| `lint` | lint plus format check, no writes |
| `typecheck` | type checker |
| `test` | test suite |
| `check` | `lint` + `typecheck` + `test`; what CI and the pre-push hook run |

Pick the host the ecosystem already has: `package.json` scripts, a `Makefile` or `justfile`, `[tool.poe.tasks]`/`[tool.hatch.envs]` in `pyproject.toml`, `cargo` aliases in `.cargo/config.toml`. Do not add a second task runner.

Makefile skeleton (the `target: ; recipe` form sidesteps the tab-indentation trap):

```make
.PHONY: setup format lint typecheck test check
setup:     ; uv sync --locked
format:    ; uv run ruff format .
lint:      ; uv run ruff check . && uv run ruff format --check .
typecheck: ; uv run mypy src
test:      ; uv run pytest
check: lint typecheck test
```

## CI runtime setup steps (GitHub Actions)

| Ecosystem | Setup step | Reads pin from |
|---|---|---|
| Node | `actions/setup-node` with `node-version-file: .nvmrc` and `cache: npm` (or `pnpm` after the pnpm setup step) | `.nvmrc` |
| Python | `astral-sh/setup-uv` (enable its cache), then `uv sync --locked` | `.python-version` via uv |
| Rust | toolchain preinstalled on hosted runners; `rustup show` installs what `rust-toolchain.toml` asks for | `rust-toolchain.toml` |
| Go | `actions/setup-go` with `go-version-file: go.mod` | `go.mod` |
| JVM | `actions/setup-java` with `distribution: temurin` and the toolchain version | build file |
| .NET | `actions/setup-dotnet` with `global-json-file: global.json` | `global.json` |

Pin every third-party action to a full commit SHA with the version in a comment; matrices, publishing, OIDC and caching strategy belong to `ci-pipelines`.

## .gitignore sources

Start from the generator's file, add the language section of the community gitignore templates, then append `assets/gitignore-base`. Never ignore lockfiles; never commit `.env`.
