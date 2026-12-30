---
name: dev-environment-setup
description: "Set up a local development environment: version managers, package managers, devcontainer, env templates, verification. dev setup, onboarding machine. Geliştirme ortamı kurulumu, devcontainer, sürüm yöneticisi."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Dev environment setup

Take a machine or container from nothing to "the repository's tests pass", using only the versions the repository pins, installing from lockfiles, and ending with a verification run as proof. Then make that path one idempotent command so the next person gets the same result.

Bundled files (`references/...`, `scripts/...`, `assets/...`) are relative to the directory that contains this SKILL.md, not to the project being worked on. Run bundled scripts with that directory as prefix, for example `python3 <this directory>/scripts/env_check.py --help`.

## When to use

- A new machine, a new contributor, or a fresh clone that has to build and pass tests.
- "Works on my machine": version drift between developers or between a laptop and CI.
- Adding version pins, a version manager config, a devcontainer or a declarative environment to a repository.
- Writing or fixing the repository's setup script and the README "Getting started" section.
- Local services for development (database, cache, queue) via compose.

## When not to use

- Creating a new repository skeleton (lint, tests, CI, README): `project-scaffold`.
- Production or staging servers: `server-administration`. Dockerfiles for deployment: `container-images`. CI workflows: `ci-pipelines`.
- A long-running stack of self-hosted services on the user's own machine (search, tracing, crawling, automation): `local-selfhost-stack`.
- Missing dependencies of installed skills, hooks or plugins in this agent setup: `/setup-doctor`.
- Rotating or storing real secrets: `secrets-management`. General bash script authoring: `shell-scripting`.
- Long-form onboarding docs for a codebase: `docs-from-code` or `code-walkthrough`.

## Steps

1. **Read what the repository declares (read-only).** Version files (`.nvmrc`, `.python-version`, `.tool-versions`, `mise.toml`, `rust-toolchain.toml`, `go.mod`, `global.json`), `packageManager` and `engines` in `package.json`, lockfiles, `.devcontainer/`, Nix/Flox/devbox files, compose files, the task runner (`Makefile`, `justfile`, package scripts), the README setup section, `.env.example`, and the CI workflow (often the most accurate record of working versions and commands). Then run:

   ```bash
   python3 scripts/env_check.py /path/to/repo     # pins vs installed, lockfiles, PATH shadowing, .env presence
   ```

   Note every conflict (README says Node 20, `.nvmrc` says 22, CI uses 22) and resolve it toward what CI proves, telling the user.

2. **Choose the isolation level** with the decision table in [references/isolation-options.md](references/isolation-options.md): a version manager for one or two runtimes; a declarative environment (Nix, Flox, devbox) for many tools plus system libraries; a devcontainer when the environment must match Linux production, hosts are mixed, or the code or agent should not see host credentials. Use what the repository already has; never add a second mechanism next to an existing one.

3. **Inventory the machine before installing (read-only).** `uname -sm` (catch Rosetta shells on Apple Silicon), the shell, existing managers (`command -v brew mise asdf fnm nvm pyenv uv rustup docker`), and duplicates on `PATH` (`which -a node python3`). Record what exists so you never install a second copy of something.

4. **Print the plan, then install.** Table per command: `#`, command, purpose, effect (`read-only`, `writes`, `network`, `system-wide`). System-wide installs and edits to the user's shell startup files are persistent changes: ask first, show the exact line, give the undo. Install through the OS package manager or the version manager; never pipe a downloaded script into a shell (download, check the checksum or signature, read, then run); never `sudo` for language packages. Details: [references/toolchains.md](references/toolchains.md).

