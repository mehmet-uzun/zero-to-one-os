# Outbound requests: layered SSRF defence

For server code that fetches a URL an end user influenced and returns or acts on the response. For a server that also attaches a stored API key to the request, apply this together with the `credentialed-proxy-hardening` skill.

Trust boundary: endpoints an operator sets in server configuration are trusted input; URLs supplied at request time are not and must pass every layer. A client-supplied endpoint stays on the strict public policy even when the operator allows private networks for their own providers.

## Layers

1. **URL check (no DNS).** Parse; `http` and `https` only; no userinfo; ports 80 and 443 unless the feature needs more; reject `localhost`, `.local`, `.internal` and cloud metadata host names; strip a trailing dot first. Let the URL parser canonicalize decimal, octal and hex IPv4 spellings before classifying. When a base URL is joined with a fixed path as text, reject a base containing `?` or `#`, which would swallow the path.
2. **IP literals.** A URL whose host is an IP never triggers a DNS lookup, so classify it directly at this layer. Unwrap IPv4-mapped IPv6 (`::ffff:a.b.c.d`) and the IPv4 carried by tunnel forms (6to4, Teredo, ISATAP, NAT64 including the local-use prefix, IPv4-translatable, deprecated IPv4-compatible) before classifying.
3. **Address policy.** Always refuse cloud metadata addresses (`169.254.169.254`, `169.254.170.2`, `169.254.170.23`, `fd00:ec2::254`, `fd00:ec2::23`, `100.100.100.200`, `168.63.129.16`, `192.0.0.192`) and reserved, multicast and broadcast ranges, even when the operator allows local networks. Private, loopback, link-local and carrier-grade NAT (`100.64.0.0/10`) are blocked by default; an explicit operator flag may allow them for self-hosted targets. An unparseable literal fails closed, and its text is not echoed back in the error.
4. **Resolve all, pin the connection.** Resolve every record, apply the same policy to each (one bad record rejects the whole answer), then connect only to a vetted address with `Host`, SNI and certificate verification still using the original name. The simplest form is a connect-time lookup hook that resolves, classifies and returns only the vetted list, so the check and the connection share one answer. A pre-check followed by a normal fetch re-resolves and is open to DNS rebinding.
5. **Redirects: manual, bounded, re-validated.** Fetch with redirects off; resolve each `Location` against the current URL; re-run layers 1 to 4 on the target; at most 5 hops; optionally https only; drop credential headers (`Authorization`, `x-api-key`, `api-key`, vendor key headers) when the origin changes; refuse to replay a streamed request body; never hand the 3xx back as a result and never fall back to an unvalidated fetch.
6. **Bounded download.** Cap per response and per batch. Check `Content-Length` first as a cheap early refusal, but enforce the cap on the streamed bytes and cancel the reader at the limit; keep a shared byte budget across a batch.
7. **Map errors.** A refusal raised inside the HTTP client usually arrives wrapped (`fetch failed` with the real error as `cause`, or an `AggregateError`); walk the cause chain to return a 403, not a 500, and keep internal details out of the body.

## Verification

- Metadata addresses stay refused with the local-network flag on.
- A host with one public and one private record is refused; a resolver that flips between check and connect still connects to the vetted address.
- `http://[::ffff:7f00:1]/`, `http://2130706433/` and a 302 to `http://169.254.169.254/` are refused.
- A cross-origin redirect arrives without credential headers; a sixth hop fails.
- A response larger than the cap is cut at the cap without being buffered.
