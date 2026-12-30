---
name: new-site-seo
description: "New site SEO from zero, in order: stack constraints, first 10 pages, pre-launch SEO check, first 28-day baseline, not indexed after launch, what not to do yet. TR: yeni site SEO, sıfırdan SEO, siteyi yeni açtım, yayın öncesi SEO."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# New Site SEO

Place a new site in one of three stages and give only the work that fits it. This is a routing method: it owns the stack list, the first 10 pages, the first baseline and the "not yet" list, and hands everything else to its sibling methods. To run the whole chain with a state file, use `/z2o-commands:seo-start`.

## When to use
- "I have an idea or a new site, where do I start with SEO?"
- The site is about to go live, or went live recently and has no usable search data yet.

## When not to use
- An established site with traffic: `seo-site-audit` workflow, or `technical-seo` for the crawl layer only.
- An existing site changes domain or URLs: `site-information-architecture` (restructure mode).

## Step 1: pick the stage from facts
Check, do not assume: ask for the URL or repository and request the home page.

| Fact | Stage |
|---|---|
| No pages exist; the stack may still be open | A. Nothing built |
| A local or staging preview exists; the public site is absent or blocked | B. Preview |
| Public and crawlable, no complete 28-day Search Console window yet | C. Live, not measured |

State the stage and the fact behind it. If earlier-stage work is missing, name the gap first.

## Stage A: nothing built
1. **Stack constraints.** Get a yes, with the feature that provides it, for all eight before the framework, CMS or host is chosen. A "no" is a reason to change the choice or a written, accepted limit.
   1. Key pages (home, product, pricing, comparison, docs) are server-rendered or static. Google still recommends this because not every bot runs JavaScript ([JavaScript SEO basics](https://developers.google.com/search/docs/crawling-indexing/javascript/javascript-seo-basics)).
   2. Title, meta description, canonical and Open Graph can be set per page.
   3. The XML sitemap is generated and picks up new pages by itself.
   4. hreflang can be output per page, if a second language is likely.
   5. Permanent (301) redirects can be set per URL without a developer release.
   6. Staging can be kept out of the index, and that setting cannot travel to production.
   7. JSON-LD can be placed in the initial HTML per template.
   8. An unknown URL returns a real 404 status, not a 200 page.
2. **Demand and topics.** Take clusters from `keyword-content-plan`. If no demand shows, plan brand and base pages only and name another channel.
3. **First 10 pages.** One table: page, page type, one target query, intent, the evidence or asset only this business has, primary action. One query belongs to one page. Usual order: home (brand query), one page per main product or service, pricing or contact, one comparison or alternative page, then guides that answer a buying question. Fewer than 10 is fine; a page with no query or no original content is cut.
4. **URLs and links.** Hand the table to `site-information-architecture`; URLs are cheap to change only now.
5. **Primary conversion.** Name one event and where it fires, so organic visits can be judged later.

## Stage B: preview exists
1. Run the launch checklist in [site-launch-qa.md](../../reklam-buyume/growth-strategy/references/site-launch-qa.md) on the preview: home plus one page per template.
2. Check that canonical, `og:image` and hreflang are absolute and use the production host, not localhost or staging.
3. Choose how staging stays private: a password is safest. Do not combine a robots.txt block with `noindex`: a blocked crawler never sees the `noindex` ([block indexing](https://developers.google.com/search/docs/crawling-indexing/block-indexing)).
4. Markup per template with `schema-markup`; a deliberate allow or block decision for AI bots with `ai-crawler-readiness`; key pages against `geo-citability`.
5. Fire the primary conversion once and confirm that analytics recorded it.
6. Deliver: blockers (launch stops), fixes for the first two weeks, checks not run.

## Stage C: live, not yet measured
1. **Launch day.** Repeat the robots, `noindex`, canonical and 404 checks on the public host. Verify the Search Console domain property and submit the sitemap; add Bing Webmaster Tools. IndexNow (see `technical-seo`) does not reach Google. Save a drift baseline with `technical-seo` for each template.
2. **First links.** Real profiles, partners and relevant directories with `offsite-seo-authority`; link every one of the first pages from the home page or a hub.
3. **Not indexed after launch.** Google says that crawling can take days to weeks and that not every URL should be indexed. Unless a key page is blocked, wait about two weeks, then group the URLs by the reason in the [page indexing report](https://support.google.com/webmasters/answer/7440203) and act per group:

   | Group | Next step |
   |---|---|
   | noindex, robots, 401/403, 5xx, 404 | Defect on a page you want: fix it, then inspect the URL |
   | Redirect, duplicate, alternate with canonical | Normal, unless a first-10 page is listed |
   | Discovered, not crawled | Sitemap entry and internal links; check server capacity |
   | Crawled, not indexed | Compare the page with what ranks: thin, duplicate or wrong intent (`page-seo-review`) |
4. **First 28-day baseline.** When 28 full days exist, record clicks, impressions, CTR and position, split into brand and non-brand; indexed count of the first 10 pages; not-indexed count per reason; organic primary conversions. Search Console offers its [branded filter](https://support.google.com/webmasters/answer/17011259) only above some impression level: otherwise split with a query filter on the brand name and its misspellings, and note that hidden queries are missing.
5. Compare the next 28 days with this baseline. Move on to `keyword-content-plan` (Search Console mode) and `seo-site-audit` when non-brand queries give enough data to choose from.

## Not yet
- No pruning, content refresh or SEO A/B tests: there is no baseline to judge them.
- No scaled template pages until the first batch is indexed.
- No bought links, no disavow file, no paid rank tracker for a site without impressions.
- No rewrites because of daily position changes, and no traffic forecast from an empty property.

The two-week wait and the 28-day window are working conventions of this method, not Google thresholds.

## Output and verification
- Stage with its fact, then at most five next actions, each with the owning method and a pass condition.
- Stage A: eight answers and the page table with no repeated query. Stage B: tested URLs with results. Stage C: baseline with dates, or the date when it can be read.
- Mark anything not measured as "not measured"; never estimate volume, traffic or indexing dates.
- Publishing, submissions to directories and account changes need the user's approval.
