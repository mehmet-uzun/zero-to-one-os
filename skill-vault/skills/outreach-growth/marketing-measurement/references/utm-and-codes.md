# UTM parameters and per-publication attribution codes

## UTM rules

| Parameter | Purpose | Convention |
|---|---|---|
| utm_source | Where the traffic comes from | Platform or list name, lowercase: `google`, `newsletter` |
| utm_medium | Kind of traffic | `cpc`, `email`, `social`, `display` |
| utm_campaign | Campaign | Short and specific: `spring_sale` |
| utm_content | Which version or placement | `hero_cta`; also carries the attribution code |
| utm_term | Paid keyword | Optional |

- Lowercase everything, one separator (underscore), no spaces: reports split `Email` and `email`.
- Never tag organic, direct or referral traffic: a tag overrides the analytics tool's own source detection.
- Document every tagged link; use the registry below instead of a spreadsheet nobody updates.
- Single-page apps and redirects strip query strings: test that the tags survive to the landing page and into analytics.

## Attribution code per publication
Give every content creator, channel and post a unique code and log it. When a conversion arrives, the code ties it to the exact publication instead of a channel average.

`scripts/utm_registry.py`:
- `build --url ... --source ... --medium ... --campaign ... --channel ... --asset ... --date ...` prints the tracked URL (code in `utm_content`) and appends a row to `utm-registry.jsonl` (code, channel, asset, date, target URL, final URL). Same channel, asset and date returns the same code.
- `validate URL` lints an existing link.
- `lookup CODE` shows the row.
- `join EXPORT.csv` merges a periodic analytics export (code, conversions, value) with the registry and reports conversions per channel and asset. Rows whose code is not in the registry are listed as unattributed, never dropped.

Call it from the publish or send step so the code exists before the link goes live. A periodic report joins the export to the registry; the unattributed share is itself a metric (how much traffic arrives with no code).
