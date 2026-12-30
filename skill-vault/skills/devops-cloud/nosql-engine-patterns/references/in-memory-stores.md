# In-memory stores (Redis-style)

Individual commands are atomic on one instance; multi-step workflows need scripts or transactions. Persistence is optional (snapshot or append-only log). Clients talk over TCP and need connection pools.

## Data structure choice
| Use case | Structure | Example key |
|---|---|---|
| Simple cache | String | `product:123` |
| Session or object with fields | Hash | `session:abc` |
| Leaderboard, ranked or time-ordered | Sorted set | `scores:weekly` |
| Unique members | Set | `visitors:2025-01-01` |
| Recent-items feed | List (capped) | `feed:user:456` |
| Durable queue with consumer groups, replay | Stream (capped) | `events:orders` |
| Counter, fixed-window limiter | String with atomic increment | `ratelimit:user:123` |
| Approximate unique count at low memory | HyperLogLog | `hll:pageviews` |

Prefer streams over publish/subscribe when you need delivery guarantees, consumer groups or replay; publish/subscribe is fire-and-forget.

## Key naming
- `namespace:resource:id[:field]` (`myapp:session:abc123`); time-bound keys carry the period (`stats:pageviews:2025-01-01`).
- Keep keys short and consistent; never build keys from unbounded user input without a length limit.
- In cluster mode, keys used together in one script or transaction share a hash tag (`{user:42}:cart`, `{user:42}:session`).

## TTL
Always set a TTL on cache-like keys; keys without one accumulate until memory pressure.

| Data | Suggested TTL |
|---|---|
| User session | 24 h |
| API response cache | 5 to 15 min |
| Rate-limit window | equal to the window |
| Short-lived token | 5 to 10 min |
| Leaderboard | 1 to 24 h |
| Static reference data | 1 h to 1 week |

Add jitter to TTLs of keys created in bulk so they do not expire together.

## Eviction policy (`maxmemory-policy`)
| Policy | Behavior | Best for |
|---|---|---|
| `noeviction` | Writes fail when full | Queues, primary data |
| `allkeys-lru` | Evict least recently used | General cache |
| `volatile-lru` | LRU among keys with TTL | Mixed cache plus persistent keys |
| `allkeys-lfu` | Evict least frequently used | Skewed access |
| `volatile-ttl` | Evict soonest to expire | Prefer keeping long-lived keys |

## Operations
- Replace `KEYS *` with an incremental `SCAN` cursor; never run blocking full-keyspace commands in production.
- Cap lists and streams (`LTRIM`, `XADD ... MAXLEN`).
- Values over about 100 KB: store a reference and fetch from object storage.
- Separate instances or databases for cache and queue so eviction settings do not conflict.
- Connection pool sized to the workload with connect and socket timeouts (a couple of seconds).
- High availability: replica with automatic failover; sharding via cluster mode.

## Service-level patterns
Cache-aside, write-through, tag-based invalidation, stampede control, distributed locks and sliding-window limiters are service behavior: use `backend-resilience`. Store-side requirements for them: atomic scripts for check-and-set, TTL on lock keys, unique tokens so only the owner releases.

## Verification
Check `INFO memory` stays flat during a soak test, the eviction counter matches the policy intent, no key family lacks a TTL (sample with `SCAN` and `TTL`), and slow log shows no O(N) commands.
