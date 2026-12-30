# Condition-based waiting

Timing bugs often hide behind arbitrary delays (`sleep`, `setTimeout`, `time.sleep`) that guess how long something takes. They pass on a fast machine and fail under load or in CI. When the root cause of a bug or a repro harness is a guessed delay, replace it with waiting for the actual condition.

Scope: product code, repro harnesses and the regression test you write in Phase 5. A test suite that is flaky for harness reasons (ports, global state, order, isolation) belongs to the `test-reliability` method.

## Decision

- The code sleeps or uses a fixed timeout before checking something?
  - It is testing timing behavior itself (debounce, throttle, tick interval): keep the delay, document why.
  - Otherwise: wait for the condition.

## Core pattern

```typescript
// Before: guessing at timing
await new Promise(r => setTimeout(r, 50));
expect(getResult()).toBeDefined();

// After: waiting for the condition
await waitFor(() => getResult() !== undefined, 'result to be set');
expect(getResult()).toBeDefined();
```

| Scenario | Pattern |
|---|---|
| Wait for an event | `waitFor(() => events.find(e => e.type === 'DONE'), 'DONE event')` |
| Wait for a state | `waitFor(() => machine.state === 'ready', 'ready state')` |
| Wait for a count | `waitFor(() => items.length >= 5, '5 items')` |
| Wait for a file | `waitFor(() => fs.existsSync(path), 'output file')` |
| Compound condition | `waitFor(() => obj.ready && obj.value > 10, 'ready with value > 10')` |

## Implementation

```typescript
async function waitFor<T>(
  condition: () => T | undefined | null | false,
  description: string,
  timeoutMs = 5000,
): Promise<T> {
  const start = Date.now();
  while (true) {
    const result = condition();          // read fresh state on every poll
    if (result) return result;
    if (Date.now() - start > timeoutMs) {
      throw new Error(`Timeout waiting for ${description} after ${timeoutMs}ms`);
    }
    await new Promise(r => setTimeout(r, 10));
  }
}
```

```python
import time

def wait_for(condition, description, timeout_s=5.0, interval_s=0.01):
    deadline = time.monotonic() + timeout_s
    while True:
        result = condition()  # read fresh state on every poll
        if result:
            return result
        if time.monotonic() > deadline:
            raise TimeoutError(f"Timeout waiting for {description} after {timeout_s}s")
        time.sleep(interval_s)
```

Domain helpers follow the same shape: `waitForEvent(source, type)`, `waitForEventCount(source, type, n)` (report how many arrived in the timeout message), `waitForEventMatch(source, predicate, description)`.

Before and after, typical shape:

```text
before: send(); sleep(300) "hope it started"; abort(); sleep(50) "hope results arrived"; expect(results.length == 2)
after:  send(); waitForEventCount(TOOL_CALL, 2); abort(); waitForEventCount(TOOL_RESULT, 2); expect(results.length == 2)
```

## Common mistakes

- Polling too fast (every 1 ms) wastes CPU; about 10 ms is enough.
- No timeout: the loop hangs forever when the condition never holds. Always time out with a message that names the condition.
- Stale data: caching state before the loop. Call the getter inside the loop.

## When a fixed delay is correct

```typescript
await waitForEvent(manager, 'TOOL_STARTED');   // first: wait for the trigger condition
await new Promise(r => setTimeout(r, 200));    // then: 2 ticks of a known 100 ms interval
```

Requirements: wait for the triggering condition first; the delay is derived from known timing, not guessed; a comment says why.
