# C++ review notes

Load with `universal.md`. Only C++ specifics are here. Rule IDs refer to the C++ Core Guidelines. In embedded or bare-metal code, or a legacy C-style codebase that cannot adopt modern features, apply rules selectively and say which ones you skipped.

## Before reviewing

Use the project's build with warnings on and the analyzers it already runs (`clang-tidy`, `cppcheck`). For lifetime, race or undefined-behavior findings that need runtime proof, suggest an AddressSanitizer, UndefinedBehaviorSanitizer or ThreadSanitizer run instead of asserting.

## Risk signals

- Raw `new` / `delete`; `reinterpret_cast`; C-style casts.
- Disabled warnings; `TODO` near ownership or lifetime code.
- C string functions (`strcpy`, `sprintf`, `gets`).

## Memory safety and resources

- Owning raw pointers: `std::unique_ptr` for sole ownership, `std::shared_ptr` only for real sharing (R.3, R.11, R.20, R.21); `make_unique` / `make_shared` (R.22).
- Use-after-free, dangling references, iterators invalidated by container mutation.
- Variables read before initialization (ES.20).
- Resources not tied to object lifetime: RAII (R.1, E.6).
- Rule of Zero, or all five special members when any is defined (C.20, C.21).
- Base classes with virtual functions: destructor public virtual or protected non-virtual (C.35).
- Exceptions thrown from destructors, deallocation or swap (E.16).
- Unchecked `std::ifstream` / `std::ofstream` open failures.

## Security

- Raw array indexing without bounds checks; hardcoded buffer sizes instead of `sizeof` or `std::array`.
- `reinterpret_cast` on external data (type confusion).
- User data as a format string; `system()` / `popen()` with user input.
- Unchecked arithmetic on untrusted sizes (overflow).
- `std::string` passed to C APIs without `.c_str()` guarantees.

## Concurrency

- Data races on shared containers or `shared_ptr` instances written from several threads (CP.2, CP.3).
- Manual `lock()` / `unlock()` instead of `std::lock_guard` / `std::scoped_lock` (CP.20); several mutexes without `std::scoped_lock` (CP.21); unnamed guards that unlock immediately (CP.44).
- Calling unknown code while holding a lock (CP.22); waiting on a condition variable without a predicate (CP.42).
- Detached threads with no lifetime coordination; `volatile` used for synchronization (CP.8).
- Locking the same non-recursive mutex twice in one thread.

## Errors

- `catch (...)` that swallows without logging or rethrowing.
- `noexcept` on functions that can throw (terminates).
- Exceptions thrown by pointer or caught by value: throw by value, catch by reference (E.15); purpose-built exception types (E.14).
- Dynamic exception specifications (`throw(...)`), removed in C++17.

## Types and idioms

- `enum class` over plain `enum` (Enum.3); `nullptr` over `0` / `NULL` (ES.47); no narrowing conversions (ES.46).
- Single-argument constructors `explicit` (C.46).
- `const` by default for variables and member functions (Con.1, Con.2).
- `std::optional` over sentinel values; `std::variant` over tagged unions; `std::string_view` for read-only string parameters.
- Unconstrained templates where concepts express the requirement (T.10).
- `using namespace std;` in a header (SF.7); headers without include guards or not self-contained (SF.8, SF.11).

## Performance

- Non-trivial types passed by value where `const&` works; missing `std::move` for sink parameters and returned locals that are not eligible for copy elision.
- `push_back` in loops without `reserve` when the size is known.
- `std::endl` in loops (flushes each time): `'\n'`.
- `std::map` where `std::unordered_map` fits the access pattern.
- Optimizations without measurements (Per.1, Per.6).
