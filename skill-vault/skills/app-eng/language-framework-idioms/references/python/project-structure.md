# Python project structure

## Layout

Applications and libraries both default to the `src` layout; it stops tests from importing the working tree by accident.

```
project/
├── pyproject.toml        # single source of metadata, dependencies and tool config
├── uv.lock               # or poetry.lock; committed for applications
├── src/
│   └── acme_app/
│       ├── __init__.py   # public surface via __all__
│       ├── config.py
│       ├── api/          # HTTP handlers, request and response schemas
│       ├── services/     # business logic, framework-free
│       ├── repositories/ # data access
│       └── models/       # domain entities
└── tests/
    ├── conftest.py
    ├── unit/
    └── integration/
```

- **Layered** (`api`, `services`, `repositories`, `models`) suits small and medium services. Dependencies point one way: API to service to repository. A service never imports from the API layer; shared types go in a lower module both can import.
- **Domain-first** (`users/`, `orders/`, each with its own models, service, repository, API) suits larger codebases with clear sub-domains; keep a small `shared/` for cross-cutting pieces.
- Prefer flat structures; add a sub-package only for a genuine sub-domain. `core/internal/services/impl/user/` is a smell.
- Pick one test placement (parallel `tests/` tree or co-located `test_*.py`) and use it everywhere.

## Modules

- One concept per file; consider splitting past roughly 300 to 500 lines, or when a file changes for unrelated reasons.
- `snake_case` file names that match their content (`user_repository.py` holds `UserRepository`); no cryptic abbreviations.
- `__all__` lists the public names of a package's `__init__.py`; everything else is internal by omission.
- Absolute imports (`from acme_app.services import UserService`).

## pyproject.toml essentials

```toml
[project]
name = "acme-app"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = ["httpx>=0.27", "pydantic>=2.6"]

[dependency-groups]          # PEP 735; or [project.optional-dependencies] / tool-specific dev groups
dev = ["pytest>=8", "ruff>=0.5", "mypy>=1.10"]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"
```

- Direct dependencies get minimum versions; exact pins live in the lock file.
- With uv: `uv add <pkg>`, `uv add --dev <pkg>`, `uv sync --locked` in CI (fails when the lock file is stale), `uv run <cmd>`. With Poetry: `poetry add`, `poetry sync` (2.x; `poetry install --sync` on 1.x), `poetry run`.
- Libraries ship a `py.typed` marker when they are typed.

## Design principles

- KISS: the simplest thing that works; a dict of callables beats a factory registry until proven otherwise.
- Single responsibility: list the reasons a class could change; if they come from different domains (HTTP parsing, business rules, formatting), split it.
- Composition over inheritance; keep wrapper chains two or three levels deep.
- Rule of three before abstracting, unless duplicated copies are already drifting apart and causing bugs, then extract now and test the shared behaviour.
- Constructor injection for dependencies. A constructor with seven or more parameters signals too many responsibilities, not a reason to drop injection.
- Keep business logic pure (inputs in, result out) and push I/O to the edges so it is testable without mocks.
- Functions stay small (roughly 20 to 50 lines) with one purpose.
