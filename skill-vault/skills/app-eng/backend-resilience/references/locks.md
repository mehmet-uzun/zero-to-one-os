# Distributed locks

## First, avoid the lock

| Need | Prefer |
|---|---|
| Prevent duplicate rows | Unique constraint, insert and map the conflict |
| One state transition wins | Conditional update: `UPDATE ... SET status = 'paid' WHERE id = $1 AND status = 'pending'` |
| Serialize work on one row | `SELECT ... FOR UPDATE` inside the transaction |
| Workers sharing a table queue | `SELECT ... FOR UPDATE SKIP LOCKED LIMIT n` |
| Exclusive section tied to a database transaction | Transaction-scoped advisory lock (`SELECT pg_try_advisory_xact_lock(hashtext($1))`) |
| Only one scheduler instance | Leader election from the platform, or one advisory lock held by the scheduler |

Database mechanisms release automatically with the transaction or connection and share its consistency guarantees.

## Efficiency lock or correctness lock

- **Efficiency**: avoid doing the same expensive work twice (cache refill, report generation). An occasional double execution is harmless. A single-node key-value lock is fine.
- **Correctness**: two holders would corrupt data (balances, inventory). A key-value lock alone is not enough: a paused process (GC, network partition) can resume after its lock expired and another worker took over. Add fencing tokens checked by the resource, or move the guarantee into the database.

## Key-value lock

```python
import uuid

def acquire_lock(kv, name: str, ttl_ms: int = 5000) -> str | None:
    token = uuid.uuid4().hex
    ok = kv.set(name, token, nx=True, px=ttl_ms)          # set only if absent, with expiry
    return token if ok else None

RELEASE = """
if redis.call('get', KEYS[1]) == ARGV[1] then
  return redis.call('del', KEYS[1])
end
return 0
"""

EXTEND = """
if redis.call('get', KEYS[1]) == ARGV[1] then
  return redis.call('pexpire', KEYS[1], ARGV[2])
end
return 0
"""

def release_lock(kv, name: str, token: str) -> bool:
    return bool(kv.eval(RELEASE, 1, name, token))          # compare-and-delete, atomic

def extend_lock(kv, name: str, token: str, ttl_ms: int) -> bool:
    return bool(kv.eval(EXTEND, 1, name, token, ttl_ms))

# usage
token = acquire_lock(kv, "lock:order:payment:123", ttl_ms=30_000)
if token is None:
    raise ConflictError("payment for order 123 is already being processed")
try:
    process_payment()
finally:
    release_lock(kv, "lock:order:payment:123", token)
```

Rules:

- Random token per acquisition; release and extend only if the stored token matches. A plain `DEL` can delete another worker's lock after yours expired.
- TTL longer than the p99 duration of the work plus margin, or a heartbeat that extends the lock while work continues (stop working if an extension fails).
- Always release in `finally`; the TTL is the safety net for crashes, not the normal release path.
- Do not retry acquisition in a tight loop; use jittered backoff with a deadline, or fail fast with a conflict error.
- Locks live in a store instance with eviction disabled.

## Fencing tokens

```text
acquire: token_number = INCR lock:{resource}:fence      (monotonic)
write:   resource accepts the write only if token_number > last_seen_token_number,
         e.g. UPDATE accounts SET balance = $2, fence = $3 WHERE id = $1 AND fence < $3
```

A stale holder with an older number is rejected even if it believes it still holds the lock.

## Multi-node locks

Majority-quorum locks over several independent key-value nodes reduce the single-node failure risk but still depend on timing assumptions. For correctness-critical mutual exclusion, prefer a consensus-backed coordination service or database transactions, plus fencing.

## Testing

- Second `acquire` fails while the first holder has the lock; succeeds after release or TTL expiry.
- `release` with a wrong token returns false and the lock remains.
- Work longer than the TTL without extension: the test shows a second holder can enter, which proves why extension or fencing is needed.
- Fencing: a write with an older fence number changes no rows.
