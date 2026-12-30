# Restructure and Redirect Map

Use when a live site changes its hierarchy, URL pattern or section names. Goal: users and crawlers land on the right page after every move, and no inbound link equity is lost.

## 1. Inventory (before any design)

Collect every known URL from the sitemap, the CMS export, a crawl, and top landing pages from the analytics and Search Console exports. Run the analyzer on the sitemap:

```bash
python3 scripts/sitemap_analyzer.py sitemap.xml --json
```

Optional internal link edges (`from,to` CSV from a crawler export) give real inbound counts and click depth:

```bash
python3 scripts/sitemap_analyzer.py sitemap.xml --links links.csv
```

Record per URL: traffic, inbound internal links, external backlinks if known, indexed or not, keep/merge/drop decision.

## 2. Decide per URL

| Decision | Condition | Redirect |
|---|---|---|
| Keep | URL fits the new pattern | none |
| Move | Content stays, URL changes | 301 old to new |
| Merge | Two pages target the same intent | 301 weaker to stronger |
| Drop with replacement | Page retired, close topic exists | 301 to closest topic page |
| Drop without replacement | No useful target | 410, or 404 if unsure; never mass-redirect to the homepage |

## 3. Redirect map table

| Old URL | New URL | Status | Reason | Traffic (90d) | Owner check |
|---|---|---|---|---|---|

Rules:
- One hop only: point old URLs directly at the final URL; flatten chains (A to B to C becomes A to C, B to C).
- Redirect old URL to the page that answers the same intent, not the nearest parent.
- Lowercase, one trailing-slash policy, one canonical host (www or apex) and https; enforce with a single rule, not per page.
- Keep the map in version control; every row is reviewable.
- Update internal links, canonical tags, breadcrumbs and sitemap entries to the new URLs; do not rely on the redirect for internal navigation.

## 4. Rollout

1. Stage: apply the map on a staging copy, request every old URL, assert status and final location.
2. Launch redirects together with the new templates, not before.
3. Submit the new sitemap; keep the old sitemap reachable for a few weeks so crawlers discover the redirects.
4. Keep redirects for at least a year ([Google](https://developers.google.com/search/docs/crawling-indexing/site-move-with-url-changes): as long as possible), longer for URLs with external backlinks.

## 5. Verification

Check the whole map with the technical-seo script (CSV columns `old_url,new_url`; leave `new_url` empty for a deliberate drop). It finds missing, temporary, chained, looping and wrong redirects, and targets that do not return 200:

```bash
python3 ../technical-seo/scripts/redirect_map_check.py redirects.csv
```

For a single URL, anonymously, reading the delivered response:

```bash
curl -s -o /dev/null -w "%{http_code} %{redirect_url}\n" -I https://example.com/old-path
```

Check: every old URL returns 301 with the expected target in one hop; targets return 200; no redirect loops; spot-check the 20 highest-traffic old URLs by hand. In the weeks after launch watch index coverage, 404 reports and organic landing page traffic against the pre-move baseline.

## 6. Domain or host move

Sections 1 to 5 apply unchanged. Search Console adds a second step, the [Change of Address tool](https://support.google.com/webmasters/answer/9370220) (rules checked 2026-12-22):

- **When it applies:** the domain or a subdomain changes. Not for http to https, not for www versus non-www, not for a path move inside one site; redirects and canonicals carry those.
- **Before the move:** the same Google account owns the old and new properties, both at domain level (`example.com/shop/` does not qualify). Verify every variant of the old domain, www, non-www and each subdomain, including ones nobody uses.
- **Order:** redirects live and checked first, then one request per old variant. A request on the root does not move its subdomains; this was [added to the guide on 2026-06-17](https://developers.google.com/search/updates).
- **180 days** is the least time to keep the redirects, longer while Google Search still sends visits to the old URLs. It does not replace the one-year rule in section 4.
- **Old domain:** keep paying for it for at least a year, so nobody else takes over its links and visitors.
- **No chained moves:** after A to B, B cannot move on to C straight away. Choose the final domain first.
- **Scope:** small and medium sites move all URLs at once; a large site may move section by section.
- **Outside Search Console:** update canonicals, hreflang, sitemaps, structured data `@id` and `url`, ad and email links, analytics settings, business profiles, and ask the strongest linking sites to change their link.

Google gives no figure for the temporary dip, so promise none; compare with the pre-move baseline. Buying an expired domain mainly for its past rankings is [expired domain abuse](https://developers.google.com/search/docs/essentials/spam-policies#expired-domain-abuse), not a move.

## Pitfalls

- Redirecting everything to the homepage: treated as soft 404.
- Changing URLs and page content in the same release, which makes ranking changes impossible to attribute. Move first, rewrite later.
- Forgetting parameters, uppercase variants, trailing-slash variants and the www/apex pair.
- Redirect rules that depend on JavaScript; they must be HTTP-level.
