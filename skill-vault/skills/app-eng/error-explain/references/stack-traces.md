# Reading stack traces

A stack trace is the call sequence that led to an error. Find three things in every trace: the **error type and message**, the **origin frame** (where it was thrown), and the **first application frame** (the first frame in the project's own code, as opposed to the runtime, framework or a library).

## The first-application-frame rule

Library and framework frames are where the error surfaced, rarely where the bug is. The bug is almost always at the boundary: the application frame that passed bad input into the library, or that called it in the wrong state.

```text
NullPointerException
  at java.util.HashMap.hash(HashMap.java:339)          <- runtime
  at java.util.HashMap.get(HashMap.java:556)           <- runtime
  at com.acme.service.UserService.findUser(UserService.java:45)   <- first application frame: look here
```

Then read **up the call chain** from that frame (who called it, with what value) to find where the bad value was created.

## Direction by language

| Language | Error line | Read order | Root cause in a chain |
|---|---|---|---|
| JavaScript / TypeScript | first line | top frame = where thrown, bottom = entry point | `cause` property; async frames after `at async` |
| Python | **last** line | top = entry point, bottom = where raised (opposite of JS) | first traceback in "During handling of the above exception..."; `raise ... from e` shows "The above exception was the direct cause" |
| Java / Kotlin / JVM | first line | top = where thrown | the **last** `Caused by:`; `... N more` means frames shared with the enclosing trace |
| Go | `panic:` line | top goroutine block = the one that panicked (`[running]`) | other goroutines show their state (`[chan receive]`, `[IO wait]`), useful for deadlocks |
| Rust | `thread 'main' panicked at` | frames after `rust_begin_unwind` / `core::panicking` are yours | run with `RUST_BACKTRACE=1` (or `full`) to get frames |
| .NET | first line | top = where thrown | `---> ` inner exception; the innermost is the origin |

## Format notes

**JavaScript / Node**
```text
TypeError: Cannot read properties of undefined (reading 'name')
    at getUser (/app/src/services/user.js:45:23)       <- application code, file:line:column
    at async handler (/app/src/routes/api.js:12:18)    <- async caller
    at Layer.handle (/app/node_modules/express/lib/router/layer.js:95:5)   <- framework
```
- `Object.<anonymous>` and bare `at /path:line:col` are anonymous functions; naming functions improves traces.
- Minified frames (`at e (bundle.js:1:12345)`) need source maps or an unminified build before they mean anything.
- Longer traces: `node --stack-trace-limit=100`; warnings with stacks: `node --trace-warnings`.

**Python**
```text
Traceback (most recent call last):
  File "/app/main.py", line 10, in <module>
    result = process_data(data)
  File "/app/transformer.py", line 15, in <listcomp>
    return [parse(item) for item in items]
KeyError: 'name'
```
- Each frame shows the source line; `<listcomp>` / `<genexpr>` means the failing item is inside a comprehension.
- Hard crashes without a traceback: `python -X faulthandler script.py`.

**Go**
```text
panic: runtime error: index out of range [5] with length 3
goroutine 1 [running]:
main.processItems(0xc0000a4000, 0x3, 0x3)
    /app/main.go:25 +0x5e
```
- Arguments are raw words (pointers, lengths, capacities); `+0x5e` is the program-counter offset, not a line.

**Java** lambdas appear as `lambda$main$0` (a lambda defined in `main`).

## Common trace shapes

| Shape | Meaning |
|---|---|
| The same frame repeated hundreds of times, `Maximum call stack size exceeded` / `RecursionError` / `StackOverflowError` | Infinite recursion: look for the missing or unreachable base case |
| Trace ends at the entry point with almost no frames | Error created but rethrown or wrapped, stack trimmed by a handler, or async context lost |
| Timeout exception inside an HTTP client frame, called from your client wrapper | The external call is slow or unreachable; the network method applies |
| `ConcurrentModificationException`, `concurrent map writes`, `RuntimeError: dictionary changed size during iteration` | A collection modified while iterated, often from another thread |
| Error only in minified frames | Get source maps or reproduce with a development build first |

## Line numbers versus the running version

A line number points into the version that was **running**, which may not be the version checked out. Before reading the code at that line:

```bash
git log -1 --format='%H %cd' <deployed-tag-or-sha>      # which commit was deployed
git show <deployed-sha>:path/to/file.ext | sed -n '40,50p'   # the code as it ran
git blame -L 40,50 <deployed-sha> -- path/to/file.ext   # who changed those lines, in which commit
git log -L 40,50:path/to/file.ext                        # history of that range
```

A recently changed line at the first application frame is the strongest lead; mention the commit in the explanation.

## Async and wrapped errors

- Async errors lose context across `await`, callbacks, promises and thread pools. Follow `cause`, `Caused by`, `__cause__` / `__context__`, inner exceptions, or the "previous error" chain to the original.
- A wrapper that rethrows a generic error ("Processing failed") is not the cause; find the innermost one.
- Error tracking services group events by a fingerprint of the stack; if a report includes several events with the same fingerprint, they are one problem.
