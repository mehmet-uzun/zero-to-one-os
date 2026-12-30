# Toolchains: pins, managers, exact installs, verification

The repository declares versions; the machine follows. When the README, CI and version files disagree, CI is usually the most accurate record of what actually works; fix the others to match and say so.

## Where pins live

| Ecosystem | Pin files (first match wins in most managers) | Exact install from lockfile | Verify |
|---|---|---|---|
| Node | `.nvmrc`, `.node-version`, `.tool-versions`, `mise.toml`; `engines.node` is a range, not a pin | `npm ci`, `pnpm install --frozen-lockfile`, `yarn install --immutable`, `bun install --frozen-lockfile` | `node -v`, `<pm> -v`, `git status --short` shows no lockfile change |
| Package manager (Node) | `"packageManager": "pnpm@x.y.z"` in `package.json` | via corepack (`corepack enable`; install corepack with npm if your Node does not bundle it) | `pnpm -v` equals the pin |
| Python | `.python-version`, `.tool-versions`, `requires-python` (range) | `uv sync --locked`; Poetry or PDM equivalents if the repo uses them; pip only with hashes: `pip install --require-hashes -r requirements.txt` in a venv | `uv run python -V`, `uv pip check` |
| Rust | `rust-toolchain.toml` (`channel`, `components`, `targets`) | `cargo fetch --locked`, `cargo build --locked` | `rustup show active-toolchain`, `cargo -V` |
| Go | `go` and `toolchain` lines in `go.mod` (Go 1.21+ downloads the toolchain itself unless `GOTOOLCHAIN=local`) | `go mod download` | `go version`, `go env GOTOOLCHAIN` |
| Ruby | `.ruby-version`, `.tool-versions` | `bundle config set frozen true && bundle install` | `ruby -v`, `bundle check` |
| JVM | Gradle toolchain block, `.java-version`, `.sdkmanrc` | `./gradlew build` (wrapper pins Gradle), `./mvnw verify` | `java -version`, `./gradlew -v` |
| .NET | `global.json` | `dotnet restore --locked-mode` | `dotnet --version` |
| Terraform and other CLIs | `.terraform-version`, `.tool-versions`, `mise.toml` | n/a | `<tool> version` |

`scripts/env_check.py` reads all of these and compares them with what is installed.

## Choosing a version manager

| Situation | Use |
|---|---|
| Several languages in one repo, or many CLIs to pin | `mise` (reads `.tool-versions`, `.nvmrc`, `.python-version`; writes `mise.toml`) or `asdf` |
| Node only | the repo's existing choice: `fnm`, `nvm`, `volta`, or mise |
| Python only | `uv` manages interpreters and venvs (`uv python install`, `uv python pin`); `pyenv` if the team already uses it |
| Rust | `rustup` only; `rust-toolchain.toml` drives it |
| Go | the `toolchain` directive; no separate manager needed |
| JVM | `sdkman`, mise, or Gradle toolchains auto-provisioning |

Do not stack managers for the same runtime (nvm plus mise plus Homebrew node): the first one on `PATH` wins and nobody knows which. `env_check.py` flags multiple copies on `PATH`.

mise example:

```bash
mise use node@22 python@3.12        # writes mise.toml in the repo
mise install                         # installs what the repo pins
mise doctor                          # activation and shim problems
```

Activation needs a line in the shell startup file (`eval "$(mise activate zsh)"`, or `bash`). Editing a shell rc file is a persistent change on the user's machine: ask first, show the exact line, and say how to remove it.

## Installing tools safely

- Prefer the OS package manager (Homebrew, apt, dnf, winget, scoop) or the version manager over ad-hoc installers.
- Never pipe a downloaded script straight into a shell. Download it to a file, check the published checksum or signature, read it, then run it.
- No `sudo` for language packages: `sudo npm -g` and `sudo pip` leave root-owned files in user paths and break later installs. Use the version manager's user-space install, a project venv, or `npx`/`uvx`/`pipx` for one-off CLIs.
- System Python is managed by the OS (PEP 668 "externally managed environment"): never `pip install` into it; use a venv (`uv venv`, `python3 -m venv .venv`).
- Corporate proxies and TLS interception: point tools at the corporate CA bundle (`NODE_EXTRA_CA_CERTS`, `REQUESTS_CA_BUNDLE`, `SSL_CERT_FILE`, `PIP_CERT`, `git config http.sslCAInfo`). Never turn certificate verification off.

## Package manager detection (Node)

When the repo does not say, decide in this order and tell the user which signal won:

1. `packageManager` field in `package.json`.
2. The single lockfile present (`pnpm-lock.yaml`, `yarn.lock`, `bun.lock`/`bun.lockb`, `package-lock.json`).
3. Ask. Two lockfiles is a repository bug to report, not a choice to make silently.

## Platform specifics

| Platform | Watch for |
|---|---|
| macOS on Apple Silicon | a terminal running under Rosetta (`uname -m` prints `x86_64`) installs x86 binaries; Homebrew prefix `/opt/homebrew` vs `/usr/local` |
| Windows | use WSL2 for Unix-centric repos and keep the code inside the WSL filesystem; `.gitattributes` with `eol=lf`; long paths (`git config core.longpaths true`) |
| Linux | distro packages lag; use the version manager for runtimes and the distro only for system libraries |
| Any | case-insensitive file systems (macOS, Windows) hide case-only renames that break Linux CI |

## Local services

- Run databases and queues in containers from the repo's compose file, published on loopback only (`127.0.0.1:5432:5432`), with named volumes and healthchecks; `docker compose up -d --wait` returns when they are healthy.
- Migrations and seed data run through the project's own commands after services are healthy.
- Test credentials for local services live in `.env.example` as obviously fake values; real credentials never do.

## Caches

Cache directories (npm, pnpm store, uv cache, cargo registry, Go module cache) are safe to delete when corrupted; lockfiles are not. Clear the specific cache (`npm cache verify`, `uv cache clean`, `go clean -modcache`) instead of deleting `node_modules` and the lockfile together.
