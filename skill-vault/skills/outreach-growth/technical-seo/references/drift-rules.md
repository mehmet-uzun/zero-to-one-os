# Drift comparison rules

`drift_compare.py` applies 17 rules, in three severity levels, between a stored baseline and the page now. Each rule compares one element. Severity says how fast to react, not how sure the cause is: a drift hit is evidence that something changed, never proof of why traffic moved.

## Critical (react now)

| # | Rule | Trigger | Action |
|---|---|---|---|
| 1 | Structured data removed | blocks existed in the baseline, none now | Restore. Eligible rich results can drop quickly. Retired types (FAQ, HowTo) are not rich-result losses. |
| 2 | Canonical changed | two different non-null values after normalisation | Confirm the new target is intended; a wrong canonical moves ranking signals to another URL. |
| 3 | Canonical removed | had a value, now null | Restore. Google will guess, often wrongly for parameter URLs. |
| 4 | noindex added | "noindex" now in meta robots (case-insensitive) | Remove if unintended; the page can leave the index within days. |
| 5 | H1 removed | one or more H1 before, none now | Restore the primary topic signal. |
| 6 | H1 rewritten | first H1 similarity ratio below 0.5 | Check it still matches the target topic. |
| 7 | Title removed | had a value, now empty | Restore; the engine will generate a poor one. |
| 8 | Status became an error | 2xx before, 4xx or 5xx now | Investigate the server or the missing page. |

## Warning (investigate within a week)

| # | Rule | Trigger |
|---|---|---|
| 9 | Title text changed | trimmed strings differ |
| 10 | Meta description changed | trimmed strings differ |
| 11 | Core Web Vitals regressed | a field p75 (LCP, INP, CLS) more than 20% worse |
| 12 | Performance score dropped | Lighthouse performance down 10 points or more |
| 13 | Open Graph removed | tags before, none now |
| 14 | Structured data modified | schema hash differs while schema still exists |

## Info (awareness)

| # | Rule | Trigger |
|---|---|---|
| 15 | Structured data added | none before, some now (validate it) |
| 16 | H2 structure changed | count or text differs |
| 17 | Content hash changed | HTML body hash differs (catch-all; read it when nothing else fired) |

## What gets stored

Title, meta description, canonical, meta robots, H1 to H3, JSON-LD blocks, Open Graph tags, optional Core Web Vitals, status code, SHA-256 of the HTML and of the schema. Storage is a local SQLite file (`~/.cache/seo-audit-kit/drift/baselines.db`). URLs are normalised before matching: lowercase scheme and host, default ports stripped, query parameters sorted, tracking parameters removed, trailing slash stripped. Queries are parameterised.

## Routing a finding to the next step

| Finding | Next step in this skill |
|---|---|
| Schema removed or modified | Validate with the structured-data method; check rich-result eligibility |
| CWV or performance regression | Section 6 of the audit (Core Web Vitals), field data first |
| Title, meta or Open Graph change | On-page review of that page |
| Canonical changed or removed, noindex added | Sections 1 and 2 of the audit (crawlability, indexability) |
| H1 or heading structure changed | Content review of that page |
| Status became an error | Full diagnosis: server logs, redirects, deploy history |

## Limits

- A baseline is one page at one moment. Capture several key templates (home, category, product or article, a form page), not only the home page.
- Dynamic values (rotating banners, timestamps) trigger rule 17; judge by the other rules.
- CWV rules need field data; a low-traffic page returns none and the rules are skipped, not passed.
