# Framework templates for coded crawls

Use only when the stdlib script is not enough (very large sites, custom parsing, many sessions). Pin the version you verified (`pip install "scrapling==<version>"`); no proxy rotation or stealth sessions here. Examples follow the Scrapling spider API; check the installed version's docs before copying.

## Rule-based link following
```python
from scrapling.spiders import CrawlSpider, CrawlRule, LinkExtractor

class BlogCrawler(CrawlSpider):
    name = "blog"
    start_urls = ["https://example.com"]
    robots_txt_obey = True            # Disallow, Crawl-delay, Request-rate
    autothrottle_enabled = True       # adaptive delay per domain, backs off when blocked
    concurrent_requests = 1           # keep sequential per host

    def rules(self):
        return [
            CrawlRule(LinkExtractor(allow=r"/posts/"), callback=self.parse_post),
            CrawlRule(LinkExtractor(allow=r"/page/\d+/")),   # pagination, no callback
        ]

    async def parse_post(self, response):
        yield {"title": response.css("h1::text").get(), "url": response.url}

BlogCrawler(crawldir="./crawl_data").start()   # Ctrl+C pauses; same crawldir resumes
```

## Sitemap-driven
```python
from scrapling.spiders import SitemapSpider, CrawlRule, LinkExtractor

class Sm(SitemapSpider):
    name = "sm"
    sitemap_urls = ["https://example.com/robots.txt"]   # Sitemap: lines are discovered
    sitemap_follow = LinkExtractor(allow=r"/posts-sitemap-\d+\.xml")   # which child sitemaps to open
    def rules(self):
        return [CrawlRule(LinkExtractor(allow=r"/posts/"), callback=self.parse_post)]
    async def parse_post(self, response):
        yield {"title": response.css("h1::text").get()}
```

## Feeds
`XMLFeedSpider` (set `itertag`, override `parse_node`) for RSS, Atom and product feeds; `CSVFeedSpider` (override `parse_row`; `headers`, `delimiter`, `quotechar` for odd feeds). Both decompress gzip with bounds.

## Notes
- `download_delay` is a fixed guess; prefer autothrottle.
- `development_mode = True` caches responses on disk while you iterate on `parse()`; it must be off when delivering.
- Checkpoints store pending requests and seen fingerprints; resume with the same `crawldir`.
- Platform-specific templates (store JSON APIs) are optional and only for public catalogs.
- Cost: a framework adds installs and a browser dependency only if you also enable browser sessions; the plain HTTP session needs neither.
