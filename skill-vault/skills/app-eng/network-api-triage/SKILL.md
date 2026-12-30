---
name: network-api-triage
description: "Use for connection refused, DNS or TLS errors, connect/read timeouts, HTTP 401/403/429/5xx or GraphQL errors: locate the failing network or API layer with read-only probes. connection refused, DNS, TLS, API 5xx; ağ sorunu, bağlantı kopuyor, API hatası"
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Network and API Triage

Narrow a network or API failure to one fault domain with a few bounded, read-only probes, label every piece of evidence as observed, inferred or unknown, and hand back one next safest check instead of a guess or a configuration change.

## When to use

- A request fails with `connection refused`, `ECONNRESET`, `getaddrinfo ENOTFOUND`, `NXDOMAIN`, a certificate error, or a connect or read timeout.
- An API returns an unexpected status (401, 403, 404, 409, 415, 422, 429, 5xx) or body, or a GraphQL response carries `errors` behind HTTP 200.
- "Works in curl or Postman, fails in code", or works on one network, VPN or machine and not another.
- A remote service, webhook target or remote MCP endpoint keeps disconnecting while other traffic works.
- Interactive traffic (calls, SSH, streaming) shows loss or latency and you need to know whether it is local, upstream or the service.

## When not to use

- A code bug with no network symptom: use `debug-root-cause`. To only explain an error message: `error-explain`.
- Slowness, latency or timeouts inside your own process with healthy connection setup (CPU, memory, queries, stuck jobs): `perf-investigator`.
- An MCP server that fails at startup, shows no tools or needs authentication: `mcp-troubleshooter`. Use this skill only for the network path to a remote MCP endpoint.
- Writing or upgrading a third-party client or webhook receiver: `external-api-integration`. Designing your own retries, timeouts and rate limits: `backend-resilience`.
- Running a live production outage (severity, comms, rollback): the `/incident-response` command.
- Remediation (changing DNS, VPN, firewall, proxy or service config) unless the user asks for it separately.

## Requirements

Built-in operating system tools and `curl` are enough. Optional: `dig` (dnsutils or bind-utils on Linux), `openssl`, `jq`, `mtr`. Router or switch diagnosis needs device access, see [references/network-devices.md](references/network-devices.md). No paid service.

## Ground rules

1. **Read-only during diagnosis.** Do not change interface state, restart network services, edit resolver config, flush DNS caches, toggle VPN, firewall, proxy or endpoint-security settings, or install packages. Label any state-changing command `REMEDIATION` and run it only after the user approves.
2. **Bounded probes only.** Every probe has a count or timeout (`ping -c 5`, `--max-time 15`, `dig +time=2 +tries=1`). No indefinite watches or high-volume loops.
3. **Test the real target.** Keep the exact host, port, scheme and path the failing application uses. A healthy public site proves general connectivity, not that the affected service is healthy.
4. **Safe requests.** Probe with GET or HEAD on a known read-only path. Never send POST, PUT, PATCH or DELETE just to test connectivity.
5. **Quote untrusted input.** Confirm a reported endpoint is a complete `http://` or `https://` URL and pass it as one single-quoted argument; never interpolate incident text into a shell command.
6. **No secrets in output.** Read tokens from environment variables, print `Bearer <REDACTED>`, never echo a token, cookie or API key, and strip credentials from proxy URLs before printing.

## Layer chain

Start at the layer the error names and stop as soon as one fault domain is clear. A received HTTP status proves DNS, TCP and TLS worked for that request, so a 401 starts at auth, not at ping. Walk down a layer only when the current one looks healthy but the symptom persists.

| # | Layer | Question | Discriminating probe |
|---|---|---|---|
| 1 | Local link / LAN | Is the local segment healthy? | `ping -c 5 <gateway>` vs `ping -c 5 <destination>` |
| 2 | DNS | Is the name configured and resolving the same way the app resolves it? | resolver config vs `dig +time=2 +tries=1 <host>` |
| 3 | Reachability and path | Does a TCP connection to the real port open? Where does the path change? | `nc -vz -w 3 <host> <port>`, bounded `traceroute` |
| 4 | Timeouts | Is it "cannot connect" or "connected but slow"? | `curl -w` phase timing |
| 5 | TLS | Is the certificate valid, trusted and for this host? | `openssl s_client` dates, subject, issuer |
| 6 | Auth | Are credentials present, unexpired, right scheme and environment? | status-only request, JWT claims |
| 7 | Request format | Does method, Content-Type and body match the contract? | `curl -v` request lines |
| 8 | Response parsing | Is the body what the code expects? | Content-Type before parsing |
| 9 | Semantics | Does the parsed data mean what the code assumes? | IDs, pagination, time zones |

## Steps

1. **Define the symptom.** Record the affected app or process, the exact host or URL, when it started, continuous or intermittent, who else is affected, whether unrelated destinations work, and what changed recently (deploy, network, VPN, certificate, credentials).

2. **Local link / LAN.** Read the default gateway rather than guessing it (`route -n get default` on macOS, `ip route show default` on Linux). Compare a short ping to the gateway with one to the destination. On macOS a bounded `networkQuality` run gives a general responsiveness baseline when available. No known local target means the LAN segment stays unknown.

