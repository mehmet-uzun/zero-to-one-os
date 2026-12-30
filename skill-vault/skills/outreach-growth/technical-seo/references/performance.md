# Core Web Vitals for search

| Metric | Good | Needs improvement | Poor |
|---|---|---|---|
| LCP (largest contentful paint) | 2.5 s or less | 2.5 to 4.0 s | over 4.0 s |
| INP (interaction to next paint) | 200 ms or less | 200 to 500 ms | over 500 ms |
| CLS (cumulative layout shift) | 0.1 or less | 0.1 to 0.25 | over 0.25 |

- A page passes a metric when the **75th percentile** of real visits is "good".
- INP replaced FID in March 2024 and FID left Chrome's field-data tools in September 2024. FID is retired: never report it. Lighthouse is a lab tool and never reported it.
- **Field data over lab data.** Use the 75th percentile field values (CrUX, or the field block of the PageSpeed API) as the verdict. Lab values are one run on one simulated device: use them to find causes, not to pass or fail a page. When a page has too little traffic for field data, fall back to lab, say so (an empty field block can also mean the API did not provide it), and report the tool version (`lighthouse_version` in the script output).
- Check the phone form factor separately; an all-devices view can hide a mobile failure.
- Only Core Web Vitals feeds ranking directly. HTTPS is a confirmed but very light signal. Page experience as a whole is guidance, not one ranking system, and relevance can win despite poor experience, so do not over-weight security headers or cosmetic page-experience items.
- The Page Experience report was removed from Search Console; monitor the Core Web Vitals and HTTPS reports instead.

## Common causes
**LCP:** unoptimised hero image (compress, modern format, preload, never lazy-load the LCP element); render-blocking CSS and JS; slow server response (time to first byte above 0.8 s; use edge caching); third-party scripts blocking render; late web fonts.
**INP:** long main-thread tasks (split below 50 ms); heavy event handlers; DOM above about 1,500 elements; third-party scripts hogging the main thread; synchronous work in handlers.
**CLS:** images and embeds without width and height; injected content above existing content; web-font swaps; ads without reserved space; late-loading elements.

## Tools
```bash
python3 <skill-dir>/scripts/pagespeed_check.py <url> --strategy mobile --json   # lab plus embedded field data
npx lighthouse <url> --output json                                          # local lab run (Node 22.19 or newer)
```
Prefer 25-week field history when available (CrUX history API) over a single snapshot. Image LCP sub-parts (time to first byte, resource load delay, resource load duration, element render delay) show where the time goes.

## Mobile and page experience checks
- Viewport meta tag and responsive CSS; no horizontal scroll.
- Touch targets: WCAG 2.2 AA asks for 24 by 24 CSS px; 48 by 48 with spacing is a comfortable guideline, not a Google requirement.
- Mobile-first indexing is complete: the phone crawler is the primary one. A mobile version is not strictly required, but the real risk is content and markup parity loss. Check equivalent primary content, robots meta, titles, descriptions, structured data and crawlable resources between versions; do not lazy-load primary content behind interaction.
- Intrusive interstitials and ad density: flag full-page interstitials, consent redirect pages, persistent blocking dialogs and heavy ad density. Small banners and standard legal dialogs are fine.
- Keep key content visible on load, not behind tabs or accordions; do not hijack scroll; preserve URL hash fragments.
