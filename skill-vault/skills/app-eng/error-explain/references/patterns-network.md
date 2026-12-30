# Network and HTTP error patterns

What the error means and which layer it points at. Probing the layers (DNS, TCP, TLS, HTTP, auth, rate limits) with read-only checks is the `network-api-triage` method; hand off to it when the user wants the failing layer located.

## Connection-level codes

| Code | Layer | Means | Typical causes |
|---|---|---|---|
| `ENOTFOUND` / `getaddrinfo` failure / `Could not resolve host` | DNS | the name did not resolve | typo in host, private name outside its network, DNS or VPN issue, container without DNS |
| `ECONNREFUSED` | TCP | host reachable, nothing listening on that port | service not started or crashed, wrong port, wrong host inside a container (`localhost` means the container itself) |
| `ETIMEDOUT` / connect timeout | TCP | no answer at all | firewall silently dropping, wrong IP, host down, overloaded server |
| `ECONNRESET` / `socket hang up` | TCP | the peer closed the connection mid-request | server crash, proxy idle timeout, keep-alive reuse of a closed socket |
| `EPIPE` | TCP | wrote to a connection the peer already closed | same as reset, seen from the writer |
| `unable to verify the first certificate` / `UNABLE_TO_VERIFY_LEAF_SIGNATURE` | TLS | chain incomplete or issued by an untrusted CA | missing intermediate certificate on the server, private CA not in the trust store |
| `certificate has expired` / `CERT_HAS_EXPIRED` | TLS | certificate past its validity | expired server certificate, or a wrong system clock |
| `Hostname/IP does not match certificate's altnames` | TLS | certificate issued for another name | wrong host name, IP used instead of name, proxy in between |

Disabling certificate verification is never the explanation's recommendation; it removes the protection and hides the real fault.

## HTTP status codes

| Status | Means | Look at |
|---|---|---|
| 400 Bad Request | server rejected the request body or parameters | body is valid JSON and actually serialised, `Content-Type`, required fields, the error body's message |
| 401 Unauthorized | no valid credentials ("who are you?") | header present and correctly formatted (scheme prefix), token expired, token for another environment |
| 403 Forbidden | authenticated but not allowed ("I know you, no") | roles and scopes, resource ownership, IP allow lists; some services also use 403 for rate limits |
| 404 Not Found | no such route or resource | URL path and base, trailing slash, API version prefix, the ID exists |
| 405 Method Not Allowed | route exists, method not supported | the `Allow` response header |
| 409 / 412 | conflict or failed precondition | concurrent update, version or ETag mismatch, duplicate create |
| 413 / 414 | payload or URL too large | proxy or server size limits |
| 415 Unsupported Media Type | wrong `Content-Type` | header versus actual body format |
| 422 Unprocessable | well-formed but semantically invalid | validation error details in the body |
| 429 Too Many Requests | rate limited | `Retry-After` and rate-limit headers; concurrency of the client |
| 500 Internal Server Error | unhandled error on the server | server logs at that timestamp; the request is usually not the cause |
| 502 Bad Gateway | proxy got an invalid response from upstream | upstream down or crashing, protocol mismatch |
| 503 Service Unavailable | overloaded or in maintenance | health checks, deploys in progress, capacity |
| 504 Gateway Timeout | upstream too slow for the proxy | slow query or dependency behind the service, proxy timeout setting |

## Browser-specific

| Signature | Means | Look at |
|---|---|---|
| `blocked by CORS policy: No 'Access-Control-Allow-Origin' header` | the browser refused to expose a cross-origin response | server CORS configuration for that origin; the request itself may have succeeded |
| `Response to preflight request doesn't pass access control check` | the `OPTIONS` preflight failed | server handling of `OPTIONS`, allowed methods and headers, credentials mode |
| `Mixed Content` | HTTPS page requested an HTTP resource | the resource URL scheme |

CORS is enforced by the browser only: the same request from `curl` or a server succeeds, which is why "it works in curl" is expected and not evidence against a CORS problem.

## Parsing a response

| Signature | Means |
|---|---|
| `Unexpected token '<'`, `"<!DOCTYPE "... is not valid JSON` | the body is HTML: an error page, a 404 page or a login redirect. Log status and `content-type` before parsing |
| `Unexpected end of JSON input` | empty or truncated body: 204, a cut connection, or an error with no body |
