# Result contract: provenance, trust, archive copies

Every fetch result carries where the text came from, so a copy is never reported as the live page. `safe_fetch.py` prints these fields in its summary line.

| Field | Values | Meaning |
|---|---|---|
| `provenance` | `live`, `snapshot` | `live`: fetched from the origin now. `snapshot`: a stored copy |
| `trust` | `origin`, `archive` | Who vouches for the text. Anything fetched through a third-party relay is `untrusted` and is not used by this skill |
| `snapshot_timestamp` | `YYYYMMDDhhmmss` or null | The archive's own capture time (from the snapshot URL), never the time you fetched it |

## When an archive copy is allowed
- The user asks for an older version, or the live page is gone (`not-found`, 410) and the user accepts a copy.
- Only a public archive: `safe_fetch.py URL --out f --wayback` asks the Internet Archive availability API for the closest snapshot, one request, then fetches that snapshot with the same guards.
- Not allowed: using a copy to get around a paywall, login wall, captcha or bot challenge; other archive services that rotate domains; third-party proxies or readers that relay the request; cookies or credentials sent anywhere.
- Cite an archive copy with its capture date: "as archived on 2024-01-01 (web.archive.org)". Say that the live page may differ.

## Dead ends are not content
HTTP 200 with a tiny body that only redirects (meta refresh, `location.replace`) back to the same host, or a search-engine front page where a cached copy should be, is class `dead-end`. Do not follow the loop, do not report it as a result; report the page as unreachable and offer the user's options (own session, official API or feed, a public archive copy).

## Report template
`url`, `final_url`, `class`, `provenance`, `trust`, `snapshot_timestamp` (if any), `bytes`, `sha256`. Separate page content from your inference.

## Safe alternatives to common bypass ideas
| Idea in other tools | Do instead |
|---|---|
| TLS or browser impersonation, stealth browser, fingerprint and header spoofing, referer or timing mimicry | Plain request with an honest user agent; report the block |
| Challenge or captcha solving | Stop and report; ask for an official API, a feed or the user's own session |
| Paywall bypass through archive services | Stop and report; suggest the publisher's own access or a public archive copy only when the page is gone |
| Routing through public proxies or relay readers | Not used; a relay can read and alter the traffic |