5. **Activate the pinned runtimes**: the version manager installs exactly what the files say (`mise install`, `fnm use`, `uv python install`, `rustup show` reading `rust-toolchain.toml`, Go's `toolchain` directive). For Node, pin the package manager through `packageManager` and corepack. If the repository has no pins, propose them (matching CI) as a separate, reviewable change.

6. **Install dependencies exactly as locked**: `npm ci`, `pnpm install --frozen-lockfile`, `yarn install --immutable`, `uv sync --locked`, `cargo fetch --locked`, `go mod download`, `bundle install` with frozen config, `dotnet restore --locked-mode`. Setup never rewrites the lockfile; if it wants to, the pins or the package manager version are wrong.

7. **Configure environment variables without touching secrets.** If `.env.example` exists and `.env` does not, copy it once (never overwrite an existing `.env`), then the user fills in local values. Confirm `.env` is git-ignored (`git check-ignore -v .env`). Do not open, print or paste `.env` contents; missing variable names are reported by the setup script or the app's startup validation, which print names only. Development credentials only; real secrets come from the team's secret store (`secrets-management`).

8. **Start local services** from the repository's compose file, published on `127.0.0.1` only, with healthchecks (`docker compose up -d --wait`), then the project's migrate and seed commands.

9. **Editor and hooks**: `.editorconfig` is honored, recommended extensions listed in `.vscode/extensions.json` if the team uses VS Code, and the repository's git hooks installed (`lefthook install`, `pre-commit install`, or the package `prepare` script).

10. **Devcontainer, when chosen**: start from [assets/devcontainer.json](assets/devcontainer.json): pinned image (tag and digest), features for tools, `postCreateCommand` calling the same setup script as bare metal, non-root `remoteUser`, only needed ports, no host credential mounts. Verify headless with `devcontainer up` and `devcontainer exec ... make check`. Field-by-field guidance: [references/isolation-options.md](references/isolation-options.md#devcontainer).

11. **Codify it as one idempotent command.** Adapt [assets/bootstrap.sh](assets/bootstrap.sh) into `scripts/setup.sh` (or a `make setup` target): checks prerequisites with install hints, verifies pins (copy `scripts/env_check.py` next to it), installs from lockfiles, creates `.env` from the example once, installs hooks, optionally starts services, and runs `check`. It supports `--dry-run`, is safe to re-run, and never uses `sudo`. Update the README quick start to exactly these commands (prose: `docs-from-code`).

## Verification

Show evidence for each line:

| Check | Command | Pass when |
|---|---|---|
| Pins match | `python3 scripts/env_check.py .` | no FAIL |
| Right binaries | `which -a node python3` (and other runtimes) | first hit is the managed shim or venv |
| Lockfile untouched | `git status --short` after install | no lockfile changes |
| Secrets safe | `git check-ignore -v .env` | prints the ignore rule |
| Services healthy | `docker compose ps` | all `healthy` |
| Project works | `make check` (or the repo's equivalent) | passes; app answers on its local health URL if it is a service |
| Reproducible | fresh container or devcontainer: `scripts/setup.sh` then `make check` | passes with no manual step |

Record the clean-setup time (clone to green) in the README. Anything not verified (no container runtime, no access to private registries) is reported as "not verified" with the reason.

## Pitfalls

- Several managers for one runtime (Homebrew node plus nvm plus mise): `PATH` order decides silently. Remove or deactivate the extras after asking.
- Terminal running under Rosetta on Apple Silicon: x86 binaries and native modules that crash later.
- `sudo npm install -g` or `pip install` into the system Python: root-owned files, broken upgrades, PEP 668 errors.
- Regenerating a lockfile during setup because the package manager version differs from the pin.
- Editing the user's shell startup files or global git config without asking.
- Committing `.env`, or putting real credentials in `.env.example`, a devcontainer `containerEnv`, or a Nix/Flox manifest.
- Absolute personal paths in committed config; hooks that `exit` inside a sourced activation script and kill the shell.
- Disabling TLS verification to get past a corporate proxy instead of configuring the proxy's CA bundle.
- Local services published on `0.0.0.0` (a dev database reachable from the café Wi-Fi).
- Bind-mounted `node_modules` or virtualenvs in a devcontainer on macOS or Windows: slow and platform-mismatched binaries; use a named volume.
- A setup script that works only on the author's machine because it was never run in a clean container.

## Requirements

- git and the runtimes the repository pins; Docker or a compatible runtime only for compose services or devcontainers (Docker Desktop may need a paid license in larger companies; Colima, OrbStack, Podman or Docker Engine on Linux are alternatives). No paid API.
- `scripts/env_check.py`: Python 3.8+ standard library, read-only; `python3 scripts/env_check.py --help`. It never opens `.env`.
- `assets/bootstrap.sh`: bash 3.2+ (macOS default works; `bash -n` clean); run `scripts/setup.sh --dry-run` first.
- Optional: mise or another version manager, Flox/Nix/devbox, `@devcontainers/cli`, lefthook or `pre-commit`.

## References

- [references/toolchains.md](references/toolchains.md): pin files, version manager choice, exact installs, safe installs, Node package manager detection, platform notes, local services, caches.
- [references/isolation-options.md](references/isolation-options.md): decision table, declarative environment rules and example, devcontainer field guide, README checklist.
- [assets/bootstrap.sh](assets/bootstrap.sh), [assets/devcontainer.json](assets/devcontainer.json): templates.
