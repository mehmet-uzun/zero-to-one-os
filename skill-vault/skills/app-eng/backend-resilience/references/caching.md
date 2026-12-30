# Caching and invalidation

## Choose the pattern

| Pattern | How | Use when | Watch out |
|---|---|---|---|
| Cache-aside (default) | Read cache; on miss load from source and set with TTL | Read-heavy, slight staleness tolerated | Stampede on hot keys; invalidation race |
| Write-through | Write source, then write the new value to cache | Read-after-write consistency needed | Write path slower; failed cache write must not fail the request |
| Stale-while-revalidate | Serve stale within a grace period, refresh in background | Latency matters more than freshness | Refresh must be single-flight |
| Two-level (L1 in-process + L2 shared) | Check L1, then L2, then source | Very hot keys, many replicas | L1 is per replica; invalidation reaches only the local L1 |
| Content-hash | Key is a hash of the input content | Expensive derived results (parsing, extraction, rendering) | Include processor version and parameters in the key |
| Write-behind | Write cache, flush to source later | Rarely; only when losing recent writes is acceptable | Data loss on crash |

## Keys

- Format: `{app}:v{schema}:t:{tenant}:{entity}:{id}`, for example `acme:v3:t:9f1c:product:123`. Bump `v` when the cached shape changes; old keys age out by TTL.
- Anything user- or tenant-specific carries the user or tenant in the key. A shared key for per-user data is a data leak.
- Keys for query results include every parameter that changes the result (filters, page, sort, locale, permissions scope).

## TTLs

Every key has a TTL; keys without one accumulate until memory runs out.

| Data | Suggested TTL |
|---|---|
| API response or query result | 5 to 15 min |
| Session | 24 h (idle timeout handled separately) |
| Short-lived tokens, one-time codes | 5 to 10 min |
| Rate-limit window | Same as the window |
| Reference data (countries, plans) | 1 h to 1 week |
| Negative results ("not found") | Short, 30 to 60 s, or not at all |

Add a small random jitter (plus or minus 10 percent) to TTLs of keys created together so they do not expire together.

## Cache-aside

```python
import json

def get_product(kv, db, tenant_id: str, product_id: str) -> dict | None:
    key = f"acme:v3:t:{tenant_id}:product:{product_id}"
    cached = kv.get(key)
    if cached is not None:
        return json.loads(cached)
    product = db.fetch_product(tenant_id, product_id)          # tenant-scoped query
    if product is not None:
        kv.set(key, json.dumps(product), ex=600)
    return product

def update_product(kv, db, tenant_id: str, product_id: str, data: dict) -> None:
    with db.transaction():
        db.update_product(tenant_id, product_id, data)
    kv.delete(f"acme:v3:t:{tenant_id}:product:{product_id}")  # after commit, never before
```

A cache failure on read degrades to a source read (log and count it); it must not fail the request.

### The invalidation race

Reader misses and loads the old row; writer commits and deletes the key; reader then sets the old value. Mitigations, from cheapest:

1. Short TTL bounds the staleness.
2. Delete after commit, and delete again after a short delay (for example 1 s) from a background task.
3. Versioned values: store `{version, data}` and only set if the version is newer (atomic script), or put the row version in the key.

## Tag-based invalidation

```python
def cache_with_tag(kv, key: str, tag: str, value: str, ttl: int = 3600) -> None:
    pipe = kv.pipeline(transaction=True)
    pipe.set(key, value, ex=ttl)
    pipe.sadd(tag, key)
    pipe.expire(tag, ttl)
    pipe.execute()

def invalidate_tag(kv, tag: str) -> None:
    keys = kv.smembers(tag)
    if keys:
        kv.delete(*keys)
    kv.delete(tag)
```

Use tags such as `tag:t:{tenant}:category:{id}` to drop all entries derived from one parent. To find keys by pattern, iterate with a cursor (`SCAN` with `MATCH`), never the blocking full listing (`KEYS *`).

## Stampede control

When a hot key expires, every concurrent request misses and hits the source.

