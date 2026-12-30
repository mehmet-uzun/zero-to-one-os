# Site launch QA (new site, redesign or migration)

Run before the launch announcement whenever the launch includes a new site, a redesign or a domain or URL migration. Record each line as pass, fail or not checked, with the URL tested. Test one page per template, sampled from the sitemap, not only the home page. A failed line marked **[block]** stops the launch; fix the others right after it.

## Indexing and redirects
- **[block]** Old-to-new URL map exists; every old URL with traffic or links returns a single 301 to its closest match (no chains, no loops, no redirect to the home page by default).
- **[block]** Staging noindex, robots blocks and password protection are removed on the live site; robots.txt and sitemap.xml are live and list only canonical 200 URLs.
- Never combine a robots.txt Disallow with noindex to keep a page out: a blocked page is not fetched, so its noindex is never read and the URL can still be indexed ([Google: block indexing](https://developers.google.com/search/docs/crawling-indexing/block-indexing)). For a page that must stay out, use noindex and leave it crawlable, or put it behind a login.
- **[block]** Canonical, og:image and hreflang URLs are absolute and use the production host, not localhost or the staging host.
- Canonical tags self-reference; one host and protocol variant wins (www or not, https only).
- **[block]** Custom 404 page returns a real 404 status and links to useful pages.

## Content and metadata
- Titles, meta descriptions and headings are unique and carried over from pages that ranked.
- Structured data validates; social preview tags and images render.
- No placeholder text, broken images or missing alt text on key pages.

## Performance and access
- Core pages load acceptably on mobile over a throttled connection; images are sized and compressed.
- Mobile layout, forms, menus and checkout work on at least one real phone.
- **[block]** TLS valid, no mixed content, security headers present.

## Tracking and conversion
- Analytics and conversion events fire once on the live domain (test a real conversion); consent banner behaves as configured.
- **[block]** Forms deliver to the right inbox or CRM and show a confirmation; a test lead arrives.
- UTM and referral parameters survive redirects.

## Launch day and after
- Rollback path and owner named; DNS TTL lowered ahead of a cutover.
- Search console and analytics properties verified for the new host; submit the sitemap. Verify Bing Webmaster Tools too; IndexNow notifies the participating engines (Bing, Yandex and others), not Google.
- Save a baseline of the key pages on launch day with `drift_baseline.py` of the technical-seo method, so later changes can be compared.
- Monitor 404s, crawl errors and traffic for two weeks and fix the highest-traffic breaks first.
- After 28 days read the field Core Web Vitals (the field data covers a rolling 28-day window); before that only lab values describe the new site.
