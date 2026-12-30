---
name: container-images
description: "Write, optimize or harden a Dockerfile or compose file: multi-stage build, smaller image, slow build cache, .dockerignore, base image pinning, post-build size, smoke test and CVE scan. Türkçe: Dockerfile yazma, imaj küçültme, compose kurulumu, konteyner güvenliği."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Container images

Write, optimize and harden image definitions (Dockerfile, Containerfile) and compose files, then prove the result with a real build: before/after size and layers, a smoke test, a vulnerability scan and static analyzers that can gate CI.

## When to use

- Containerizing a service, or writing a Dockerfile for a new project.
- The image is too large, the build is slow, or the cache is invalidated on every change.
- Hardening an image: non-root user, no secrets in layers, pinned base, minimal runtime, `.dockerignore`.
- Writing or reviewing a compose file for local development or a single-host deployment.
- Proving an image still works after a change (size, layers, smoke test, CVE scan).
- Testing an install or setup script inside a disposable, isolated container.

## When not to use

- Kubernetes manifests, charts, overlays or pod failures: use `container-orchestration`.
- The CI workflow that builds, scans and pushes the image: use `ci-pipelines`.
- Rolling a new image out to production (canary, rollback): use `safe-deploy`.
- Repository-wide dependency, SBOM or provenance review: use `supply-chain-audit`.
- A secret already leaked into an image or git history: use `secrets-management`.
- Devcontainers and local toolchain setup: use `dev-environment-setup`.

## Steps

1. **Inspect before writing.** Detect the runtime and framework from the manifests (`package.json`, `pyproject.toml`/`requirements.txt`, `go.mod`, `Cargo.toml`, `pom.xml`/`build.gradle`, `Gemfile`, `composer.json`), the build command and output directory, the start command, the listening port and a health endpoint. Read the existing Dockerfile, compose files and `.dockerignore`. If a Dockerfile already exists, present the change as a diff and ask before overwriting it; never replace it silently.
2. **Take a baseline.** For an existing setup, run the analyzers and record the current numbers so the report can show before and after:
   ```bash
   SKILL_DIR=<directory containing this SKILL.md>
   python3 "$SKILL_DIR/scripts/dockerfile_analyzer.py" Dockerfile
   python3 "$SKILL_DIR/scripts/compose_validator.py" compose.yaml
   docker image ls <name>:<tag>        # size
   docker history <name>:<tag>         # layers and which step adds weight
   ```
3. **Choose the base image** with this decision tree, then pin it:
   ```
   Compiled static binary (Go, Rust, C)?   -> distroless/static or scratch (copy CA certs if needed)
   Needs glibc (Python C extensions, most native Node modules, JVM)? -> *-slim (Debian based)
   Needs a shell for debugging, musl is fine?                        -> *-alpine
   No shell or package manager wanted at runtime?                    -> distroless runtime image
   Many OS packages?                                                 -> debian-slim with --no-install-recommends
   ```
   Use a specific version tag, never `latest`. In CI and production pin the digest too (`image:tag@sha256:...`, read it with `docker buildx imagetools inspect image:tag`) and let a dependency bot bump it. Full SDK images (`python:3.12`, `node:22`, `golang:1.23`) belong only in build stages. If the image must run on amd64 and arm64, pick bases that publish both and never download arch-specific binaries without `TARGETARCH`.
4. **Split into stages.** Dependencies (copy only manifests and lockfiles, install with a cache mount), build (copy source, build, optionally test, prune dev dependencies), runtime (minimal base, only built artifacts and production dependencies). Name the stages and `COPY --from=<stage>` exact paths, never the whole build directory. Language templates: [references/dockerfile-patterns.md](references/dockerfile-patterns.md).
5. **Apply the cache and size rules.**
   - Order instructions from least to most frequently changing; dependency manifests before source.
   - One `RUN` per logical step that also cleans up: `apt-get update && apt-get install -y --no-install-recommends ... && rm -rf /var/lib/apt/lists/*`; `apk add --no-cache`; `pip install --no-cache-dir`; `npm ci` (with `--omit=dev` for runtime).
   - BuildKit cache mounts for package managers: `RUN --mount=type=cache,target=/root/.cache/pip ...`. Do not merge steps that change independently just to save a layer.
   - A strict `.dockerignore` (at least `.git`, `.env`, `.env.*`, dependency folders, build output, logs).
   - Targets: a typical web service runtime image under 200 MB; anything over 1 GB needs a multi-stage build.
6. **Harden the image.**
   - Final stage runs as a dedicated non-root user with a numeric UID (`USER 10001`), created after all root-only steps; use `COPY --chown`.
   - No secrets in `ENV`, `ARG` or copied files: use `RUN --mount=type=secret,id=...` with `docker build --secret`, and inject runtime secrets at start.
   - Exec-form `CMD`/`ENTRYPOINT` so the process receives SIGTERM; add a small init (`tini`, `dumb-init` or `docker run --init`) when the process spawns children.
   - No `curl | sh`: download a pinned version and verify its checksum. No `sudo`, no `chmod 777`, minimal packages.
   - `HEALTHCHECK` for compose and plain engine runs (Kubernetes ignores it and uses probes).
   - Keep security fixes in a separate commit or diff section from size and speed optimizations, so each can be reviewed and reverted alone.
