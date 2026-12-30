# Python review notes

Load with `universal.md`. Only Python specifics are here. For ML training, feature or serving code also load `ml-production.md`.

## Before reviewing

Prefer the project's own commands. Examples: `ruff check .`, `mypy .`, `black --check .` or `ruff format --check`, `bandit -r .`, `pytest`. Django projects: `python manage.py check` and `python manage.py makemigrations --check`.

## Risk signals

- `print()` instead of the logging module; `# noqa` and `# type: ignore` without a reason.
- `eval` / `exec` anywhere near input; `pickle` on anything external.

## Security

- f-strings, `%` or `.format()` building SQL: use parameters or the ORM.
- `subprocess` with `shell=True` and user input: pass a list of arguments.
- User-controlled paths: normalize and prefix-check; reject `..`.
- Unsafe deserialization: `pickle.loads`, `yaml.load` without `SafeLoader` (use `yaml.safe_load`), `marshal`, `shelve` on untrusted data.
- Weak hashes (MD5, SHA-1) for passwords or signatures; `random` instead of `secrets` for tokens.
- Server-side template injection: `render_template_string` (or any template from user text).
- `DEBUG = True` or a hardcoded `SECRET_KEY` in committed settings.

## Errors

- Bare `except:` catches `BaseException`, including `KeyboardInterrupt` and `SystemExit`.
- `except Exception: pass` and other silent swallows.
- `raise e` inside `except` instead of `raise` (or `raise NewError(...) from e`): loses or misattributes the traceback.
- One broad `try` covering several operations with different failure modes: split it.
- `assert` for runtime validation: stripped under `python -O`.

## Async

- `time.sleep` or blocking I/O (`requests`, sync DB drivers, file reads) inside `async def`: use async libraries or `run_in_executor` / `asyncio.to_thread`.
- `loop.run_until_complete` inside an already running loop.
- CPU-bound work in a coroutine without offloading to a process pool.
- Threading and asyncio mixed without a clear bridge.

## Resources

- `open()` without a `with` block.
- A `requests.Session` or HTTP client created per call instead of reused; missing timeouts on HTTP calls.
- Whole large files read with `.read()` where streaming works.

## Idioms and types

- Mutable default arguments (`def f(items=[])`): use `None` and create inside.
- Public functions without type hints; `Any` where a precise type exists; bare `list` / `dict` without type parameters.
- `TypedDict`, `dataclass` or a model class instead of loose dicts for structured data.
- `x == None` instead of `x is None`; falsy checks where `0` or `""` are valid values.
- `type(x) == T` instead of `isinstance`; `from module import *`; shadowing builtins (`list`, `dict`, `id`).
- Functions returning `None` implicitly on some paths and a value on others.

## Infrastructure anti-patterns

- Timeout and retry logic copy-pasted per call instead of centralized in one client or decorator.
- Double retry: application retries around a client that already retries.
- Configuration and secrets hardcoded instead of typed settings from the environment.
- ORM models returned directly from API handlers instead of response schemas (leaks fields, couples layers).
- Business rules interleaved with SQL or HTTP calls, making them untestable without I/O.
- Batch functions that abort on the first bad item, or drop failures silently: return successes and failures.

## Performance

- `+=` string building in loops: `"".join(...)`.
- `re.compile` inside a loop; membership tests on large lists instead of sets.
- `len(queryset)` or truthiness on a queryset where `.count()` / `.exists()` works.

## Django

- **ORM:** N+1 on related objects without `select_related` / `prefetch_related`; multi-step writes without `transaction.atomic()`; `get()` without handling `DoesNotExist`; `bulk_create` that silently drops conflicts; `save()` without `update_fields` where concurrent writers can clobber columns.
- **Migrations:** model change without a migration; column removal in one deploy (make it nullable and stop using it first, drop later); `RunPython` without `reverse_code`; `atomic = False` without a reason.
- **Security:** `mark_safe` on user input; `@csrf_exempt` on a non-webhook view; DRF views relying on the global default `permission_classes` without intent; serializers with `fields = "__all__"`; missing `read_only_fields`; no throttling on auth endpoints; uploads without size and extension checks.
- **API:** list endpoints without pagination; nested writable serializers without an explicit `update()`.
- **Structure:** business logic in views or serializers instead of a service layer; signals where an explicit call is clearer; signal receivers not registered in `AppConfig.ready()`; `default=[]` / `default={}` on model fields (use `default=list`).
- **Tests:** no test of the permission boundary; `force_authenticate` hiding the auth path; tests missing the DB marker and silently not touching the database.
- **Background tasks:** idempotent; transient failures retried by the task framework, not swallowed.

## FastAPI

- Hardcoded secrets; SQL by interpolation; auth dependencies that skip expiry or signature checks.
- Response models that expose password hashes, tokens or internal auth fields: separate request, update and response schemas.
- Blocking DB or HTTP clients inside `async def` routes.
- DB sessions created inline in handlers instead of through a dependency; app factory and router boundaries mixed.
- Test dependency overrides pointing at the wrong dependency object (the test silently uses the real one).
- `allow_origins=["*"]` together with credentials; write endpoints without request validation; list endpoints without pagination; external HTTP clients without timeouts.
- Close the review with two lines: `Tests checked:` (commands run or why skipped) and `Residual risk:` (what could not be verified).

## Flask

- No error handlers for expected failures; CSRF protection missing on form endpoints.
