# SSRF and pinning checks

## Address classes to reject for a credentialed or user-URL fetch

| Class | Examples |
|---|---|
| Loopback, this-host | `127.0.0.0/8`, `0.0.0.0/8`, `::1`, `::` |
| Private | `10/8`, `172.16/12`, `192.168/16`, `fc00::/7` |
| Link-local and metadata | `169.254.0.0/16` (includes `169.254.169.254`), `fe80::/10`, `fd00:ec2::/32`, `100.100.100.200` |
| Shared address space | `100.64.0.0/10` (CGNAT) |
| Multicast, reserved | `224.0.0.0/4`, `240.0.0.0/4` |
| Names | `localhost`, `*.localhost`, `*.local`, `*.internal`, trailing-dot forms |
| Embedded IPv4 | `::ffff:a.b.c.d`, `::a.b.c.d`, `64:ff9b::/96` (NAT64), `2002::/16` (6to4), Teredo `2001:0::/32`, ISATAP `::5efe:a.b.c.d`: classify the embedded IPv4 |
| Odd IPv4 spellings | `2130706433`, `0x7f.1`, `0177.0.0.1`: reject, do not try to normalize |

Parse IPv6 into eight groups once and test the embedded-IPv4 prefixes on the groups; per-form regexes miss `::7f00:1` and `::ffff:0:7f00:1`. A public IPv6 whose low bits merely look like a private IPv4 must not be rewritten.

Metadata addresses stay blocked even when an operator allows private networks for local model servers. The opt-in relaxes the private class only, and only for `http` to a private address; a public host still requires `https`.

## Order of checks for one outbound call

1. Parse the URL; scheme must be `https` (or `http` only under the private opt-in).
2. Reject credentials in the URL (`user:pass@`) and fragments you do not need.
3. Normalize the host (lowercase, strip brackets and trailing dots); apply the name rules.
4. IP literal: classify directly, no DNS. Name: resolve all A and AAAA records.
5. Reject if any address is not public; keep the validated list.
6. Connect to one validated address; send the original hostname in `Host` and SNI.
7. No redirect following on key-bearing calls. Manual redirects elsewhere: at most 5, repeat steps 1 to 6 per hop, https only, drop credential headers when the origin changes.
8. Stream the body with a byte cap; deadlines on connect and total time.

## Pinned connection recipes

- Node: `http.request` or `https.request` with `lookup: (h, o, cb) => cb(null, ip, family)` and `servername` set to the hostname; or an undici dispatcher with a custom `connect.lookup`.
- Python: a custom `HTTPAdapter` that connects to the IP and sets `server_hostname` and the `Host` header, or `httpx` with a transport using a fixed resolver.
- Go: `net.Dialer` with a `Control` function that rechecks the dialed IP, which also covers redirects handled by the client.

Whatever the stack, keep TLS verification on and verify against the hostname, not the IP.

## Cross-site gate for cookieless local services (decision order)

1. Proxy or CDN headers present (`X-Forwarded-*`, `CF-*`): reject (the service is not meant to be fronted).
2. `Sec-Fetch-Site` present and not `same-origin` or `none`: reject.
3. `Origin` present: it must equal the service's own origin exactly; the opaque origin `null` is rejected.
4. `Host` must be a local name or loopback address (blocks DNS rebinding).
5. JSON routes accept only `Content-Type: application/json`, which forces a CORS preflight for cross-site pages.
6. A panel that shows or edits credentials gets a stricter variant: loopback socket address as well.

This lowers the chance that a web page makes the local service spend money or read keys; it does not replace authentication, and a per-IP rate limit is not a spend ceiling. Keep a provider-side budget as the backstop.

## Test vectors worth keeping

`169.254.169.254`, `::ffff:7f00:1`, `::ffff:169.254.169.254`, `64:ff9b::a00:1`, `2002:a00:1::`, `fd00:ec2::254`, `localhost.`, `vault.internal.`, `2130706433`, `0x7f.1` must be rejected; `8.8.8.8` and `2606:4700:4700::1111` must pass.
