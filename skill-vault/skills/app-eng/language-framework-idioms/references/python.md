# Python

Assumes Python 3.11 or later (`asyncio.TaskGroup`, `ExceptionGroup`, `StrEnum`); notes mark 3.12+ syntax. Read `requires-python`, `.python-version` and the CI matrix first.

Sub-files, load only the one you need:

| Topic | File |
|---|---|
| Settings, environment variables, secrets | [python/configuration.md](python/configuration.md) |
| Logging, correlation IDs, metrics, tracing | [python/observability.md](python/observability.md) |
| Context managers, cleanup, streaming | [python/resources.md](python/resources.md) |
| Layout, modules, packaging, design principles | [python/project-structure.md](python/project-structure.md) |
| Review checklist | [python/anti-patterns.md](python/anti-patterns.md) |
| FastAPI | [python/fastapi.md](python/fastapi.md) |
| Django and Django REST Framework | [python/django.md](python/django.md) |

## Detect

- Project and dependencies: `pyproject.toml` (`[project]`, `[tool.uv]`, `[tool.poetry]`), lock file (`uv.lock`, `poetry.lock`), `requirements*.txt`; `setup.py` or `setup.cfg` means a legacy layout.
- Tooling: `[tool.ruff]`, `[tool.mypy]` or `pyrightconfig.json` / `[tool.pyright]`, `[tool.pytest.ini_options]`.
- Frameworks: `fastapi`, `django` (`manage.py`), `flask`; jobs: `celery`, `rq`, `dramatiq`; data: `sqlalchemy`, `alembic`, `asyncpg`.
- Runner prefix: `uv run`, `poetry run`, or an activated virtual environment. Use the one the repository uses.

## Idioms

- Annotate every public signature. `X | None` instead of `Optional[X]` (3.10+). PEP 695 aliases and generics (`type Vector = list[float]`, `def first[T](xs: list[T]) -> T`) only on 3.12+.
- `Protocol` for structural interfaces; `@dataclass(slots=True, frozen=True)` for internal data; Pydantic v2 models at boundaries (API payloads, config, external data).
- `StrEnum` (3.11+) for string enumerations; `match` for structural dispatch; type narrowing with `if x is None: raise ...`.
- Parse at the boundary into domain types and fail fast with a message that says what was wrong and what is allowed:

  ```python
  def parse_output_format(value: str) -> OutputFormat:
      try:
          return OutputFormat(value.lower())
      except ValueError:
          valid = ", ".join(f.value for f in OutputFormat)
          raise ValueError(f"Invalid format {value!r}; valid: {valid}") from None
  ```

- `pathlib` over `os.path`; f-strings; comprehensions over `map`/`filter` with lambdas; generators and `itertools` for large data; `"".join(parts)` instead of `+=` in loops.
- `functools.cache` or `lru_cache` for expensive pure functions.
- Absolute imports; `__all__` on modules and packages that form a public surface.
- Security defaults: `secrets` (not `random`) for tokens; never `eval`, `exec` or `pickle.loads` on untrusted input; `yaml.safe_load`; resolve and check user-supplied paths with `Path.resolve()` against an allowed root.

## Concurrency

| Workload | Approach |
|---|---|
| Many concurrent network or database calls | `asyncio` with async-native clients |
| CPU-bound work | `ProcessPoolExecutor` / `multiprocessing` |
| Async code that must call a blocking library | `await asyncio.to_thread(func, ...)` |
| Simple script, few connections | Stay synchronous |

**Key rule:** a call path is fully sync or fully async. Mixing them hides blocking calls.

- `asyncio.TaskGroup` (3.11+) for structured concurrency: one failure cancels the siblings and errors arrive as an `ExceptionGroup` (`except* SomeError`).

  ```python
  async def load_dashboard(user_id: str) -> Dashboard:
      async with asyncio.TaskGroup() as tg:
          user = tg.create_task(users.get(user_id))
          orders = tg.create_task(orders_repo.for_user(user_id))
      return Dashboard(user=user.result(), orders=orders.result())
  ```