| Technique | How |
|---|---|
| Single-flight | Only the caller holding a short lock (see locks.md) recomputes; others wait briefly and re-read, or serve stale |
| Early probabilistic refresh | Refresh before expiry with probability rising as expiry approaches |
| Stale-while-revalidate | Keep serving the stale value while one background refresh runs |

Single-flight across processes:

```python
import json, time

def get_with_single_flight(kv, key: str, load, ttl: int = 300, lock_ttl_ms: int = 5000):
    cached = kv.get(key)
    if cached is not None:
        return json.loads(cached)
    token = acquire_lock(kv, f"lock:{key}", lock_ttl_ms)          # locks.md
    if token is None:
        time.sleep(0.05)
        cached = kv.get(key)
        return json.loads(cached) if cached is not None else load()   # still missing: load without caching
    try:
        cached = kv.get(key)                                       # re-check after acquiring
        if cached is not None:
            return json.loads(cached)
        value = load()
        kv.set(key, json.dumps(value), ex=ttl)
        return value
    finally:
        release_lock(kv, f"lock:{key}", token)
```

An in-process lock only protects one replica; with many replicas use the shared lock.

## Two-level cache

- L1 (in-process) TTL short, about 30 to 60 s, because deleting a key on one replica does not clear the other replicas' L1.
- L2 (shared) TTL longer.
- Read: L1, then L2 (populate L1 on hit), then source (populate both).
- Invalidate: delete L2 and the local L1; optionally broadcast an invalidation message so other replicas drop their L1 entry.

## Stale-while-revalidate

```text
entry = { value, created_at }
age = now - created_at
if age < fresh_for:                    return value
if age < stale_for:                    trigger_refresh_single_flight(key); return value
otherwise (or miss):                   value = load(); set(key, {value, now}); return value
```

The background refresh must not use the request's cancellation token, must be single-flight per key, and must log its own failures.

## Content-hash caching for derived results

- Key: `sha256(content)` plus processor version plus a hash of the processing parameters. Hash large inputs in chunks (64 KB) instead of loading them whole.
- Moving or renaming the input is a hit; changing its content is an automatic miss; no index file needed.
- A corrupt or unreadable entry is a miss, never a crash.
- Keep the processing function pure; caching lives in a service-layer wrapper (`process_with_cache`) with a switch to disable it.
- Not for results that depend on time or external state.

## Client-side HTTP conditional requests

When calling an HTTP API (GET requests) that returns validators:

- Store the response body with its `ETag` (and `Last-Modified`); on the next request send `If-None-Match` (and `If-Modified-Since`) when a cached validator is held.
- Obey response `Cache-Control` (`no-store`, `no-cache`, `max-age`, `stale-while-revalidate`) when deciding whether to reuse an entry without a request.
- Handle `304 Not Modified` in the service layer: return the cached body, refresh its freshness lifetime, and never treat 304 as an error or an empty response.
- Never send validators for non-GET or user-specific requests unless the cache key includes the identity and tenant.

## Eviction policy

| Policy | Behavior | Use for |
|---|---|---|
| No eviction (error when full) | Writes fail at the memory limit | Queues, locks, rate limits (data that must not vanish) |
| LRU over all keys | Evict least recently used | Pure cache |
| LRU over keys with TTL | Evict only expiring keys | Mixed cache and persistent data |
| LFU over all keys | Evict least frequently used | Skewed access |

Run caches and must-not-lose data (queues, locks) in separate instances or databases so eviction of one cannot drop the other.

## Anti-patterns

| Anti-pattern | Fix |
|---|---|
| Keys without TTL | Always set a TTL |
| Blocking full key listing in production | Cursor-based scan |
| Values over about 100 KB | Store a reference; keep the blob in object storage |
| One instance for cache, queue and locks | Separate instances or databases |
| No stampede protection on hot keys | Single-flight, early refresh or SWR |
| Caching before or inside the write transaction | Invalidate after commit |
| Caching authorization decisions under shared keys | Include principal and tenant in the key, keep TTL short |
| Unbounded connection use | Size the client pool; set connect and socket timeouts (about 2 s) |
