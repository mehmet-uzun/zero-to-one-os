# Rate limiting and quotas

## Rules

- Counters live in a shared store (in-memory key-value store, database, gateway or the platform's native limiter). Per-process in-memory counters are not acceptable for production APIs: they reset on deploy, split across replicas and fail open in serverless or multi-instance environments.
- Coarse floods (per IP, per route) can be stopped at the gateway; identity-aware limits (per user, API key, tenant, plan) belong in the application, where the principal is known.
- Every limited response is `429 Too Many Requests` with `Retry-After`; the error body uses the API's error format with code `RATE_LIMITED`.
- Authentication endpoints get their own stricter limiter that counts failed attempts only (see the access-control method).

## Keys

| Subject | Key | Notes |
|---|---|---|
| API key or user | `rl:{route_group}:u:{user_id}` | Primary key for authenticated traffic |
| Tenant | `rl:{route_group}:t:{tenant_id}` | Stops one tenant from exhausting shared capacity; tie the limit to the plan |
| Client IP | `rl:{route_group}:ip:{ip}` | Anonymous traffic only; IPv6: limit by /64 prefix |

Client IP must come from the connection itself, or from a forwarded header only when all of these hold: the app sits behind a reverse proxy you control, the framework's forwarded-header handling is enabled with that proxy listed as trusted, and the proxy overwrites (does not append to) the forwarded header. Never read `X-Forwarded-For` directly; clients can set it to anything.

## Algorithms

| Algorithm | Behavior | Cost | Use |
|---|---|---|---|
| Fixed window | Counter per window; allows bursts of up to 2x at window edges | 1 key per subject per window | Low-traffic endpoints, daily quotas |
| Sliding window log | Exact count over the last N seconds | One entry per request | Accurate per-user throttling at moderate volume |
| Sliding window counter | Weighted mix of current and previous window | 2 counters | High volume, small error acceptable |
| Token bucket | Steady refill rate with a burst allowance | 2 fields per subject | APIs that should allow short bursts |

### Fixed window

```python
import time

def check_fixed_window(kv, subject: str, limit: int = 100, window_s: int = 60) -> tuple[bool, int]:
    now = int(time.time())
    key = f"rl:{subject}:{now // window_s}"
    pipe = kv.pipeline(transaction=True)      # INCR and EXPIRE applied atomically
    pipe.incr(key)
    pipe.expire(key, window_s)
    count, _ = pipe.execute()
    retry_after = window_s - now % window_s
    return count <= limit, retry_after
```

### Sliding window log (atomic script)

```lua
-- sliding_window.lua   KEYS[1] = limiter key   ARGV = now_ms, window_ms, limit
local key    = KEYS[1]
local now    = tonumber(ARGV[1])
local window = tonumber(ARGV[2])
local limit  = tonumber(ARGV[3])

redis.call('ZREMRANGEBYSCORE', key, 0, now - window)
local count = redis.call('ZCARD', key)
if count < limit then
  -- sequence counter keeps members unique when several requests share one millisecond
  local seq = redis.call('INCR', key .. ':seq')
  redis.call('PEXPIRE', key .. ':seq', window)
  redis.call('ZADD', key, now, now .. '-' .. seq)
  redis.call('PEXPIRE', key, window)
  return {1, 0}
end
local oldest = redis.call('ZRANGE', key, 0, 0, 'WITHSCORES')
if oldest[2] == nil then return {0, window} end       -- limit 0: nothing to wait for but the window
return {0, tonumber(oldest[2]) + window - now}       -- allowed flag, retry-after in ms
```

```python
import math, time
from pathlib import Path

sliding_window = kv.register_script(Path("sliding_window.lua").read_text())

def check_sliding(subject: str, limit: int = 100, window_ms: int = 60_000) -> tuple[bool, int]:
    key = "{rl:" + subject + "}"              # braces keep key and key:seq on one shard in clustered stores
    allowed, retry_ms = sliding_window(keys=[key], args=[int(time.time() * 1000), window_ms, limit])
    return bool(allowed), math.ceil(int(retry_ms) / 1000)
```

Pass timestamps from one time source; clock skew between app servers shifts windows. The script runs atomically, so concurrent requests cannot both take the last slot.

### Token bucket

```text
tokens = min(capacity, tokens + (now - last_refill) * refill_per_second)
if tokens >= 1: tokens -= 1; allow
else: deny, retry_after = (1 - tokens) / refill_per_second
store tokens and last_refill atomically (script or row lock)
```

## Response headers

```http
HTTP/1.1 429 Too Many Requests
Retry-After: 17
RateLimit-Policy: "default";q=100;w=60
RateLimit: "default";r=0;t=17
Content-Type: application/json

{"error": {"code": "RATE_LIMITED", "message": "Too many requests. Please wait a moment and try again."}}
```

The `RateLimit` and `RateLimit-Policy` fields follow the IETF HTTPAPI rate-limit headers draft; older clients may expect `RateLimit-Limit`, `RateLimit-Remaining`, `RateLimit-Reset`. Check which form your clients parse; `Retry-After` is always understood.

## When the store is down

| Traffic | Policy |
|---|---|
| Authentication, password reset, expensive or paid operations | Fail closed (429 or 503), alert |
| General API | Fail open with an alert and a conservative per-instance emergency cap |

Decide explicitly and test it; an exception from the limiter must not become a 500 for every request.

## Testing

- Freeze or inject the clock; assert request `limit` passes and `limit + 1` gets 429 with the right `Retry-After`.
- Run two app instances against the same store and split requests between them; the combined count must be enforced.
- Same-millisecond burst: fire `limit + 5` concurrent requests; exactly `limit` succeed.
- Spoofed `X-Forwarded-For` from a non-trusted source does not change the limiter key.
