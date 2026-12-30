# Scaled Pages: Programmatic and Location Sets

Template pages generated from a dataset (for example "[service] in [city]", "[tool] vs [tool]", "[product] for [audience]") are URL and internal-link architecture at volume. The line between a useful set and a doorway set is unique value per page. The 12 playbook patterns are in [pseo-playbooks.md](pseo-playbooks.md).

## 1. Data defensibility (pick the strongest source you have)

1. Proprietary: you created it.
2. Product-derived: from your own users or usage.
3. User-generated: your community.
4. Licensed: exclusive access.
5. Public: anyone can use it; weakest, needs heavy added analysis.

## 2. Playbook choice by asset

| If you have | Consider |
|---|---|
| Proprietary data | Directories, Profiles, Stats |
| Product with integrations | Integrations |
| Design or creative product | Templates, Examples |
| Multi-segment audience | Personas |
| Local presence | Locations |
| Utility or tool | Conversions |
| Expertise content | Glossary, Curation |
| Competitor landscape | Comparisons (fairness rules: cited claims, "as of" date on prices, disclose own product, acknowledge competitor strengths) |

Layering is fine ("best coworking spaces in [city]") if every layer adds data.

## 3. Pass/fail gates (apply before building)

| Gate | Rule | Action on fail |
|---|---|---|
| Demand | The query pattern has distributed demand across the variable values | Drop the pattern or cut variables to values with demand |
| Unique data | Each page has data or analysis that no sibling has | Do not generate that page; merge into an aggregate page |
| Swap test | Replace the city or entity name: if the text still reads true, it is a doorway page | Rewrite with local or entity-specific content or stop |
| Standalone value | Would the page be worth publishing if no sibling existed | Cut it |
| Body uniqueness | Share of the page text that its closest sibling does not have, boilerplate included (measured by `batch_uniqueness.py`) | Below 30 percent: hard stop. Below 40 percent: warning, fix before launch |
| Metadata uniqueness | One generated title and description shape across the set | Score the set, not only the body; a uniform metadata template fails the gate regardless of body uniqueness |
| Volume | 100+ pages not reviewed: warn and require a content audit. 500+ pages, or under 30 percent unique: stop and get explicit user approval | Do not continue without a written yes |
| Location sets | 30+ location pages: require 60 percent unique content. 50+: stop until the user justifies the set | Same |
| Empty combinations | Variable combinations with no data | Do not generate, or noindex |
| Live inventory | Listing pages (category x city) hold a minimum number of live items; 5 to 10 is a working value | Do not generate; send the visitor to the parent category or the wider area |

The percentages and counts are this library's working rules, not search engine limits. The policy behind them is [scaled content abuse](https://developers.google.com/search/docs/essentials/spam-policies): many pages made mainly to manipulate rankings, however they were produced.

Cartesian explosion: if template variables yield more pages than you have unique data rows, cut variables until pages equal defensible rows. Run the generator:

```bash
python3 scripts/url_pattern_generator.py config.json --unique-rows 120
```

Then measure the finished text before each batch goes out. Input is JSONL (`url`, `title`, `h1`, `body`, optional `vars`) or a folder of rendered HTML; put the template values in `vars` to run the swap test, add `--location` for location sets. Exit 1 is a hard stop:

```bash
python3 scripts/batch_uniqueness.py pages.jsonl --location
```

### Inventory-driven sets (marketplace, job board, listings)

- Publish supply pages (seller, item, job) before the demand pages that list them; an empty listing page is thin by definition.
- One canonical URL per item, however many categories show it.
- Retire expired items on purpose: closest live listing if one answers the same need, otherwise 404 or 410, and out of the sitemap.
- Jobs: an expired job must carry a past `validThrough`, return 404 or 410, or lose its `JobPosting` markup; leaving it live risks a manual action. Google recommends the Indexing API over sitemaps for job URLs, plus a sitemap for the whole site ([JobPosting](https://developers.google.com/search/docs/appearance/structured-data/job-posting)).

## 4. Staged rollout

1. Build a template spec: fields, content blocks (static versus per-page), conditional sections, internal link rules, indexation rules, schema, canonical rule.
2. Human-review a 5 to 10 percent sample.
3. Publish 50 to 100 pages. Wait 2 to 4 weeks. Measure how many are indexed.
4. Treat a high count of "crawled or discovered, not indexed" as the failure signal. Fix the template before adding more.
5. Scale in batches, re-measuring each time.

## 5. Architecture rules for the set

- Subfolder, not subdomain: `/templates/resume/`, not `templates.example.com/resume/`.
- Hub per category links to every child; each child links back to its hub and to 3 to 5 related siblings by shared attribute.
- Every page reachable within 3 clicks; no orphans; breadcrumbs mirror the URL.
- Slugs lowercase, hyphenated, derived from data, unique, under 100 characters; no query parameters for primary content.
- Self-referencing canonical on every page; filter and sort variants canonical to the base; if a manual page overlaps a generated one, the manual page wins.
- Sitemaps split per page type, at most 50,000 URLs or 50 MB each, `lastmod` from the real data update date, noindexed pages excluded.
- Content must be in the delivered HTML, not client-rendered only.
- Symmetric patterns ("A vs B" and "B vs A") produce one page, not two.

## 6. Safe versus risky at scale

Safe: integration pages with real setup detail, template or tool pages with usable downloads, glossary entries of 200+ words with examples, product pages with unique specs, data pages with per-record statistics.

Risky: location pages with only the city swapped, "best X for [industry]" with no industry-specific value, "[competitor] alternative" without real comparison data, unreviewed machine-generated pages, pages where more than 60 percent is shared boilerplate. Third-party or hosted generated content on your domain is also a policy risk (site reputation abuse).

## 7. Local pages: what makes them unique

Local landmarks and areas served, services actually offered there, local staff, location-specific testimonials, local FAQs, embedded map, click-to-call. Primary location pages: about 600 words and 60 percent or more unique; service-area pages: about 500 words and 40 percent or more. Each location carries its own LocalBusiness JSON-LD with a distinct `@id`, and a crawlable URL (server-rendered).

## 8. Launch checklist

- [ ] Each page passes the swap and standalone tests; `batch_uniqueness.py` reports no stop
- [ ] Unique titles, meta descriptions, H1 per page
- [ ] Heading structure valid, schema in place, page speed acceptable
- [ ] In the right sitemap, crawlable, no conflicting noindex
- [ ] Hub and sibling links in place, no orphans
- [ ] Monitoring set: indexation rate, rankings, traffic, engagement, conversions; watch for thin-content warnings, ranking drops, manual actions, crawl errors

## 9. Pitfalls

- Generating pages for queries nobody searches.
- Thin pages from combinations with no data.
- Cannibalization between generated pages and hand-written ones.
- Poor or stale data; the page ages with the dataset.
- Scaling before indexation is measured.
