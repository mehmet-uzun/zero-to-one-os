# Python resource management

Every resource that needs releasing (connection, file, socket, lock, temporary file, transaction) is held by a context manager, so it is released on success, on error and on cancellation.

## Patterns

**Generator-based, for simple cases:**

```python
from contextlib import contextmanager, asynccontextmanager

@contextmanager
def managed(path: str):
    handle = open_resource(path)
    try:
        yield handle
    finally:
        handle.close()
```

**Class-based, when the object is also usable without `with`:**

```python
from types import TracebackType


class Connection:
    def __init__(self, dsn: str) -> None:
        self._dsn = dsn
        self._conn = None

    def open(self) -> None:
        self._conn = driver.connect(self._dsn)

    def close(self) -> None:
        if self._conn is not None:
            self._conn.close()
            self._conn = None

    def __enter__(self) -> "Connection":
        self.open()
        return self

    def __exit__(self, exc_type: type[BaseException] | None,
                 exc: BaseException | None, tb: TracebackType | None) -> None:
        self.close()          # returning None propagates any exception
```

**Async:** `__aenter__` / `__aexit__` or `@asynccontextmanager`. For transactions, use the driver's own API (`async with conn.transaction():` in asyncpg, `async with session.begin():` in SQLAlchemy) instead of sending `BEGIN` and `COMMIT` by hand.

**A dynamic number of resources:** `contextlib.ExitStack` / `AsyncExitStack`.

```python
from contextlib import ExitStack

with ExitStack() as stack:
    files = [stack.enter_context(open(p, encoding="utf-8")) for p in paths]
    ...   # all closed here, even if opening the third one failed
```

## Rules

1. `__exit__` cleans up unconditionally and returns a falsy value unless suppression is intended.
2. Suppress only a specific, documented exception, for example a client disconnecting during a streamed response:

   ```python
   def __exit__(self, exc_type, exc, tb) -> bool:
       self._stream.close()
       return exc_type is BrokenPipeError
   ```

3. Best-effort cleanup of secondary resources (temporary files) may swallow `OSError`, but the primary error must still propagate.
4. Never return an open handle from a function that created it inside `with`; return the data or make the caller own the context.
5. Test the failure path: raise inside the block and assert the resource was released.

## Streaming

- Accumulate chunks in a list and `"".join()` once; `+=` on strings is quadratic.
- When a stream must expose both the new chunk and the text so far, keep a small accumulator object (`chunks: list[str]`, `content` property, `finalize()` that refuses further chunks).
- Measure time to first byte and total time for streamed responses; users feel the first, capacity planning needs the second.

```python
def stream_with_metrics(chunks):
    start = time.perf_counter()
    first = None
    count = 0
    for chunk in chunks:
        if first is None:
            first = time.perf_counter() - start
        count += 1
        yield chunk
    logger.info("stream_done", ttfb_ms=round((first or 0) * 1000, 2),
                total_ms=round((time.perf_counter() - start) * 1000, 2), chunks=count)
```
