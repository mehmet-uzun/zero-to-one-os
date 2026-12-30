# acme-project

One sentence: what this does and for whom.

## Requirements

- Runtime: see `.nvmrc` / `.python-version` / `rust-toolchain.toml` (the pinned version is the supported one)
- Package manager: <npm | pnpm | uv | cargo | go>, version pinned in <file>
- Services for local development: <none | PostgreSQL via docker compose>

## Quick start

```bash
git clone <repository-url> acme-project
cd acme-project
make setup        # installs from the lockfile, creates .env from .env.example if missing
make check        # lint + typecheck + tests; must pass before you change anything
make run          # starts the app on http://127.0.0.1:8080
```

## Commands

| Command | What it does |
|---|---|
| `make setup` | install dependencies exactly as locked |
| `make format` | format all files |
| `make lint` | lint and format check, no writes |
| `make typecheck` | type checker |
| `make test` | test suite |
| `make check` | everything CI runs |

## Configuration

All settings come from environment variables; `.env.example` lists every one with a safe placeholder.

| Variable | Required | Default | Purpose |
|---|---|---|---|
| `PORT` | no | `8080` | HTTP port |
| `DATABASE_URL` | yes | | connection string for local development |

## Project layout

```
src/        application code
tests/      tests, mirroring src/
```

## Contributing

1. Branch from `main`.
2. Run `make check` before pushing; the pre-commit hook runs the fast subset.
3. Commit messages follow Conventional Commits (`feat: ...`, `fix: ...`).

## License

<SPDX identifier, for example MIT> - see [LICENSE](LICENSE). For private code with no license, say so explicitly.