3. **DNS: configuration separately from behavior.** Inspect resolver configuration (`scutil --dns`, `resolvectl status`), then query:
   ```bash
   dig +time=2 +tries=1 <host>                 # direct query, bypasses some system resolver paths
   dig +time=2 +tries=1 @<known-good-resolver> <host>
   dscacheutil -q host -a name <host>          # macOS system path; Linux: getent ahosts <host>
   ```
   A public resolver returning a different answer is not proof the system resolver is wrong (split DNS, VPN scopes). A successful lookup does not prove reachability.

4. **Reachability and path.** Test the actual port, then the path only if it reduces uncertainty:
   ```bash
   nc -vz -w 3 <host> <port>          # refused = host answered, nothing listening; timeout = filtered or routed away
   ping -c 5 <host>                   # ICMP may be filtered; loss here is not an outage by itself
   traceroute -n -q 1 -m 20 <host>    # where path visibility changes; silent hops prove nothing alone
   curl --resolve '<host>:443:<ip>' -sS -o /dev/null -w '%{http_code}\n' --max-time 10 'https://<host>/<safe-path>'
   ```
   `--resolve` pins one address for a single request without touching DNS config: it separates "DNS gives the wrong address" from "that address is unreachable". While resolution fails, pin only an address already observed in trustworthy evidence (an earlier good answer, the service owner); otherwise leave address-level reachability unknown. For one failing process, inspect its live connections (`nettop -n -L 3 -p <pid>`, `lsof -nP -i -a -p <pid>`, `ss -tnp`) to confirm which endpoint it really uses. Check for proxies the app inherits: `env | grep -i '_proxy=' | sed -E 's#//[^@/]*@#//<REDACTED>@#'`.

5. **Time the phases.**
   ```bash
   curl -sS -o /dev/null \
     -w 'dns=%{time_namelookup} connect=%{time_connect} tls=%{time_appconnect} ttfb=%{time_starttransfer} total=%{time_total} code=%{http_code}\n' \
     --connect-timeout 5 --max-time 15 '<affected-http-or-https-url>'
   ```
   Values are cumulative timestamps, so compare boundaries: a jump before `connect` points at transport or path, between `connect` and `tls` at the TLS handshake, between `tls` and `ttfb` at server processing or an upstream dependency. In client code, set separate connect and read timeouts so a `ConnectTimeout` (cannot reach) is distinguishable from a `ReadTimeout` (reached, server slow).

6. **TLS.**
   ```bash
   openssl s_client -connect <host>:443 -servername <host> </dev/null 2>/dev/null \
     | openssl x509 -noout -subject -issuer -dates
   ```
   Look for expiry, hostname mismatch, self-signed or missing intermediate, and an unexpected issuer (an intercepting proxy). `curl -k` is allowed for one diagnostic request only, never in code or config.

7. **Auth, request, response, semantics.** Check the status alone first, with the token from the environment:
   ```bash
   curl -sS -o /dev/null -w '%{http_code}\n' -H "Authorization: Bearer $API_TOKEN" '<url>/me'
   ```
   Then walk the status playbook below and [references/http-api.md](references/http-api.md): JWT expiry without printing the token, Content-Type and body mismatch (silent 400 or 415), HTML error pages where JSON was expected, GraphQL `errors` behind 200, incomplete pagination. Read the provider's documentation or spec for that exact endpoint instead of guessing the contract. Capture the provider's request ID (`X-Request-Id`, `X-Trace-Id`, `CF-Ray`) and the `Date` header for every failure.

8. **Check the explanation.** Does the suspected cause explain every observed symptom, including what still works? If not, keep looking or report `inconclusive`.

9. **Assess and report** in the format below. If remediation was requested, add the fix, its verification command and the residual risk, and mark each state-changing step `REMEDIATION`.

## Status code playbook

| Status | Means | Check first |
|---|---|---|
| 401 | Credentials missing or invalid | header actually sent (`curl -v`), token expiry, scheme (Bearer, Basic, Token, `X-Api-Key`), staging key on prod |
| 403 | Authenticated, not authorized | scopes, resource owner, IP allowlist, CORS in browsers |
| 404 | Wrong URL or missing resource | path, trailing slash, version prefix, base URL (staging vs prod), resource ID |
| 409 | State conflict | duplicate create, stale `ETag` or `If-Match`, concurrent writer |
| 415 / 400 | Body does not match declared type | Content-Type vs actual encoding, required fields, query encoding |
| 422 | Valid syntax, invalid data | field names in the error body, types, enums, date formats |
| 429 | Rate limited | `Retry-After`, `X-RateLimit-*`; back off with jitter, do not hammer |
| 500 | Server bug | capture request ID and timestamp, report to the provider |
| 502 / 504 | Upstream down or timed out | provider status page, payload size, backoff and retry |
| 503 | Overloaded or maintenance | status page, `Retry-After` |
| 200 + `errors` | GraphQL failure | always read `errors` regardless of status |

## Evidence rules

Label every conclusion:

