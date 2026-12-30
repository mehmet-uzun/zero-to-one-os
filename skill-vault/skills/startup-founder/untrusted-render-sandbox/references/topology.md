# Topology and defaults

## Network layout

```
caller (app)  --- internal network (no gateway) ---  render worker
   |                                                     |
   +-- default network (internet, provider APIs)         +-- lockdown: loopback + ESTABLISHED only
```

Compose-style sketch (generic names):

```yaml
services:
  app:
    networks: [default, render]
  render-worker:
    build: ./render-worker
    expose: ["9000"]
    cap_add: [NET_ADMIN]     # only for the entrypoint egress lockdown
    mem_limit: 8g
    shm_size: 2gb            # headless Chromium needs more than the 64 MiB default
    networks: [render]
networks:
  default: {}
  render:
    internal: true           # no host or internet route
```

Opt the worker in with a profile or flag so deployments that do not need rendering carry no heavy image and no extra capability. When the worker is absent the caller should degrade (for example hand back the project archive) and its capability check should probe the worker's health, not just a configured URL.

## Entrypoint pattern (POSIX sh)

```sh
set -eu
if [ "${EGRESS_LOCKDOWN:-true}" = "true" ]; then
  [ "$(id -u)" = "0" ] || { echo "FATAL: need root + NET_ADMIN" >&2; exit 1; }
  command -v iptables >/dev/null || { echo "FATAL: iptables missing" >&2; exit 1; }
  iptables -A OUTPUT -o lo -j ACCEPT && \
  iptables -A OUTPUT -m state --state ESTABLISHED,RELATED -j ACCEPT && \
  iptables -P OUTPUT DROP || { echo "FATAL: lockdown failed" >&2; exit 1; }
  # IPv6 best effort, still default-drop when the stack exists
  command -v ip6tables >/dev/null && {
    ip6tables -A OUTPUT -o lo -j ACCEPT 2>/dev/null || true
    ip6tables -A OUTPUT -m state --state ESTABLISHED,RELATED -j ACCEPT 2>/dev/null || true
    ip6tables -P OUTPUT DROP 2>/dev/null || true
  }
else
  echo "WARNING: egress lockdown disabled" >&2
fi
exec setpriv --reuid=render --regid=render --init-groups <render command>
```

## Default limits (starting point, tune per host)

| Limit | Start with |
|---|---|
| Compressed upload | 300 MB, enforced on real bytes before buffering |
| Archive entries | 5000 |
| Single entry expanded | 200 MB |
| Total expanded | 512 MB |
| Compression ratio per entry | 200 |
| Concurrent renders / extractions | 1 each, rest queue FIFO |
| Queue cap | 20 jobs, then 429 `queue_full` |
| Job deadline | 45 min wall clock, overrun marked failed |
| Synchronous preview deadline | 20 s including parsing and browser cleanup |
| Preview JSON body | 32 MiB, checked on declared length and streamed bytes |
| Finished job TTL | 30 min |

## Residual risk checklist

- Top-level navigation (`location`, meta refresh, `window.open`) cannot be blocked by CSP. Network lockdown is the control.
- Declarative subresources in framed SVG or XHTML survive sanitizing. Network lockdown is the control.
- Opt-out of the lockdown on a routable network means a page can fetch any reachable address and show the result in the output file.
