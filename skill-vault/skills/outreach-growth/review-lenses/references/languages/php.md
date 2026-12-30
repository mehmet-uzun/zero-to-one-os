# PHP review notes

Load with `universal.md`. Only PHP specifics are here.

## Before reviewing

Run the project's automated checks first (PHPStan or Psalm, the formatter in test mode, PHPUnit, `composer audit`). If an automated check the project relies on fails, that alone blocks: report it before anything else.

## Risk signals

- `var_dump`, `print_r`, `dd()`, `dump()` left in; `@` error suppression; `phpcs:ignore` / `phpstan-ignore` without a reason.
- `eval()` anywhere; superglobals (`$_GET`, `$_POST`, `$_REQUEST`, `$_COOKIE`) used directly.
- Missing `declare(strict_types=1);` in non-view files.

## Security

- Superglobals or request data concatenated into SQL: PDO prepared statements or ORM bindings; `DB::raw` / `whereRaw` only with bound parameters.
- Mass assignment: `$guarded = []` or `create($request->all())`; whitelist `$fillable` and use validated input.
- Unescaped output: `echo $_GET[...]`, raw Blade output `{!! !!}` of user data; use escaping (`htmlspecialchars` with `ENT_QUOTES`, or `{{ }}`).
- `include` / `require` with user-controlled paths (file inclusion).
- `shell_exec`, `exec`, `system`, `passthru` with user input.
- `unserialize()` on untrusted data.
- Uploads without MIME, extension allowlist and size checks; user paths in storage calls.
- `header("Location: " . $userUrl)` without validation (open redirect); state-changing forms without CSRF tokens.
- MD5 or homemade crypto for passwords: `password_hash` / `password_verify`.

## Errors

- Empty `catch`, or `catch (\Exception $e) {}` without logging.
- `die()` / `exit()` for error handling in library code; `@` instead of checking return values; `trigger_error` in new code.
- Controller actions without validation (form requests or explicit rules).

## Concurrency and requests

- Long synchronous work in the request cycle: queue it.
- `sleep()` in request handlers (blocks the worker).
- Static mutable state in long-running servers (Swoole, RoadRunner) leaking across requests.
- Queued jobs that are not idempotent.
- Sessions held open during long operations (`session_write_close()` first).

## Resources and performance

- Connections and file or curl handles not closed on every path.
- N+1 ORM queries: eager loading (`with()`, `load()`, joins); `all()` without pagination.
- `file_get_contents` on remote URLs in a request without a timeout; `in_array` on large arrays without strict mode where a keyed lookup works.

## Types and idioms

- Missing parameter and return types; `mixed` where a union type fits; untyped properties.
- `readonly` on promoted properties never reassigned; `final` on classes not designed for extension.
- `match` over `switch`; enums over class constants; nullsafe `?->` over nested `isset`.
- Global variables; functions over 50 lines; more than 5 parameters (DTO or value object).

## Framework checks

- Laravel: thin controllers (logic in actions or services), form requests with `validated()`, policies or gates for authorization, route model binding, `$fillable` and `$casts`, queue job idempotency.
- Livewire: validation rules and `authorize()` in components; Filament: access checks and policies on forms and tables.
- Plain PHP: PDO prepared statements, password hashing API, header-based CSRF for APIs.
