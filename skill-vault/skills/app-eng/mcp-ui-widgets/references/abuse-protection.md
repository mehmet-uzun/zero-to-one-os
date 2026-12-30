# Abuse protection for authless hosted servers (optional)

An authless streamable-HTTP server is reachable by anything on the internet. Three resources need protection: your compute, any upstream API quota your tools consume, and egress bandwidth for large `callServerTool` payloads.

## You do not get a per-user identity

In authless mode there is no token, and stateless transport gives no session id. Web-chat hosts usually proxy tool calls through a vendor egress, so every web user arrives from the same small set of IP ranges (the vendor publishes them; look them up and keep them in configuration, not in code). Desktop and coding-agent hosts connect directly from the user's machine, so those do have distinct per-user IPs.

Per-IP limiting therefore works for direct-connect clients; for a proxied host you can only limit the aggregate pool. If true per-user limits matter, that is the trigger to add OAuth.

## Tiered token bucket (per-replica backstop)

```ts
const SHARED_POOL_CIDRS = (process.env.SHARED_POOL_CIDRS ?? "").split(",").filter(Boolean);
const TIERS = {
  shared: { capacity: 600, refillPerSec: 100 }, // proxied hosts, one shared pool
  other:  { capacity: 30,  refillPerSec: 2   }, // per direct IP
};
```
Match `req.ip` against the CIDRs, pick a bucket (`"shared"` or `"ip:<addr>"`), return 429 with `Retry-After` on exhaustion. This is a per-replica backstop; cross-replica enforcement belongs at the edge (CDN or cloud WAF), which keeps containers stateless.

## `trust proxy` must match your topology

`req.ip` honors `X-Forwarded-For` only if `app.set('trust proxy', N)` is set. `true` trusts every hop, which lets a direct client send a forged `X-Forwarded-For` and claim the shared tier. Set it to the exact number of trusted hops (for example `1` behind one load balancer, `2` behind a CDN then a load balancer) and never `true` in production.

## Hard allowlisting is a product decision

Blocking everything outside the proxied host's ranges locks out every direct-connect host. Use the ranges to tier rate limits, not to gate access, unless supporting only that host is an explicit goal.

## Cache upstream responses

For tools that wrap a third-party API, an in-process LRU keyed on the normalized query (TTL of hours, no secrets in the key) is the primary cost control: repeat queries become free and absorb thundering herds. Rate limits are the safety net, not the first line.
