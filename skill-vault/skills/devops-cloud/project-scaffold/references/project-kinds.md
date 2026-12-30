# Layouts and conventions by project kind

Ask which kind before generating anything; "sort of both" usually means two projects. Each kind adds a few rules on top of the common baseline (README, license, ignore files, pins, lint, tests, CI).

## Library (kutuphane)

```
acme/
├── src/acme/            # Python src layout; TS: src/ with "exports" in package.json
│   ├── __init__.py      # explicit public API (__all__), __version__
│   └── py.typed         # ship type information
├── tests/
├── pyproject.toml
├── CHANGELOG.md         # Keep a Changelog style, semver
└── README.md            # install, minimal example, API link, supported versions
```

- The public surface is explicit and small; everything else is private by convention.
- No application config, no logging setup, no global state at import time.
- Declare the supported runtime range (`requires-python`, `engines`) and test the oldest and newest in CI (matrix: `ci-pipelines`).
- Semantic versioning from 0.1.0; breaking changes bump major (or minor below 1.0).

## Command-line tool (cli)

```
acme-cli/
├── src/acme_cli/
│   ├── __main__.py      # entry: parse args, call app, map errors to exit codes
│   ├── cli.py           # argument parsing only
│   └── core.py          # logic, no I/O assumptions
├── tests/
└── pyproject.toml       # [project.scripts] acme = "acme_cli.__main__:main"
```

- Use an established argument parser; every command has `--help`, the tool has `--version`.
- Exit codes: `0` success, documented non-zero codes per failure class; never exit `0` after an error.
- Machine-readable output to stdout, diagnostics and logs to stderr; offer `--json` when scripts consume the output.
- No interactive prompts when stdin is not a TTY: fail with a clear message or read flags and env instead.
- Config precedence: flags > environment > config file > built-in default.
- File system, network and clock behind small interfaces so tests run without them.

## Service / API (web-saas)

```
acme-api/
├── src/acme_api/
│   ├── main.py          # composition root: build config, wire dependencies, start server
│   ├── config.py        # typed settings from env, validated at startup
│   ├── http/            # transport: routes, request validation, error mapping
│   ├── service/         # use cases, no framework imports
│   └── repo/            # persistence and outbound clients behind interfaces
├── migrations/          # schema changes only through migrations, from day one
├── tests/
├── .env.example         # every variable, safe placeholder values, comments
└── Dockerfile           # written with container-images
```

- Configuration comes from the environment, parsed once at startup; missing or invalid values fail fast with the variable name (never the value).
- Health endpoint (`/healthz` liveness, `/readyz` readiness checking dependencies).
- Structured logs to stdout; no secrets or full request bodies in logs.
- Graceful shutdown on SIGTERM: stop accepting, finish in-flight work, close pools.
- Error responses in one documented format (RFC 9457 problem details is a good default).
- Dependencies behind interfaces with in-memory fakes so unit tests need no network or database.

## Web application (web-saas)

```
acme-web/
├── src/
│   ├── app/             # routes only, thin
│   ├── features/<name>/ # components, hooks, server actions, queries, types per feature
│   ├── shared/          # truly reusable UI and utilities
│   └── server/          # server-only code: db client, auth config, external services
├── public/
├── .env.example         # split public (exposed to the browser) and server-only variables
└── tsconfig.json        # strict, path aliases such as "@/*": ["./src/*"]
```

- Feature isolation: a feature folder owns its components and data access; `shared/` only for code used by two or more features.
- Server-only code lives where the client bundle cannot import it.
- Variables exposed to the browser carry the framework's public prefix; nothing secret gets that prefix.
- Accessibility (semantic markup, keyboard paths, labels) is part of done.

## Agent service (ai-agent)

```
acme-agent/
├── src/acme_agent/
│   ├── main.py          # composition root: config, model client, tools, server or worker
│   ├── config.py        # model id as one config key, token and cost ceilings, from env
│   ├── agent/           # the chosen pattern (single call, workflow or agent loop); prompts as files
│   ├── tools/           # one module per tool, its impact tier declared next to it
│   └── domain/          # business rules, no model SDK imports
├── evals/               # held-out cases and the pass bar
├── tests/
└── .env.example         # API key variable name, never a value
```

- Pick the simplest pattern that works (single call, then workflow, then agent) and record it as the first ADR.
- The model id lives in exactly one config key; a model id literal anywhere else is a ratchet rule, so a deprecation is a one-line change.
- `domain/` and `tools/` never import the model SDK: an import-linter contract holds it ([module-boundary-guardrails](../../module-boundary-guardrails/SKILL.md)).
- Every tool declares an impact tier (read, write, irreversible); write and irreversible tools go through approval or a dry run.
- A per-request token or cost ceiling and a timeout; text that comes back from tools is data, never instructions (OWASP LLM01).
- The model client sits behind an interface with a recorded fake, so unit tests need no network or key; the eval set runs against the real model before a model or prompt change.

## Monorepo

```
acme/
├── apps/                # deployables: web, api, workers
├── packages/            # shared libraries, config presets (eslint, tsconfig)
├── README.md            # layout, how to run one app, how to add a package
├── lefthook.yml         # hooks once, at the root
└── <workspace file>     # pnpm-workspace.yaml | [tool.uv.workspace] | Cargo [workspace] | go.work
```

- One git repository, one hooks install, one CI entry at the root; never nested repositories or per-package hook installs.
- Each package has its own manifest, README and tests; shared config is extended, not copied.
- Workspace tools: pnpm workspaces (`pnpm-workspace.yaml` with `packages: ["apps/*", "packages/*"]`), uv workspace (`[tool.uv.workspace] members = ["packages/*"]`), Cargo (`[workspace] members = [...]`, shared `Cargo.lock`), Go (`go work init ./apps/api ./packages/core`; decide whether `go.work` is committed).
- CI builds only what changed (affected builds): `ci-pipelines`. Import boundaries between packages: [module-boundary-guardrails](../../module-boundary-guardrails/SKILL.md).

## Optional extras (ask, do not assume)

| File | When |
|---|---|
| `CONTRIBUTING.md` | others will contribute; branch, commit and review conventions, `make check` before PR |
| `CHANGELOG.md` | anything versioned and released |
| `CODEOWNERS` | review routing in a shared repository |
| `SECURITY.md` | public repository; how to report vulnerabilities |
| `.github/pull_request_template.md`, issue templates | team repository |
| Agent context file (`CLAUDE.md` or `AGENTS.md`) | agents will work in the repo; verified commands only, see `docs-governance` |
