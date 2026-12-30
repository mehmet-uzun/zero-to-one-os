# Cross-site gate for local services without cookies

A service that listens on localhost, needs no login and spends money or holds keys (token minting, paid API summaries, a credential panel, an MCP endpoint) can still be driven by a web page open in the same browser: `fetch` carries a foreign `Origin`, while an `<img>` or a navigation carries no `Origin` but does carry `Sec-Fetch-Site: cross-site`. A pure function over the request headers closes both.

## Decision order for cost-bearing and log endpoints

1. Any proxy or CDN header present (`Forwarded`, `Via`, `X-Forwarded-For`, `-Host`, `-Port`, `-Proto`, `X-Real-IP`, `CF-Connecting-IP`, `CF-Ray`): refuse. The request did not originate on this machine, whatever the socket says.
2. `Sec-Fetch-Site` present and not `same-origin` or `none`: refuse.
3. `Origin` present: it must equal the request's own origin exactly (scheme, host, port; no userinfo, path, query or fragment) computed from the protocol and `Host`; the literal `null` (opaque origin from a sandboxed frame or `data:` URL) is refused. A malformed `Host` or `Origin` is refused.
4. Otherwise admit. Non-browser tools that send neither header keep working.

## Stricter gate for a credential panel

Add to the four steps: the socket's remote address is loopback, the `Host` names a local host and the port the request reached (blocks DNS rebinding), and the content type is `application/json` (forces a CORS preflight). MCP-style endpoints that take JSON-RPC accept only JSON for the same reason.

## Limits to state in the docs

- This is a CSRF and rebinding mitigation, not authentication. Anyone who can reach the port with a non-browser client passes.
- A per-IP rate limit is not a spending ceiling; the provider-side budget or quota is the real backstop.
- Binding to all interfaces or exposing the port through a tunnel changes the threat model: put a reviewed authentication proxy in front. Do not copy product-specific opt-ins (LAN sharing, tunnel sharing) into the gate.
- Keep the gate a pure function with a unit assertion for every refusal.
