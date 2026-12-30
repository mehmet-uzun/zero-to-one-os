# Isolation options: version manager, declarative environment, devcontainer

Pick the lightest option that makes every machine produce the same test result. Keep what the repo already uses; adding a second mechanism doubles the drift.

## Decision table

| Need | Option | Cost |
|---|---|---|
| One or two runtimes, no native system libraries | version manager (mise, asdf, uv, rustup) with pin files | lowest; runs natively |
| Many tools plus system libraries (compilers, libpq, OpenSSL, CLIs) identical on macOS and Linux | declarative environment (Nix flake, Flox, devbox) | learning curve; no container overhead |
| Must match a Linux production base, mixed host OSes, or onboarding in minutes | devcontainer | Docker or a compatible runtime; file I/O slower on macOS/Windows bind mounts |
| Untrusted code or an agent that should not see host credentials | devcontainer or VM with minimal mounts | as above; plan how secrets get in |
| Kernel modules, GPUs, full OS control | VM or remote machine | heaviest |

## Version managers

See [toolchains.md](toolchains.md). Pin files are committed; activation lives in the user's shell, which is the user's decision.

## Declarative environments (Nix-based)

One committed file declares packages, variables and hooks; every machine resolves the same versions. Flox example (`.flox/env/manifest.toml`):

```toml
[install]
nodejs.pkg-path = "nodejs"
nodejs.version = "^22.0"
python.pkg-path = "python312"
uv.pkg-path = "uv"
postgresql.pkg-path = "postgresql_16"

[vars]
UV_CACHE_DIR = "$FLOX_ENV_CACHE/uv-cache"
DATABASE_URL = "postgres://localhost:5432/acme_dev"

[hook]
on-activate = """
  if [ ! -d "$FLOX_ENV_CACHE/pgdata" ]; then
    initdb -D "$FLOX_ENV_CACHE/pgdata" --no-locale --encoding=UTF8
  fi
"""

[services]
postgres.command = "postgres -D $FLOX_ENV_CACHE/pgdata -k $FLOX_ENV_CACHE"

[options]
systems = ["aarch64-darwin", "x86_64-darwin", "aarch64-linux", "x86_64-linux"]
```

`flox activate` enters it, `flox activate --start-services` also starts services, `flox activate -- make check` runs one command inside. Nix flakes (`nix develop`) and devbox (`devbox shell`) follow the same idea with different files.

Rules that apply to any declarative environment:

- No absolute paths: use the environment's project and cache variables, never `/home/<user>/...`.
- No secrets in the committed file: reference `${API_KEY:-}` and supply the value at runtime.
- Hooks are idempotent and fast: guard installs with a marker file or a directory check; they run on every activation.
- In a sourced hook use `return`, never `exit` (exit kills the user's shell).
- Hooks are for automatic setup; user-facing commands and aliases go in the profile section.

## Devcontainer

Start from [../assets/devcontainer.json](../assets/devcontainer.json).

| Field | Guidance |
|---|---|
| `image` or `build.dockerfile` | pin tag and digest; same OS family as production; custom Dockerfile only when features cannot express it |
| `features` | declarative tool installs (`ghcr.io/devcontainers/features/node:1`, `python:1`, `git:1`, `github-cli:1`), pin major versions |
| `dockerComposeFile` + `service` + `workspaceFolder` | when the app needs sibling services (database, cache) in the same network |
| `postCreateCommand` | the repo's own setup script, so the bare-metal and container paths share one tested entry point |
| `remoteUser` | non-root user from the base image |
| `forwardPorts` | the app and debug ports only |
| `containerEnv` / `remoteEnv` | non-secret settings; secrets come from the git-ignored `.env` or the host's secret store |
| `mounts` | keep empty by default; no host `~/.ssh`, cloud credential directories or Docker socket unless the task needs them |
| `customizations.vscode.extensions` | the few extensions the repo relies on (formatter, linter, language server) |

Notes:

- Large dependency folders on macOS and Windows: put them in a named volume (for example a mount for `node_modules`) or clone the repo into a container volume to avoid slow bind mounts.
- Set `.gitattributes` to `* text=auto eol=lf` so a Windows host and the Linux container agree on line endings.
- Git identity and signing inside the container come from the host's forwarded agent or credential helper; never copy private keys into the image.
- Headless verification with the reference CLI (`npm i -D @devcontainers/cli` or a global install): `devcontainer up --workspace-folder .` then `devcontainer exec --workspace-folder . make check`. CI can run the same two commands to keep the definition from rotting.

## What to record in the README

- Which option the repo uses and the one command to enter it.
- Supported host platforms.
- How long a clean setup takes on a typical machine (measured, not guessed).
- Known issues with their fixes (the troubleshooting table from the skill's Pitfalls is a good start).
