# C review notes

Load with `universal.md`. Only C specifics are here. C++ files use `cpp.md`.

## Before reviewing

Use the project's build with warnings on (`-Wall -Wextra`, ideally `-Werror` in CI). Static analysis the project already runs (cppcheck, clang-tidy). For memory or threading findings that need runtime proof, suggest an AddressSanitizer, UndefinedBehaviorSanitizer or ThreadSanitizer run instead of asserting.

## Risk signals

- Debug `printf` / `fprintf(stderr, ...)` left in.
- Disabled warnings (`#pragma GCC diagnostic ignored`, `-w`).
- `TODO` near allocation or ownership code.
- Banned functions: `gets`, `strcpy`, `strcat`, `sprintf`, unbounded `scanf("%s")`.

## Security

- `gets` (always an overflow): `fgets`.
- `strcpy` / `strcat`: bounded variants with an explicit size (`strlcpy`/`strlcat` where available).
- `sprintf`: `snprintf` with the buffer size; check the return value for truncation.
- `scanf("%s", buf)` without a width.
- User data as a format string (`printf(user_input)`).
- Integer arithmetic used as an index or size without bounds checks; signed overflow (undefined behavior); `strlen` results stored in `int`.

## Memory and resources

- Every `malloc`/`calloc`/`realloc` path has a matching `free` on every exit path, including errors.
- `malloc` result not checked for `NULL`.
- `p = realloc(p, n)` leaks the old block on failure: assign to a temporary first.
- `fopen`, `open`, `socket`, `dup` without a matching close on every path.
- Unbounded variable-length arrays on the stack.
- Unclear ownership: document who frees each pointer; set pointers to `NULL` after `free`.
- `memcpy` on overlapping regions: `memmove`.

## Errors

- Ignored return values of `malloc`, `fopen`, `read`, `write`, `close`, `fclose` (writes can fail at close). Cast to `(void)` only with a reason.
- `errno` read after a function that does not set it, or not right after one that does.
- `assert` for runtime errors (removed with `NDEBUG`).
- `perror` as the only handling in library code: return the error to the caller; document the possible `errno` values.

## Concurrency

- Globals or `static` variables shared between threads without a mutex or `_Atomic`.
- Mutexes or semaphores used before initialization; inconsistent lock order across call sites.
- Signal handlers calling non-async-signal-safe functions (`malloc`, `printf`).
- `volatile` used as synchronization (it is not).

## Idioms and performance

- `size_t` for sizes and counts; `stdint.h` types for fixed widths; `intptr_t` instead of assuming pointer size equals `int`.
- `const` on pointer parameters the function does not modify.
- Magic numbers for sizes and offsets: named constants derived from `sizeof` where possible.
- `strlen` recomputed in a loop condition; large structs passed by value.