- `gather(..., return_exceptions=True)` only when partial failure is intended, then inspect every result.
- Bound concurrency with `asyncio.Semaphore(n)`; set deadlines with `async with asyncio.timeout(s)` (3.11+) or `asyncio.wait_for`.
- Keep a reference to every task created with `create_task` (store it or use a TaskGroup); unreferenced tasks can be garbage-collected mid-flight.
- Cancellation: catch `asyncio.CancelledError` only to clean up, then re-raise.

  ```python
  async def run() -> None:
      try:
          await work()
      except asyncio.CancelledError:
          await release()
          raise
  ```

- Reuse one `httpx.AsyncClient` (or `aiohttp.ClientSession`) per application, not one per request; use async database drivers (asyncpg, SQLAlchemy async) in async code.

## Errors

- One project base exception with specific subclasses; built-in types where they fit:

  | Failure | Exception |
  |---|---|
  | Invalid value | `ValueError` |
  | Wrong type | `TypeError` |
  | Missing key | `KeyError` |
  | Operation failed (service unavailable) | `RuntimeError` or a project subclass |
  | Deadline exceeded | `TimeoutError` |
  | Missing file / no permission | `FileNotFoundError` / `PermissionError` |

- Chain causes with `raise DomainError(...) from exc`.
- Catch specific exceptions; never a bare `except:` or `except Exception: pass`. Log with `logger.exception(...)` to keep the traceback. Use `contextlib.suppress(SpecificError)` for intentionally ignored cases.
- Batches record successes and failures separately instead of aborting on the first bad item.
- Retry only transient failures (`ConnectionError`, `TimeoutError`, HTTP 429, 502, 503, 504) with exponential backoff and jitter, a cap on attempts and on total time, logged, at one layer only. Never retry `ValueError`, authentication failures or other 4xx responses. `tenacity` is a common choice:

  ```python
  @retry(
      retry=retry_if_exception_type((ConnectionError, TimeoutError)),
      stop=stop_after_attempt(5) | stop_after_delay(60),
      wait=wait_exponential_jitter(initial=1, max=30),
      before_sleep=before_sleep_log(logger, logging.WARNING),
  )
  def fetch(url: str) -> dict: ...
  ```

## Testing

- pytest with fixtures in `conftest.py` scoped deliberately, `@pytest.mark.parametrize`, markers registered in config (`slow`, `integration`).
- Name tests `test_<unit>_<scenario>_<expected>`; cover error paths and edge cases, not only the happy path.
- Mock only external boundaries, patched where they are looked up; keep integration tests for critical paths.
- Retry logic: drive it with a mock whose `side_effect` fails twice then succeeds, and assert the call count; assert that permanent errors are not retried.
- Time: inject a clock or freeze it (freezegun, time-machine). Async tests: pytest-asyncio or the anyio plugin.
- Coverage as a gap finder: `pytest --cov=<pkg> --cov-report=term-missing`. Runner details: `test-stack-patterns`.

## Anti-patterns

The full review checklist is in [python/anti-patterns.md](python/anti-patterns.md). The most frequent: bare `except`, blocking calls inside `async def`, ORM models returned from API handlers, configuration hard-coded or read with `os.getenv` all over the code, retries at two layers, mutable default arguments (`def f(items=[])`), untyped public functions.

## Closing chain

Prefix each command with `uv run` or `poetry run` when the project uses them.

```bash
ruff format --check .            # or: black --check .
ruff check .
mypy .                            # or: pyright  (strict where the config says so)
pytest -x -q
```

Schema state, when the project has migrations:

```bash
alembic check                                         # Alembic 1.9+: fails if models and migrations diverge
python manage.py makemigrations --check --dry-run     # Django
python manage.py showmigrations                       # Django: confirm nothing unapplied
```

Lock file in sync: `uv lock --check` or `poetry check --lock`, matching the tool in use.
