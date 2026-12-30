---
name: keyword-content-plan
description: "Decide what to target: keyword research from a seed or search console data, SERP-overlap clustering, cannibalization, content calendar, striking-distance and decaying page refresh list, content brief. TR: anahtar kelime araştırması, kümeleme, yamyamlık, içerik takvimi, içerik brifi."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Keyword and Content Plan

Decide what to target and what to write: from a seed or real query data to source-labelled opportunities, SERP-overlap clusters, a keyword-to-page map, a calendar, and a brief for one chosen topic. Planning only; article production and URL or navigation design are out of scope.

## When to use
- Starting a content strategy, entering a topic, or asking "what should we write next".
- Clustering a keyword list, finding cannibalization, mapping keywords to existing or new pages.
- Building a dated calendar or a refresh list from search console data.
- Writing a content brief or outline for one keyword or URL.

## When not to use
- Writing the article itself.
- Hub-spoke URL structure, navigation and internal link design: hand the clusters to `site-information-architecture`.
- Technical audits or structured data.

## Mode selection
| Input | Mode |
|---|---|
| Seed topic, niche, competitor | 1. Research |
| Keyword list, query export | 2. Cluster and map |
| Search console export or connector | 3. Plan (calendar and refresh) |
| One keyword or URL | 4. Brief |
Modes chain: Research, then Cluster, then Plan, then Brief.

## Steps
Run Step 0 first, then the mode or modes selected above.

