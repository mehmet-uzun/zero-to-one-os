# Status codes and conflicting index signals

Label: **Google** = stated in the linked documentation; **practice** = our working rule.

## Status codes
- 4xx except 429: the content is treated as missing and an indexed URL drops out; 404 and 410 work the same. These codes do not slow crawling, so never use 401, 403 or 404 to throttle (Google).
- 429 and 5xx: crawling slows for the host; if they persist, the URLs leave the index (Google).
- Maintenance: answer 503 with `Retry-After`, not a 200 "back soon" page, and for no longer than 1 to 2 days (Google).
- Request one random, non-existent URL per template. It must return 404 or 410; a 200 is a soft 404 (Google).

## Conflicts to look for

| Signal A | Signal B | Why it matters | Basis |
|---|---|---|---|
| canonical to another URL | `noindex` on the same page | `noindex` removes the page; it is not a way to pick a canonical | Google |
| `<link rel="canonical">` | HTTP `Link` canonical with another target | use one method; two are error-prone | Google |
| canonical | sitemap lists another URL for the same page | do not name different canonicals through different methods | Google |
| canonical | target is not 200, is `noindex` or is blocked in robots.txt | the preferred URL cannot be indexed; fix the target or the tag | practice |
| canonical | the page redirects to a different URL | align both on the final URL | practice |

Strength: redirects and `rel="canonical"` are strong signals, sitemap inclusion is weak (Google).
Syndication: a cross-domain canonical is not recommended for partner copies; ask the partner to block indexing of the copy (Google).

## Sources
- https://developers.google.com/crawling/docs/troubleshooting/http-status-codes
- https://developers.google.com/crawling/docs/crawlers-fetchers/reduce-crawl-rate
- https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls
- https://developers.google.com/search/docs/crawling-indexing/canonicalization-troubleshooting
