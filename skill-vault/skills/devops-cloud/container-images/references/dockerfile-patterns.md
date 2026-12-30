# Dockerfile patterns

Templates and rules referenced from `SKILL.md`. Adapt versions to the project; the tags below are examples, not recommendations of a specific release.

## Generic three-stage skeleton

```dockerfile
# syntax=docker/dockerfile:1
ARG BASE_BUILD=<sdk-image>:<version>
ARG BASE_RUNTIME=<runtime-image>:<version>

# 1. dependencies: changes only when manifests or lockfiles change
FROM ${BASE_BUILD} AS deps
WORKDIR /src
COPY <manifest> <lockfile> ./
RUN --mount=type=cache,target=<package-cache-dir> <install command using the lockfile>

# 2. build: changes on every source edit
FROM deps AS build
COPY . .
RUN <build command> && <prune dev dependencies>

# 3. runtime: minimal, non-root, artifacts only
FROM ${BASE_RUNTIME} AS runtime
WORKDIR /app
RUN <create user with numeric uid 10001>          # skip on distroless :nonroot images
COPY --from=build --chown=10001:10001 /src/<artifact> ./
USER 10001
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 CMD <cheap health command>
ENTRYPOINT ["<executable>"]
CMD ["<default args>"]
```

`docker build --target runtime .` builds only what the runtime stage needs; BuildKit runs independent stages in parallel.

## Go (static binary)

```dockerfile
FROM golang:1.23-alpine AS build
WORKDIR /src
COPY go.mod go.sum ./
RUN --mount=type=cache,target=/go/pkg/mod go mod download
COPY . .
ARG TARGETOS TARGETARCH
RUN --mount=type=cache,target=/go/pkg/mod --mount=type=cache,target=/root/.cache/go-build \
    CGO_ENABLED=0 GOOS=$TARGETOS GOARCH=$TARGETARCH go build -trimpath -ldflags="-s -w" -o /out/server ./cmd/server

FROM gcr.io/distroless/static-debian12:nonroot
COPY --from=build /out/server /server
USER nonroot:nonroot
ENTRYPOINT ["/server"]
```

Distroless has no shell, so `HEALTHCHECK CMD curl ...` cannot work; give the binary a `healthcheck` subcommand (`HEALTHCHECK CMD ["/server", "healthcheck"]`) or rely on orchestrator probes.

## Node.js / TypeScript

```dockerfile
FROM node:22-alpine AS deps
WORKDIR /app
COPY package.json package-lock.json ./
RUN --mount=type=cache,target=/root/.npm npm ci

FROM deps AS build
COPY . .
RUN npm run build && npm prune --omit=dev

FROM node:22-alpine AS runtime
RUN apk add --no-cache tini
WORKDIR /app
ENV NODE_ENV=production
COPY --from=build --chown=node:node /app/dist ./dist
COPY --from=build --chown=node:node /app/node_modules ./node_modules
COPY --chown=node:node package.json ./
USER node
EXPOSE 3000
HEALTHCHECK --interval=30s --timeout=3s CMD wget -qO- http://127.0.0.1:3000/health || exit 1
ENTRYPOINT ["/sbin/tini", "--"]
CMD ["node", "dist/server.js"]
```

Use a full `node:<version>` (Debian) build stage when native modules need a compiler, and keep the alpine or slim runtime.

## Python

```dockerfile
FROM python:3.12-slim AS build
ENV PIP_DISABLE_PIP_VERSION_CHECK=1 PYTHONDONTWRITEBYTECODE=1
RUN python -m venv /opt/venv
ENV PATH=/opt/venv/bin:$PATH
WORKDIR /src
COPY requirements.txt .
RUN --mount=type=cache,target=/root/.cache/pip pip install -r requirements.txt
COPY . .

FROM python:3.12-slim AS runtime
RUN groupadd -r -g 10001 app && useradd -r -u 10001 -g app -s /sbin/nologin app
ENV PATH=/opt/venv/bin:$PATH PYTHONUNBUFFERED=1
WORKDIR /app
COPY --from=build /opt/venv /opt/venv
COPY --from=build --chown=app:app /src/app ./app
USER 10001
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

If wheels need compilers, install `build-essential` only in the build stage. Copying the virtualenv keeps compilers out of the runtime image.

## Rust

```dockerfile
FROM rust:1.82-slim AS build
WORKDIR /src
COPY Cargo.toml Cargo.lock ./
RUN mkdir src && echo 'fn main(){}' > src/main.rs && cargo build --release && rm -r src   # dependency layer
COPY . .
RUN touch src/main.rs && cargo build --release