### Step 0: data access (always first)
1. Say which data layers are available: web search only, user-supplied CSV export, search console connector, paid keyword or SERP API. Tell the user which modes that allows.
2. Label every number with its source: `tool`, `user`, or `estimate`. A metric that did not come back is written `unknown`, never invented.
3. Search console caveats: query rows omit anonymized low-volume traffic, so treat totals as site totals only when the export says they are complete; the web table stops at 1,000 rows; impressions, CTR and position were logged wrongly from 2025-05-13 to 2026-04-27 while clicks were not affected ([anomalies](https://support.google.com/webmasters/answer/6211453)), so compare clicks only across that range.
4. Paid APIs: estimate query count and cost before the run, get a yes, and reuse results of the same query within 30 days instead of buying again. Ask before saving or tagging anything in an external tool.
5. Data source: when an OpenSEO MCP server is connected, take volume, difficulty, intent, CPC and SERP rows from its tools (`research_keywords`, `get_keyword_metrics`, `get_ranked_keywords`, `get_serp_results`; search console rows via `get_search_console_performance`) and label each number `tool: <tool name>`. Those four are paid, `get_*` ones included: show the estimated cost and get a yes as in item 4, and check `list_saved_keywords` before buying again. Not connected: use the layers above.

6. Several languages or countries: fix country and language per list first, then follow "More than one language or country" below.

### Mode 1: Research
1. Start with real demand if search console data exists: queries at position 5-20 with enough impressions (for example 50+) are striking distance; add difficulty and intent to them before any broad discovery.
2. Otherwise expand the seed to 30-50 variants: related searches, People Also Ask, question forms, modifiers (best, vs, alternative, for beginners, tools, template, checklist, pricing, review), deduplicated. Write seeds in the customer's words, not product names. If suggestions and top results mostly mean something else, rename the term and check again.
   - Site searches with no result (GA4 `view_search_results`, `search_term`) are topic candidates.
   - If no product line shows any demand, say "search demand has not formed": plan only brand and base pages and name other channels. A suggestion is a signal, never a volume.
3. Classify intent: informational, commercial, transactional, navigational. Drop navigational keywords from clustering.
4. Score without tools: `opportunity = (volume x intent value) / difficulty`, intent value 1 informational, 2 commercial, 3 transactional. With no volume data, rank by intent and business fit and say so.
5. Flag GEO-likely patterns: definitions, comparisons, "best X", how-to, factual short-answer queries.
6. Prioritize by business fit, clear intent, reachable difficulty and SERP plausibility, not volume alone. Impact times Confidence works as a second ranking: impact from volume, value, funnel stage and trend; confidence from difficulty, current position and topical authority.
7. Output a shortlist ("target now") and a longer table; columns: keyword, intent, volume, difficulty, source, page to make.

### Mode 2: Cluster and map
1. Remove duplicates, off-strategy and navigational terms. Under 10 usable terms: no clustering, give a simple map.
2. Pre-group by intent and head term to cut comparisons. Compare SERPs only within groups plus boundary keywords; assume 4-6 overlap for long-tail variants of the same head term with the same intent and spot-check about 20 percent. Details in [references/serp-overlap.md](references/serp-overlap.md).
3. Apply the overlap threshold on shared URLs in the top 10 organic results:

| Shared | Relationship | Action |
|---|---|---|
| 7-10 | Same page | Merge; highest-volume keyword is primary |
| 4-6 | Same cluster | Group under one cluster, often separate posts |
| 2-3 | Interlink | Adjacent clusters, add cross-links |
| 0-1 | Separate | Different cluster or exclude |

Text similarity never decides alone; SERP intent wins. Different SERP formats (local pack versus snippet) mean different page types.
4. Assign every cluster to a bucket: existing page, new page, or do-not-target / later. Without URL data label targets "proposed".
5. Cannibalization: report only from real query-to-page data (one query splitting impressions across several URLs). Show query, competing URLs, which to keep.
6. Pre-delivery checklist: no two pages share a primary keyword; no orphan topic; every cluster has a bucket; spokes have at least 4 overlap with cluster peers; page type matches intent.
7. Hand cluster, hub and spoke candidates to `site-information-architecture` for URLs and the link matrix.

### Mode 3: Plan
Needs search console data; with fewer than 50 query-page rows or none, stop and say the plan would be speculation.
1. Classify rows into buckets. `python3 scripts/gsc_mine.py export.csv --brand "<brand terms>"` computes A, C and E from a CSV (E needs query x page rows from the API or a connector); add `--previous old.csv` for the click change between two equal periods. Judge intent, B and D yourself:
   - A. Striking distance: position 5-20, 100+ impressions in 90 days, informational. Refresh or targeted new page.
   - B. Unanswered intent: relevant informational query, no page ranks within 20.
   - C. CTR underperformers: position 1-10, 500+ impressions, CTR under half the expected for that position. Becomes a refresh task (title and description rewrite), not new content.
   - D. Related expansions: 2-4 related queries per A or B item become H2 sections of that page, not separate entries.
   - E. Cannibalization: planning blocker; pick a canonical page before scheduling anything.
2. Score: `clickPotential = projectedImpressions x (target CTR at position 3 - current CTR)`; use about 0.10 for the target and 0 current CTR if the site does not rank.
3. Cap at 12 topics for a 3-month plan; one item per week, highest potential first.
4. Entry fields: id, working title (hook-driven, not a bare keyword), primary and secondary keywords, intent, type (new, refresh), bucket, date, priority, current position, impressions, current CTR, one-sentence rationale, refresh target URL. Everything is `planned`; the planner never marks anything ready to publish.
5. Merge with an existing calendar: keep in-progress and published entries, drop new duplicates by primary keyword.
6. Quality gate, refuse to ship when: fewer than 50 rows, bare-keyword titles, two entries share a primary keyword, or an unresolved cannibalization warning exists.
7. Closed loop for decay and refresh: prioritize by Impact times Confidence; after a change, read results in a window by change type (content refresh 7, 14, 28, 56 days; new content 14, 28, 56, 90; technical fix daily for 7 days then 28), track confounders (seasonality, indexing lag, campaigns, tracking changes, search algorithm updates), then decide promote, keep testing, roll back, or unproven. Control pages, decay types, the refresh, merge or retire decision and planning around Discover are in [references/closed-loop.md](references/closed-loop.md). A site-wide fall with no known cause goes to `organic-traffic-drop` first.

### Mode 4: Brief
1. Improve mode (URL given): fetch the page, list what to keep, strengthen, add; do not recommend a full rewrite when targeted fixes win. New mode: build from scratch.
2. Read the site's sitemap or homepage. Relevance rule: drop any heading or topic the site cannot credibly deliver. Hub or category pages must cover every real child page or category, no invented ones.
3. Analyse the top 5 real competitors (skip encyclopedias, forums, marketplaces, directories, social). Score each on depth, formatting, SEO and UX, 10 each, 40 total. Find topic, depth and quality gaps; rank gaps by impact times advantage over effort.
4. Classify intent and the SERP format that is rewarded.
5. Produce the brief using [references/brief-template.md](references/brief-template.md). Mandatory: a concrete information-gain section (own data, case outcomes, first-hand experience, original framework; "more detail" does not count).
6. Comparison or alternatives pages: cite every competitor claim, date pricing ("as of"), disclose your own product, acknowledge competitor strengths.
7. Output hygiene: no tool, method or person names in the brief; write for the writer.

### More than one language or country
Applies to every mode. Market decisions belong to `international-seo`.
- Do not translate a keyword list. Each language gets its own seeds, SERPs and clusters; languages are matched at topic level only.
- Measure SERP overlap with the target country and language set. A result page from Spain does not stand in for Mexico; one language with two countries is two lists.
- Group spelling variants for research, publish the correct spelling: with and without accents, inflected forms with their stem (Turkish), compounds searched whole (German).
- Turkish lists only: fold İ to i and I to ı before lowercasing. Applied to other languages it corrupts words.
- Arabic: folding أ/إ/ا, ي/ى and ة/ه, and tracking standard and dialect terms apart, is working practice, not a Google rule.
- Label every row with language and country; never add volumes across markets into one number.

## Verification
- Every number carries a source label; missing metrics read `unknown`.
- Cluster table has the shared-URL evidence for merges and splits; each cluster has a bucket.
- Calendar passes the Mode 3 quality gate; no duplicate primary keywords; no entry marked ready.
- Brief passes the relevance rule (each heading maps to a real offering or page) and contains an information-gain section.
- Costly or external actions (paid API, saving tags) had an explicit yes.

## Pitfalls
- Clustering on word similarity or stemming.
- Treating a partial query export as site totals.
- Planning from thin data, or planning around an unresolved cannibalization.
- Chasing the largest volume instead of fit and reachable difficulty.
- Over-clustering tiny lists; scheduling dozens of items that become shelfware.
- Copying competitor structure for topics the site does not offer.
- Reading a ranking change without checking confounders.

## References
- [serp-overlap.md](references/serp-overlap.md): overlap method, skip rules, caching, anti-patterns
- [brief-template.md](references/brief-template.md): brief and outline layout, meta and keyword placement rules
- [closed-loop.md](references/closed-loop.md): read windows, decision record, control pages, content decay
- `scripts/gsc_mine.py`: buckets A, C, E and two-period click change from a CSV export (stdlib, no network)
- `evals/evals.json`: trigger and output checks

## Requirements
Web search for SERP checks. Optional: search console export (CSV) or connector, paid keyword or SERP API (cost estimate and approval first). All free paths work with manual or user-supplied data.
