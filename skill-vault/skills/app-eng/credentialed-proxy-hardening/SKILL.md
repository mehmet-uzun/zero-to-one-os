---
name: credentialed-proxy-hardening
description: "Hardening a server that forwards requests with a user or deployment API key (LLM gateway, BYOK proxy, API relay): key to endpoint binding, SSRF with DNS pinning, path pinning, redirect and spend limits. Türkçe: API anahtarı proxy güvenliği, SSRF DNS sabitleme, anahtar sızıntısı."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Credentialed proxy hardening

Harden a server that attaches an API key (the user's own, a stored one or the deployment's) to requests it forwards to an upstream, so a caller cannot steer that key to a host they control, reach the internal network through the proxy, or drain the account behind it.

## When to use

- Building or reviewing an LLM gateway, bring-your-own-key (BYOK) backend, API relay or "connect your account" feature that stores or forwards provider keys.
- A route accepts a base URL, host, path or model endpoint from the caller and the server adds an `Authorization` header (or any secret) before fetching it.
- A public or unauthenticated route triggers paid upstream calls (deep research, generation, search).
- Reviewing a proxy that a previous audit called "SSRF-safe" because it checks the URL string only.

## When not to use

| The user wants | Use instead |
|---|---|
| General snippet-level secure coding, one SSRF rule in a handler | `secure-coding` (outbound request rules) |
| Where to keep, rotate or scan secrets | `secrets-management` |
| Prompt injection, tool allowlists, agent controls | `llm-app-security` |
| Authentication and authorization design (sessions, RBAC, tenants) | `backend-access-control` |
| Whole-repository vulnerability scan with verification | `security-scan` workflow |
| Testing a running service | `authorized-dynamic-testing` |

This skill covers the credential-forwarding path only: where the key goes, what the server may reach, and what a caller can make it spend.

## Requirements

`python3` (standard library) for the reference checks in `scripts/proxy_guard.py`. No paid service. Port the logic to the project's language; do not vendor the script into production code unreviewed.

## Steps

1. **Map the credential flow.** List every place a secret is attached to an outbound request and every caller-controlled part of that request: base URL, host, path, query, headers, redirects, model or tool name. One line per route. A secret plus any caller-controlled destination part is a finding candidate.
2. **Bind key and endpoint to one origin.** Resolve key and base URL together, in one function, from the same source: request (key and URL both), session (stored pair), or deployment (env pair). A request may choose the base URL only when it also brings its own key; otherwise a caller pairs your stored key with their server. Run the resolved URL through the safety check at this single choke point, whatever source won, because a stored or env URL is no more trustworthy at fetch time than one from the request. A model name is a plain body field and needs no such check.
3. **Require TLS for any key in transit.** Public hosts: `https` only. Plain `http` only on loopback or private addresses and only behind an explicit operator flag (local model servers). Parse the URL before applying the flag, or the flag also disables the scheme check.
4. **Pin the path to the base origin.** Collapse leading slashes and percent-decoded forms (`//host`, `%2F%2Fhost`, `\\host`) before joining a caller path to the base, then require the joined URL to have the same scheme and authority as the base. Reject (do not repair) anything that moves; optionally also require a path prefix after dot-segment removal. `new URL("//host/x", base)` and its equivalents treat `//host` as a new authority.
5. **Block private destinations after resolution, not only by name.** Reject loopback, private, link-local, CGNAT, multicast and cloud metadata addresses, trailing-dot names (`vault.internal.`), `.local`, `.internal`, `.localhost`, IPv4 in decimal, hex or octal form, and IPv4 embedded in IPv6 (mapped, compatible, NAT64, 6to4, Teredo, ISATAP). Parse IPv6 properly; an unparseable literal counts as private. Detail and test vectors: [references/ssrf-checks.md](references/ssrf-checks.md).
6. **Resolve, check every record, pin the connection.** Resolve the host once, reject if any record is non-public (rebinding hosts return one public and one private record), then connect to the checked address with the original hostname kept for `Host` and TLS SNI. An IP-literal URL skips DNS, so classify it directly. Cloud metadata addresses stay blocked even when private networks are allowed by the operator.
7. **No automatic redirects on credentialed upstreams.** Treat any 3xx from a key-bearing call as an error. If redirects are required (user-supplied content URLs, no key attached), follow manually, at most 5 hops, re-run steps 5 and 6 on each hop, allow https only, and drop credential headers when the origin changes.
8. **Bound the response.** Read the body as a stream with a byte cap and abort at the limit; check `Content-Length` first but never trust it. Set connect and total deadlines so a stalled upstream cannot hold the worker. Combine a caller abort signal with the deadline.
9. **Keep keys server-side.** Store user keys only server-side: authenticated encryption (AES-GCM or equivalent) inside an `HttpOnly`, `Secure`, `SameSite` cookie or a server store, with the encryption secret required in production and failing closed when missing. Never in `localStorage`, client state, the bundle, logs or error messages; mask keys in any UI echo. Compare shared proxy secrets in constant time and fail closed when the secret is unset.
10. **Cap spend on open routes.** A route that needs no caller credentials but spends the deployment's keys needs an in-flight concurrency cap (release must be idempotent) and, as the real ceiling, a provider-side budget or quota. State honestly that a per-instance counter is not a global limit on serverless platforms.
11. **Gate cross-site triggering of unauthenticated local services.** For cookieless services that spend money or hold keys and listen locally, reject requests that carry proxy headers (`X-Forwarded-*`, `CF-*`), `Sec-Fetch-Site` other than `same-origin` or `none`, a missing or non-exact `Origin` (including the opaque `null`), a non-local `Host` (rebinding), or a non-JSON content type on JSON routes. This reduces browser-driven abuse; it is not authentication.
12. **Prove it with tests.** Add the tests in Verification and run them in CI. Keep one implementation of the address check; a second copy drifts and is bypassed.

## Verification

- `python3 scripts/proxy_guard.py --selftest` passes as the reference vector set; the project's own tests cover the same vectors in its language.
- A request with a base URL and no key of its own never reaches that URL with the stored key (assert on the outbound request in a test).
- Joined paths `//evil.test/x`, `%2F%2Fevil.test/x`, `\\evil.test` stay on the base origin or are rejected.
- A hostname resolving to `[public, private]` is rejected; a stub resolver that flips answers between check and connect still connects to the checked address.
- A 302 from a key-bearing upstream produces an error, not a follow-up request.
- A body larger than the cap is cut off at the cap without buffering the rest.
- With the concurrency limit at N, request N+1 is refused and the counter returns to zero after aborts and double releases.
- Secrets do not appear in logs, error bodies or client-visible state (grep the test output for a canary key).

## Pitfalls

- Checking only the URL string: a public name with an A record to `169.254.169.254` passes every string rule.
- Validating at the request edge but not on stored or env URLs.
- Resolving for the check and again for the connection (rebinding window).
- Checking only the first resolved address.
- Following redirects with the `Authorization` header still attached.
- A global rate limit claimed from an in-memory counter on a multi-instance deployment.
- Treating the cross-site gate (step 11) as authentication, or copying product-specific exceptions (LAN opt-ins, shared tunnels) into the gate.
- Opt-in flags for private upstreams that also relax the scheme rule for public hosts.
- Logging the upstream request with headers for debugging.

## References

- [references/ssrf-checks.md](references/ssrf-checks.md): address classes, test vectors, pinned-connection and manual-redirect recipe, cross-site gate order.
- `scripts/proxy_guard.py`: reference classification, path pinning, credential binding and concurrency guard with self-test.
