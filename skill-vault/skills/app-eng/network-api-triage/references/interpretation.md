# Interpretation, ambiguity and worked examples

Use this when the fast path in `SKILL.md` leaves conflicting, partial or intermittent evidence. Triage isolates a fault domain; it does not prove a root cause. Narrow the failure to the smallest defensible segment and keep the uncertainty the probes cannot resolve.

An observation becomes a stronger inference when an independent probe supports the same boundary. Correlate across layers in this order: local segment, resolver configuration and lookup, destination reachability, path visibility and loss or latency, application connections and timings.

## Per-command interpretation

### Responsiveness snapshot (`networkQuality`, macOS)

Supports: the endpoint has general Internet connectivity; a contemporaneous responsiveness and throughput baseline; comparison between a degraded and a healthy period.
Cannot establish: whether a specific service is healthy, which hop or provider is responsible, whether DNS for the affected host is correct. If it is unavailable, record the gap and continue. Do not install anything to get it.

### `ping`

Five probes are enough for a first discriminator. Useful: whether any replies return, round-trip times, loss within the sample, a material difference between a same-LAN target and the remote destination.
Do not overinterpret: 100% loss can be ICMP filtering; 0% loss over five probes does not exclude intermittent loss; a fast ping does not prove TCP, TLS, HTTP or the application; latency to one destination is not a general latency figure. A strong `local-link/LAN` inference needs loss or extreme latency to a known same-LAN target while the symptom is active.

### `traceroute` / `tracert` / `mtr`

Best for locating where path visibility changes, not for declaring a router faulty. Useful patterns: repeated runs stop at the same boundary during the incident; local hops stable while later visibility changes; the destination is reached despite silent intermediate hops.
Cautions: routers deprioritize or suppress TTL-expired replies; load balancing sends probes on different paths; asterisks are not dropped forwarding traffic; the final host may ignore probes while the application works. Assign `upstream-path` only when traceroute agrees with other evidence such as remote-only loss with healthy local and DNS evidence.

### Resolver configuration (`scutil --dns`, `resolvectl status`, `/etc/resolv.conf`, `Get-DnsClientServerAddress`)

Shows configuration, not a successful resolution. Look for the resolver selected for the relevant domain, search domains, interface-scoped resolvers, VPN-associated resolver state and the absence of an expected resolver. A correctly configured resolver can still fail to answer, and an unexpected resolver can return a plausible answer.

### `dig` and system-path lookups

Useful: timeout vs response, answer records, response code (`NOERROR`, `NXDOMAIN`, `SERVFAIL`), stability across repeats during the symptom. `dig` talks to a resolver directly and may not follow the same scoped or system resolver path the application uses; `dscacheutil -q host` (macOS), `getent ahosts` (Linux) and `Resolve-DnsName` (Windows) follow the system path. When split DNS is plausible, prefer `inconclusive` until the resolver scope is understood. Comparing the local resolver with a known-good resolver (`dig @<ip>`) separates "resolver broken" from "name broken"; if the known-good resolver works and the local one fails, focus on the resolver, the DHCP-provided DNS option, firewall rules to port 53 (UDP and TCP) or local zones.

### Process connection views (`nettop`, `lsof -i`, `ss -tnp`, `Get-NetTCPConnection`)

Useful when general checks pass but one application fails: whether the process has network activity, which remote endpoints it uses, whether counters move during the symptom, whether it connects somewhere other than the host you tested manually. Cannot prove why a connection is absent or whether the remote side is semantically healthy. If the process does not appear, confirm the process name or PID before concluding it never tried.

### `nc -vz` (TCP connect)

`succeeded` / `open`: the port accepts connections from here. `Connection refused`: the host (or a firewall sending resets) answered and nothing accepts on that port; check the port number, whether the service is up, and listen address (a service bound to `127.0.0.1` refuses remote clients). Timeout: packets are dropped or routed away (firewall drop, security group, wrong network, VPN required).

### `curl -w` timing

Timings are cumulative from the start of the transfer:

- `time_namelookup`: name resolution done.
- `time_connect`: TCP connection established.
- `time_appconnect`: TLS (or equivalent) handshake done; 0 for plain HTTP.
- `time_starttransfer`: first response byte received, including server processing.
- `time_total`: whole transfer.

A large increase before `time_connect` with normal DNS supports transport or path suspicion. A jump between connect and TLS supports TLS or transport investigation but does not name a device. A jump after TLS and before first byte is server processing, an upstream dependency, or delay delivering the response. Use a safe read-only endpoint; distinguish "an HTTP response was received" from "the application operation succeeded".

