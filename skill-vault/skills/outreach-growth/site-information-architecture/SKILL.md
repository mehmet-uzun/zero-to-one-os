---
name: site-information-architecture
description: "Website information architecture for SEO: page hierarchy, URL structure, navigation, breadcrumbs, hub-spoke internal linking, restructure with redirect map, programmatic and location page sets. Not XML sitemap generation. TR: site mimarisi, URL yapısı, iç link planı, yönlendirme haritası."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Site Information Architecture

Plan or restructure a site's page hierarchy, URL pattern, navigation, breadcrumbs and internal links so it is findable for users and crawlable for search engines. Owner of the hub-spoke internal link plan; keyword clusters from `keyword-content-plan` are handed here for URL and link design.

## When to use
- Planning what pages a site needs and how they connect (new site, new section).
- Navigation or URL structure is messy; users or crawlers cannot find pages.
- Restructuring a live site: new URL pattern, merged sections, redirect map, move to a new domain.
- Designing or auditing a large template page set (programmatic, comparison, integration, location pages).

## When not to use
- Generating or submitting an XML sitemap or robots rules (technical SEO).
- Choosing keywords or writing briefs: use `keyword-content-plan`.
- Single-page conversion work or structured-data authoring.

## Mode selection
| Situation | Mode |
|---|---|
| No site yet, or a new section | A. Design |
| Live site changes structure or URLs | B. Restructure (adds redirect map) |
| The domain or a subdomain changes | B, plus section 6 of the restructure reference |
| Hundreds of template pages from data | C. Scaled pages (gates first) |

## Steps
1. Gather context; ask only what is missing. If a generic marketing or brand context file exists in the project, read it first.
   - Business, audiences, top 3 site goals (conversion, organic traffic, education, support).
   - Site type: SaaS, content, e-commerce, docs, hybrid, small business, publisher, agency, local multi-location.
   - New or existing; existing URLs that must survive; the 5 most important pages; page count.
2. Mode B only: inventory first. Run `python3 scripts/sitemap_analyzer.py sitemap.xml` (add `--links links.csv` when a crawl export exists) for depth, dynamic URLs, duplicate slugs, orphans. Then follow [references/restructure-and-redirects.md](references/restructure-and-redirects.md).
3. Pick a starting template from [references/site-type-templates.md](references/site-type-templates.md) and adapt it.
4. Design the hierarchy.
   - Any important page within 3 clicks of the homepage; go as flat as the navigation stays clean; a dropdown with 20+ items needs another level.
   - Typical depth: small business 1-2 levels, SaaS and content 2-3, e-commerce and docs 3-4.
5. Design URLs.
   - Human-readable slugs, lowercase, hyphens, short but descriptive; the path mirrors the hierarchy.
   - One trailing-slash policy, one canonical host; no dates in blog URLs, no IDs, no query strings for content, no mixed parents for the same thing.
   - Breadcrumb trail matches the URL path exactly.
6. Design navigation: see [references/navigation-patterns.md](references/navigation-patterns.md).
   - Header 4-7 items, CTA rightmost, ordered by priority; mega menu 2-4 columns, no nested dropdowns.
   - Footer in themed columns; sidebar for docs and blog sections; breadcrumbs everywhere below the top level.
   - Crawlable HTML links only; navigation must not depend on JavaScript.
7. Design internal links.
   - Hub-spoke: spoke links to hub (mandatory), hub links to every spoke (mandatory), 2-3 links between related spokes, 0-1 cross-cluster.
   - No orphans; every page at least 3 inbound internal links where it matters, reachable from its hub within 2 clicks.
   - Descriptive anchor text, never "click here"; links inside body content, not only navigation; roughly 5-10 contextual links per 1000 words.
   - Header links carry the most weight, footer less, sidebar helps section authority.
8. Mode C: apply the gates in [references/scaled-pages.md](references/scaled-pages.md) before any page is generated; run `python3 scripts/url_pattern_generator.py config.json --unique-rows N` to size the URL space, then `python3 scripts/batch_uniqueness.py pages.jsonl` on the finished text before each batch is published.
9. Deliver the five parts below; add the phased plan from [references/roadmap-kpis.md](references/roadmap-kpis.md) when a strategy is requested.

## Deliverables (all five)
1. Page hierarchy as an ASCII tree with a URL at each node.
2. Visual sitemap as Mermaid `graph TD`, with subgraphs for navigation zones (templates in [references/mermaid-templates.md](references/mermaid-templates.md)); in restructures add a before/after view colour-coded new, moved, removed.
3. URL map table: page, URL, parent, nav location, priority.
4. Navigation spec: ordered header items with CTA, footer columns, sidebar, breadcrumb rules.
5. Internal linking plan: hubs and spokes, cross-section links, orphan audit, recommended links for key pages.
Mode B adds the redirect map table; Mode C adds the template spec and staged rollout.

## Verification
- Every page in the tree has exactly one parent, one URL, one nav location (or "none, reached from hub X").
- Breadcrumb path equals URL path for sample pages from every section.
- Header item count is 4-7; no important page deeper than 3 clicks; no orphan in the linking plan.
- Mode B: every old URL maps to one new URL in one hop; no chain, no loop; `../technical-seo/scripts/redirect_map_check.py` passes on staging and again live; the map lists 410 or 404 only for deliberate drops.
- Mode C: every gate in the scaled-pages table is stated pass or fail with the evidence; pages do not outnumber unique data rows.
- With a link edge export, `sitemap_analyzer.py --links` reports zero orphans and nothing deeper than 3 clicks for important pages.

## Pitfalls
- Changing URLs without redirects, or redirecting everything to the homepage.
- Changing URLs and rewriting content in one release; move first, rewrite later.
- Over-nesting (`/a/b/c/d/e`), IDs and parameters in URLs, inconsistent parents.
- Nav with 8+ top items, nav that differs page to page, footer as a link dump.
- Hubs that do not link to all their spokes; spokes that never link back.
- Scaling a template before indexation of the first batch is measured.
- Subdomains for content that should live in a subfolder.

## References
- [site-type-templates.md](references/site-type-templates.md): hierarchy, URL map and navigation per site type
- [navigation-patterns.md](references/navigation-patterns.md): header, footer, sidebar, breadcrumbs, mobile, anti-patterns
- [mermaid-templates.md](references/mermaid-templates.md): diagram templates
- [restructure-and-redirects.md](references/restructure-and-redirects.md): inventory, decisions, redirect map, rollout, checks, domain move
- [scaled-pages.md](references/scaled-pages.md) and [pseo-playbooks.md](references/pseo-playbooks.md): template page sets and gates
- [roadmap-kpis.md](references/roadmap-kpis.md): phases and KPI table
- `scripts/sitemap_analyzer.py`, `scripts/url_pattern_generator.py`: stdlib Python, both support `--demo`
- `scripts/batch_uniqueness.py`: near-duplicate and template share of a generated batch
- `evals/evals.json`: trigger and output checks

## Requirements
Python 3 standard library only, for the optional scripts (the redirect map check belongs to `technical-seo` and has its own needs). Search console indexation data is optional, used to monitor scaled rollouts.
