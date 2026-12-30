# SERP Overlap Clustering

Two keywords whose top results match belong on one page; keywords with unrelated results need separate pages. Use the search engine's own ranking decisions, not text similarity.

## Procedure
1. Retrieve the top 10 organic URLs per keyword (ignore ads, snippets, People Also Ask, knowledge panels). Normalize: strip protocol, trailing slash, tracking parameters.
2. Drop ubiquitous domains (the 5 most common across the set) before counting, or weight domain-specific results higher.
3. `overlap = |urls_A intersect urls_B|`; thresholds: 7-10 same page, 4-6 same cluster, 2-3 interlink, 0-1 separate.
4. Ambiguous scores (3-4): same domains but different pages leans closer; same intent leans same cluster; a 10x volume gap suggests its own page; when unsure keep the same cluster with separate posts.

## Cost control
Full pairwise for 40 keywords is 780 comparisons. Pre-group by intent and head term (about 180), cross-check only boundary keywords, skip pairs that are long-tail variants of the same head term with the same intent, and spot-check 20 percent of skipped pairs. Cache each keyword's result for the whole session.

## Matrix format
Store a symmetric matrix (diagonal 10) next to the cluster plan so merges are auditable:
```json
{"keywords": ["a", "b", "c"], "scores": [[10, 5, 1], [5, 10, 3], [1, 3, 10]]}
```

## Data source order
Paid SERP API when approved and budgeted; otherwise web search, repeating a query and keeping the most common result set because results vary by session.

## Anti-patterns
- Clustering by text similarity or stemming alone.
- Assuming related searches share a cluster without SERP evidence.
- Ignoring SERP feature differences (local pack versus snippet means different page types).
- Treating all domains as equal.

## Scorecard after execution
Coverage (written versus planned), links per page (3 or more), orphans (0), cannibalization conflicts (0), cross-link completion (80 percent or more), skipped or incomplete topics (0).