## Ambiguous conditions

- **ICMP filtering or rate limiting.** Ping fails but HTTP(S) works: ICMP is unavailable evidence, the destination is not down. Silent hops with a reachable destination are non-diagnostic.
- **VPNs and tunnels.** A VPN changes routing, resolver scope, source address and path at once. If symptoms occur only with the VPN up, report "VPN-associated" unless evidence isolates the fault inside the tunnel or its resolver policy. Do not disable the VPN to compare unless the user approves and it is operationally safe.
- **Split-horizon or scoped DNS.** A name can legitimately resolve differently per interface or scope. Compare resolver configuration, observed answers and the endpoint the application actually uses.
- **Captive portals.** After joining a new Wi-Fi, some DNS or HTTP traffic is allowed and other requests are intercepted. Keep it as an inference until confirmed through a safe user-facing check. Never bypass or automate portal authentication.
- **Proxies and endpoint controls.** Proxies, content filters, endpoint security and managed network extensions can make one application's path differ from command-line probes. If curl works and the app fails, inspect the app's connections and its proxy environment; report interception as a possibility rather than an application bug. Never disable enterprise controls during triage.
- **Services that reject diagnostic requests.** Endpoints may refuse HEAD, unauthenticated requests or arbitrary paths while production traffic is fine. Use a known safe path.
- **Transient failures.** If everything is healthy after the symptom stopped, report "not reproduced" and switch to the intermittent strategy below.

## Intermittent symptoms

Keep each probe bounded and repeat it only across the reported failure window; the goal is correlation, not monitoring. Capture timestamps of onset and recovery; whether DNS answers change between good and bad periods; whether local and remote ping diverge in bad periods; whether traceroute visibility changes at the same time; whether the process opens connections during failures; whether curl timing grows in the same phase each time. Do not declare loss or instability from one sample. If it cannot be reproduced, return `inconclusive` plus the check to run at the next occurrence instead of invasive remediation.

## Worked examples

### API timeout

Symptom: a read-only API request times out from one laptop while other sites load.
Observed: resolver configuration as expected; `dig` returns the expected address; same-LAN ping stable; remote ping filtered (ICMP unknown); curl connects and completes TLS quickly but spends most time before first byte.
Assessment: `remote-service/application`, medium. DNS and connection setup are normal and delay accumulates after TLS. First-byte delay includes server work, so the exact cause on the server is not proven.
Next safest check: run the same safe request from another known-good client, or read service-side timing for the request ID.

### DNS failure after VPN connect

Symptom: an internal host name stops resolving after connecting to a corporate VPN.
Observed: resolver configuration lacks the expected scoped resolver for the internal domain; `dig` times out or returns no internal answer; a previously known service address is still reachable.
Assessment: `DNS`, high if the scoped resolver is demonstrably absent, otherwise medium.
Next safest check: confirm the expected VPN resolver policy with the network owner. Do not edit DNS settings during diagnosis.

### Remote MCP or WebSocket disconnects

Symptom: a client of a remote MCP or WebSocket service disconnects repeatedly while general access is normal.
Observed: general responsiveness and unrelated destinations healthy; DNS for the service stable; curl timing to a safe HTTP endpoint on the same service normal; the client process repeatedly opens and closes connections to the expected endpoint.
Assessment: `remote-service/application`, medium. Connectivity, DNS and basic transport are fine; connection churn points at the client, service or protocol layer without proving which side closes.
Next safest check: correlate client and service logs at the disconnect timestamps to see who initiated the close. Configuration or authentication problems of the MCP server itself belong to `mcp-troubleshooter`.

### Degraded interactive traffic

Symptom: a video call becomes choppy while browsing works.
Observed: same-LAN ping low-latency with no loss across several bounded samples; remote samples show latency or loss during choppy periods; responsiveness snapshot also degrades then; traceroute visibility changes beyond the LAN with no single hop consistently silent.
Assessment: `upstream-path`, medium. Several independent measurements degrade only beyond the LAN and correlate with the symptom; traceroute is not used as proof.
Next safest check: repeat the same bounded measurements from another device on the same LAN during the symptom.

## Output checklist

Before returning a result, confirm it:

- names the actual symptom and the affected destination or process;
- separates measurements from inference and lists unknowns;
- uses exactly one primary fault-domain category with `low`, `medium` or `high` confidence;
- calls blocked or unavailable probes evidence limits;
- does not claim a single command proves the root cause;
- proposes one next diagnostic action that most reduces uncertainty;
- prescribes no configuration change unless remediation was requested.
