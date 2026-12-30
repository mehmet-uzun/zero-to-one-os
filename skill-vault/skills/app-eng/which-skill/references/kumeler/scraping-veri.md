# scraping-veri

Scraping, crawling, belge dönüştürme (markitdown vb.), veri çıkarma

| Method | Kind | Use when | How to open |
|---|---|---|---|
| `data-collection-specialist` | agent | Run a multi-step data collection pipeline end to end in a separate context: source routing, budget, collection, validation gate, delivery; fix a brittle scraper. Not for one page or one document… | read and follow `library/scraping-veri/data-collection-specialist/SKILL.md` |
| `document-action-extraction` | skill | Extract cited facts, obligations, deadlines, owners, risks and tasks from contracts, reports, forms or attachments with file and page citations; picks the authoritative version. Not meeting notes… | read and follow `library/scraping-veri/document-action-extraction/SKILL.md` |
| `document-to-markdown` | skill | Convert a local file (PDF, DOCX, PPTX, XLSX, EPUB, image, scanned page) to Markdown or lossless JSON; OCR, tables, page-cited output, RAG chunking. Not for fetching URLs or editing office files… | read and follow `library/scraping-veri/document-to-markdown/SKILL.md` |
| `site-api-reverse-engineering` | skill | Reverse engineer a site's undocumented JSON/XHR endpoints from a HAR capture: triage the API surface (methods, templated paths, status codes, auth-header presence redacted), then turn them into a… | read and follow `library/scraping-veri/site-api-reverse-engineering/SKILL.md` |
| `site-crawl` | skill | Crawl many pages of a site, blog, RSS/Atom feed, sitemap or archive politely and resumably; pagination, dedupe, incremental recrawl, backfill. Not for a single page. Siteyi tara, çok sayfa topla… | read and follow `library/scraping-veri/site-crawl/SKILL.md` |
| `structured-data-extraction` | skill | Extract fields from pages, documents or API responses into a validated CSV/JSON/JSONL dataset per a field list or JSON schema; validation, dedupe, source-aligned LLM extraction. Not SEO schema… | read and follow `library/scraping-veri/structured-data-extraction/SKILL.md` |
| `web-page-fetch` | skill | Read one URL or a few URLs the cheapest safe way: readability extract, plain HTTP, then JS rendering; one-off list from a page, forum or social post URL. Not for multi-page crawling or monitoring… | read and follow `library/scraping-veri/web-page-fetch/SKILL.md` |
| `collect-data` | command (registered) | User-invoked command /collect-data <url/file> [csv/json/md]: asks for missing target, runs robots, privacy and secret pre-checks, then hands off to the data collection specialist agent. Never… | `/z2o-commands:collect-data` (user-invoked: suggest the command to the user) |