7. **Write the compose file** when several services run together. Rules and full examples: [references/compose-patterns.md](references/compose-patterns.md).
   - Healthcheck on every long-running service and `depends_on` with `condition: service_healthy`.
   - Pinned image versions; named volumes for data; explicit networks with the data tier on an `internal: true` network.
   - Publish only ports that need host access; bind local-only tools to `127.0.0.1`.
   - Secrets from an untracked `.env` (commit a documented `.env.example`), `env_file` or compose `secrets:`; never literal values in the compose file. Use `${VAR:?message}` for required variables.
   - Memory and CPU limits, `restart: unless-stopped`, log rotation (`max-size`, `max-file`).
   - Runtime hardening: `cap_drop: [ALL]`, `security_opt: ["no-new-privileges:true"]`, `read_only: true` with `tmpfs` for writable paths.
   - Dev versus production through `compose.override.yaml` (auto-loaded, dev only) or profiles; production runs with explicit `-f` files.
8. **Build and prove it** (Verification below). Do not recommend an optimized Dockerfile you have not built and run; if no engine is available, say that the result is unverified.
9. **Tag deliberately:** `<name>:<semver>` for releases, `<name>:<git-sha-short>` for CI builds, `latest` at most for local convenience and never as a deployment reference.
10. **Report** in the format under Verification, listing each change with its reason and effect.

## Verification

```bash
SKILL_DIR=<directory containing this SKILL.md>
# static gates (exit 1 when a finding at or above the level exists)
python3 "$SKILL_DIR/scripts/dockerfile_analyzer.py" Dockerfile --fail-on high
docker compose config --quiet && docker compose config --format json > "${TMPDIR:-/tmp}/compose.json"
python3 "$SKILL_DIR/scripts/compose_validator.py" "${TMPDIR:-/tmp}/compose.json" --fail-on high

# build, size, layers
DOCKER_BUILDKIT=1 docker build -t app:candidate .
docker image ls app:candidate
docker history --no-trunc app:candidate | head -20

# smoke test: the container starts, answers, and stops cleanly
docker run --rm -d --name app-smoke -p 127.0.0.1:8080:8080 app:candidate
curl -fsS http://127.0.0.1:8080/health && docker logs --tail 20 app-smoke
docker stop app-smoke                       # must exit within the grace period (SIGTERM handled)
docker run --rm --entrypoint id app:candidate   # uid must not be 0 (skip for shell-less images; use docker inspect)

# vulnerability scan with an open-source scanner, if installed
trivy image --severity HIGH,CRITICAL app:candidate     # or: grype app:candidate

# compose stack
docker compose up -d --wait && docker compose ps
```

Report:

```
Image: <name>:<tag>    Base: <base image@digest>
Before: <size> MB, <layers> layers    After: <size> MB, <layers> layers    (-<percent>%)
Smoke test: pass|fail (<command>)     Runs as: uid <n>     SIGTERM stop: <seconds> s
Vulnerabilities: <C> critical, <H> high (scanner <name> <version>) | not scanned: <reason>
Analyzer: dockerfile score <n>/100, compose score <n>/100, gate --fail-on high: pass|fail
Changes:
  1. <change> (<effect, e.g. -600 MB or security>)
```

After any engine operation, confirm the result instead of assuming it: more checks in [references/build-verify.md](references/build-verify.md).

## Pitfalls

- Alpine uses musl: Python wheels and native Node modules may compile from source or break. Prefer `-slim` when in doubt.
- A server bound to `127.0.0.1` inside the container is unreachable through a published port; bind `0.0.0.0` inside the container and restrict exposure on the host side.
- Shell-form `CMD` makes `sh` PID 1: SIGTERM never reaches the app and every stop takes the full grace period.
- `COPY . .` without a `.dockerignore` sends `.git` and `.env` into the build context and possibly into the image.
- Short-form `depends_on` only waits for the container to start, not for the dependency to be ready.
- Bind mounts and non-root users clash on UID/GID; use named volumes or match the numeric IDs.
- BuildKit cache mounts are empty on fresh CI runners unless the cache is exported and imported.
- A Linux container does not prove macOS or Windows behavior; test those natively.
- `docker compose down -v` and `docker system prune -a --volumes` delete named volumes and data. Diagnose with `docker system df` first, prune selectively, and only after explicit confirmation.
- The analyzers read text and use heuristics: treat findings as prompts to check, and never as proof that the image is safe.

## Requirements

- `python3` 3.8+ (standard library only) for `scripts/dockerfile_analyzer.py` and `scripts/compose_validator.py`. The compose validator uses PyYAML when present and otherwise a built-in parser for block-style YAML; feeding it `docker compose config --format json` is the most accurate input.
- A container engine with BuildKit and Compose v2 for build and smoke tests.
- Optional: an open-source image vulnerability scanner (for example Trivy or Grype). No paid service or account is needed.

## References

- [references/dockerfile-patterns.md](references/dockerfile-patterns.md): stage skeleton, Go, Node, Python and Rust templates, base image sizes, cache mounts, secrets, healthchecks, init, multi-arch, labels, `.dockerignore`.
- [references/compose-patterns.md](references/compose-patterns.md): production-like stack, dev and prod overrides, network isolation, worker and queue, secrets, logging, `.env.example`, troubleshooting.
- [references/build-verify.md](references/build-verify.md): build, tag and scan commands, post-operation checks, safe cleanup, troubleshooting table.
- [references/installer-test-harness.md](references/installer-test-harness.md): isolation contract for testing install scripts in throwaway containers.
- `scripts/dockerfile_analyzer.py`: 23 rules (tags and digests, cache, secrets, root, shell form, curl-pipe-shell, single-stage SDK images, `.dockerignore`); `--security`, `--fail-on`, `--output json`, `--demo`.
- `scripts/compose_validator.py`: healthchecks, image pinning, literal secrets, dependency conditions, socket and host mounts, privileges, exposed data ports, port conflicts, limits, hardening; `--strict`, `--fail-on`, `--demo`.