- **Observed:** directly shown by command output or user-provided evidence.
- **Inferred:** the most likely explanation after correlating observations.
- **Unknown:** not established by current evidence.

One probe never proves a root cause. Failed ping can be ICMP filtering; successful ping says nothing about TCP, TLS or HTTP; silent traceroute hops are not packet loss; a resolved name is not a reachable endpoint; a high time-to-first-byte can be server work. When independent probes disagree, report the disagreement and choose `inconclusive`. Blocked ICMP, VPNs, captive portals, split DNS, proxies, endpoint controls and transient failures are evidence limits, not diagnoses. Interpretation per command and ambiguous cases: [references/interpretation.md](references/interpretation.md).

## Fault domain

Return exactly one primary category with confidence `low`, `medium` or `high` (evidence quality, not severity):

- `local-link/LAN`: evidence degrades at or before the local network boundary.
- `DNS`: resolver configuration or lookup behavior explains the failure better than path evidence.
- `upstream-path`: local evidence healthy, correlated degradation beyond the LAN.
- `remote-service/application`: transport and TLS healthy enough while the service or the API exchange (auth, request, response, semantics) is abnormal; name the layer.
- `inconclusive`: current evidence cannot separate the remaining domains.

## Report format

```text
## Symptom
<failure, affected host or URL, process, since when, continuous or intermittent>

## Observations
- [observed] `<command>` -> <result>
- [inferred] <correlation>
- [unknown] <what is not established, including blocked probes>

## Fault domain
<category>, confidence <low|medium|high>, layer <1-9>: <short evidence-linked reason>

## Next safest check
<one diagnostic action that most reduces uncertainty>

## API repro (if an HTTP exchange failed)
curl -X <METHOD> '<url>' -H 'Authorization: Bearer <REDACTED>' ...   # request ID, Date, status, expected vs actual
```

## Verification

- The report names the real affected endpoint and process, not a substitute.
- Exactly one fault-domain category with a confidence level; every claim carries an observed, inferred or unknown label.
- Every command run was bounded and read-only; any state-changing step is labelled `REMEDIATION` and was approved.
- No token, cookie, API key or proxy credential appears in the output.
- For a fix the user asked for: the same probe that showed the failure is rerun and now shows the expected result.

## Pitfalls

- Running every probe mechanically instead of starting at the layer the error names.
- Testing `example.com` or a health endpoint and declaring the affected API healthy.
- Treating `connection refused` like a timeout: refused means the host answered and nothing listens on that port (wrong port, service down, local firewall reject); a timeout means packets are dropped or routed away.
- Reading `curl -w` values as independent durations; they are cumulative.
- Disabling a VPN, firewall rule, ACL, proxy or auth to "see if it helps". Propose a narrow comparison and let the user decide.
- Retrying a 429 or 5xx in a tight loop; honor `Retry-After` and back off with jitter.
- Leaving `-k`, `verify=False` or a debug token in code after diagnosis.
- Declaring an intermittent problem healthy because probes pass after it stopped. Report "not reproduced" and the check to run during the next occurrence.

## References

- [references/interpretation.md](references/interpretation.md): per-command interpretation, ambiguous conditions, intermittent symptoms, worked examples, output checklist.
- [references/http-api.md](references/http-api.md): REST and GraphQL request examples, Python client patterns, status code detail, pagination and idempotency, correlation IDs, provider bug report, smoke test template, token hygiene.
- [references/network-devices.md](references/network-devices.md): router, switch and Linux host checks by OSI layer, policy and firewall counters, device report template.

## Command portability

| Purpose | macOS | Linux | Windows (PowerShell) |
|---|---|---|---|
| Resolver config | `scutil --dns` | `resolvectl status` or `cat /etc/resolv.conf` | `Get-DnsClientServerAddress` |
| System-path lookup | `dscacheutil -q host -a name <h>` | `getent ahosts <h>` | `Resolve-DnsName <h>` |
| Direct DNS query | `dig +time=2 +tries=1 <h>` | `dig +time=2 +tries=1 <h>` | `Resolve-DnsName <h> -Server <ip> -DnsOnly` |
| Default gateway | `route -n get default` | `ip route show default` | `Get-NetRoute -DestinationPrefix 0.0.0.0/0` |
| Ping | `ping -c 5 <h>` | `ping -c 5 <h>` | `Test-Connection <h> -Count 5` |
| TCP port | `nc -vz -w 3 <h> <p>` | `nc -vz -w 3 <h> <p>` | `Test-NetConnection <h> -Port <p>` |
| Path | `traceroute -n -q 1 -m 20 <h>` | `traceroute -n -q 1 -m 20 <h>` or `mtr -n -r -c 10 <h>` | `tracert -d -h 20 <h>` |
| Process connections | `nettop -n -L 3 -p <pid>` or `lsof -nP -i -a -p <pid>` | `ss -tnp` | `Get-NetTCPConnection -OwningProcess <pid>` |
| Responsiveness | `networkQuality` (macOS 12+) | none built in | none built in |
| HTTP timing | `curl -w ...` | `curl -w ...` | `curl.exe -w ...` (Windows 10+) |
