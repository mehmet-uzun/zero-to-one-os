# Writing your own OAuth authorization server for an MCP endpoint

Only for servers that also act as the authorization server. If an identity provider can do it, use it and the SDK's auth helpers; the baseline tiers are in [arac-tasarimi.md](arac-tasarimi.md). The rules below come from a server that accepts client-metadata-document client ids (the client id is an HTTPS URL the client controls). Verify against the current spec revision first (see [versions.md](versions.md)).

## 1. Resource server checks, every request

| Check | Rule | Failure |
|---|---|---|
| Token location | Only in the `Authorization` header; reject query string or cookie | 401 `invalid_request` |
| Scope | Token carries the MCP access scope | 403 `insufficient_scope` |
| Audience | Token audience equals the canonical MCP resource URL | 401 `invalid_token` |
| Challenge | Every 401 has `WWW-Authenticate` with the protected-resource metadata URL | clients cannot discover the server otherwise |

Never pass a received token to an upstream service.

## 2. Accepting a client-id URL: why it is an SSRF surface

Fetching the metadata document from a client-supplied URL is outbound egress to an attacker-chosen address. Treat every part as hostile.

Validate the URL before any network call (reject, with a debug log reason and a generic error to the caller):
- HTTPS only (an explicit development switch may allow HTTP; off by default).
- Path is not `/`; no query string, fragment, username or password, no dot segments.
- Host is not an IP literal (strip IPv6 brackets before testing) and does not end in a blocked suffix (`test`, `localhost`, `invalid`, `example`, `local`, `onion`).
- Length at most 255; the parsed `href` equals the input (canonical form only).
- Optional allow-list of domains.

## 3. Egress policy at fetch time

1. Resolve A and AAAA yourself, both families, and validate the whole answer set before connecting. A family-specific lookup still checks both families, so a blocked address cannot hide in the one you did not ask for.
2. Empty result: reject. `ENODATA` and `ENOTFOUND` only mean one family is empty; any other DNS error is indeterminate: fail closed.
3. Block every address in the special-use ranges (RFC 6890 and the IANA special-purpose registry): `0.0.0.0/8`, `10.0.0.0/8`, `100.64.0.0/10`, `127.0.0.0/8`, `169.254.0.0/16`, `172.16.0.0/12`, `192.0.0.0/24`, `192.0.2.0/24`, `192.168.0.0/16`, `198.18.0.0/15`, `198.51.100.0/24`, `203.0.113.0/24`, `240.0.0.0/4`, `255.255.255.255/32`, and for IPv6 `::/128`, `::1/128`, `::ffff:0:0/96` (mapped IPv4), `64:ff9b::/96`, `100::/64`, `2001::/23`, `2001:db8::/32`, `2002::/16`, `fc00::/7`, `fe80::/10`. Keep the table explicit and reviewable in code; do not derive it at runtime.
4. The classifier fails closed: an unparseable address counts as special-use.
5. Pin the validated address: supply the HTTP client a custom `lookup` that returns the addresses you already validated, so the stack does not resolve again before the socket opens (DNS rebinding window).
6. Request limits: no redirects, response size cap (a few KB), timeout (a few seconds), no proxy, JSON content type required.

```python
import ipaddress

def blocked(ip: str) -> bool:
    try:
        a = ipaddress.ip_address(ip)
    except ValueError:
        return True                       # fail closed
    if getattr(a, "ipv4_mapped", None):
        a = a.ipv4_mapped
    return not a.is_global or a.is_multicast
```
`is_global` covers the special-use registry for the Python version in use; keep the explicit CIDR table above as the reviewed source of truth and test both against `127.0.0.1`, `::1`, `10.1.2.3`, `169.254.169.254`, `::ffff:127.0.0.1` (all blocked) and a known public address (allowed). Run `python3 -c "import ipaddress; ..."` as a smoke test.

## 4. Validating the metadata document

- `client_id` in the document equals the URL it was fetched from, exactly.
- `client_name` present, non-empty, at most 200 characters.
- `redirect_uris` a non-empty array, each validated by the same rules as dynamic registration.
- Reject `client_secret` and `client_secret_expires_at` anywhere in the document, and every shared-secret auth method (`client_secret_basic`, `client_secret_post`, `client_secret_jwt`); only `none` with PKCE (S256) is accepted.
- `grant_types` includes `authorization_code`; `response_types`, if present, is exactly `["code"]`.
- Optional URI fields (`client_uri`, `logo_uri`, `tos_uri`, `policy_uri`) must be HTTPS.

## 5. Caching

Cache the validated document. TTL comes from `Cache-Control` (`no-store` or bare `no-cache` means revalidate every time, TTL 0; `max-age` otherwise) then `Expires`, default 1 hour, clamped to 5 minutes to 24 hours. Revalidate with `If-None-Match` and accept 304. Fresh cache needs no network lookup.

## 6. Tests

Bad URLs (each rule in section 2), a hostname resolving to a private address, a hostname with one public and one private answer, a DNS error, a redirect response, an oversized body, a document with a mismatching `client_id`, a shared-secret auth method, a cached entry past its TTL.