FROM debian:bookworm-slim
RUN useradd -r -u 10001 app
COPY --from=build /src/target/release/app /usr/local/bin/app
USER 10001
ENTRYPOINT ["/usr/local/bin/app"]
```

For a fully static binary (musl target), the runtime can be `scratch` or `distroless/static`.

## Base image orientation

Approximate compressed sizes; check the real numbers with `docker image ls` after pulling.

| Base | Approx. size | Use for |
|---|---|---|
| `scratch` | 0 MB | Static binaries that need nothing else |
| `distroless/static` | 2 MB | Static binaries plus CA certs and tzdata |
| `alpine` | 4-8 MB | Minimal Linux with a shell; musl libc |
| `distroless/base`, `distroless/cc` | 20-25 MB | Dynamically linked binaries, no shell |
| `debian:*-slim` | 30 MB | glibc plus apt |
| `python:*-slim` | 45 MB | Python runtime, C extensions work |
| `node:*-alpine` | 45 MB | Node runtime |
| `golang`, `rust`, `node`, `python` (full) | 300-550 MB | Build stages only, never runtime |

Alpine when size matters and musl is fine. Slim when you need glibc (numpy, pandas, many native modules). Distroless for production images that need no shell or package manager; debug with an ephemeral debug container instead of a shell in the image.

## Layer rules

```dockerfile
# bad: three layers, cache left behind
RUN apt-get update
RUN apt-get install -y curl git
RUN rm -rf /var/lib/apt/lists/*

# good: one layer, nothing left behind
RUN apt-get update \
 && apt-get install -y --no-install-recommends curl git \
 && rm -rf /var/lib/apt/lists/*
```

- Every `RUN`, `COPY` and `ADD` creates a layer; deleting a file in a later layer does not shrink the image.
- `COPY` over `ADD` unless you need tar auto-extraction.
- `WORKDIR` instead of `RUN cd ...`.
- `apt-get upgrade` makes builds non-reproducible; rebuild on a newer patched base image.

## Cache mounts (BuildKit)

```dockerfile
RUN --mount=type=cache,target=/root/.cache/pip pip install -r requirements.txt
RUN --mount=type=cache,target=/root/.npm npm ci
RUN --mount=type=cache,target=/go/pkg/mod go mod download
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked \
    --mount=type=cache,target=/var/lib/apt,sharing=locked \
    apt-get update && apt-get install -y --no-install-recommends curl
```

In CI, persist the build cache with the builder's cache export and import options (registry or CI cache backend); otherwise every runner starts cold.

## Secrets at build time

```dockerfile
# bad: visible in image history and layers
ARG NPM_TOKEN
ENV API_KEY=...

# good: mounted for one RUN only, never stored in a layer
RUN --mount=type=secret,id=npm_token,env=NPM_TOKEN npm ci
```

```bash
docker build --secret id=npm_token,env=NPM_TOKEN .
```

Runtime secrets are injected when the container starts (environment from a secret store, orchestrator secrets, or mounted files), never baked into the image.

## Healthcheck variants

```dockerfile
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 CMD curl -fsS http://127.0.0.1:8000/health || exit 1
HEALTHCHECK --interval=30s --timeout=3s --retries=3 CMD wget -q --spider http://127.0.0.1:8000/health || exit 1
HEALTHCHECK --interval=30s --timeout=3s --retries=3 CMD nc -z 127.0.0.1 8000 || exit 1
HEALTHCHECK --interval=10s --timeout=5s --retries=5 CMD pg_isready -U postgres || exit 1
HEALTHCHECK --interval=10s --timeout=3s --retries=3 CMD redis-cli ping | grep -q PONG
```

The health command must be cheap and must not depend on downstream services, or one slow dependency marks every replica unhealthy.

## PID 1 and signals

- Exec form (`CMD ["node", "server.js"]`) makes the app PID 1 so it receives SIGTERM.
- PID 1 does not reap zombies or apply default signal handlers; when the app spawns children, use `tini` or `dumb-init` as entrypoint, or start the container with `--init` / `init: true`.
- Handle SIGTERM in the app: stop accepting work, finish in-flight requests, exit within the grace period (10 s default for `docker stop`).

## Multi-architecture builds

```bash
docker buildx build --platform linux/amd64,linux/arm64 -t registry.example.com/acme/app:1.4.2 --push .
```

Use `TARGETOS`/`TARGETARCH` build args instead of hardcoded architecture names; cross-compile in the build stage (`--platform=$BUILDPLATFORM` on the build `FROM`) rather than emulating the whole build.

## Labels

```dockerfile
LABEL org.opencontainers.image.source="https://example.com/acme/app" \
      org.opencontainers.image.version="1.4.2" \
      org.opencontainers.image.revision="<git sha>" \
      org.opencontainers.image.description="Acme API"
```

## .dockerignore starter

```
.git
.gitignore
.env
.env.*
!.env.example
**/node_modules
**/__pycache__
*.pyc
.venv
dist
build
target
coverage
.pytest_cache
.next
.cache
*.log
.DS_Store
.vscode
.idea
Dockerfile*
compose*.yaml
docker-compose*.yml
```

Keep `Dockerfile*` and compose files out only if the build does not need them. Re-check the context size in the build output (`transferring context: ... MB`) after changes.
