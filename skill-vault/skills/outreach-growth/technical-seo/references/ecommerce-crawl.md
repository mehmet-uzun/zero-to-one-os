# Crawl budget leaks on stores and large catalogues

Filter, sort and pagination URLs are the largest crawl and index leak on most stores. Quantify before recommending.

1. Count parameter URLs the engine can reach: from the sitemap, internal links, and (when available) Search Console's "crawled, currently not indexed" and "duplicate" buckets. Estimate the explosion: (values per filter) multiplied across filters.
2. Decide per facet whether it should be in search at all (https://developers.google.com/crawling/docs/faceted-navigation):
   - **Not wanted in search:** stop the crawl. Disallow the filter parameters in robots.txt and keep item pages and the unfiltered listing open, or put the filter after `#`.
   - **Wanted (real demand, unique content):** `&` between parameters, one fixed order, no repeated filters, self-canonical, crawlable link, and a 404 on the same URL for empty or nonsensical combinations.
   - Canonical to the clean category and `nofollow` on filter links are the weaker options over time.
   - `noindex` needs a crawl to be seen, so it does not save crawl budget. For URLs already indexed: let `noindex` be crawled first, add the Disallow after they drop out (working rule).
   - Never combine Disallow with `noindex` or canonical on one URL: a blocked page's tags are not read.
3. Pagination: crawlable `<a href>` links to each page and a self-referencing canonical per page (rel next/prev is no longer used); load-more and infinite scroll need paginated URLs behind them.
4. Out-of-stock products: keep the page and mark availability when the product has rankings or will return; 301 permanently discontinued products to the closest category or replacement. Do not 404 a ranking product that will restock.
5. Report as a number: "N parameter URLs reachable, M of them in the sitemap, K indexed", plus the fix and the template it applies to.

## Internal search and user content
- Internal search result pages: Disallow by default (our preference, same reasoning as facets); build a real landing page for a query with demand.
- Content from new or untrusted users starts `noindex`, and its links carry `rel="ugc"` or `nofollow`; open it once the author has a reputation (https://developers.google.com/search/docs/monitor-debug/prevent-abuse).
- Alert on a sudden jump in newly public, indexable URLs: it is the usual first sign of spam or a facet leak.
