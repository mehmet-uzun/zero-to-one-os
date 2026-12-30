# Backlink quality: toxic patterns, anchors, velocity, disavow

All thresholds are review heuristics, not search-engine rules. Label them that way in reports.

## Toxic and spam patterns (30)

Definite spam (flag):
1. Source page with 10,000+ outbound links
2. Source domain with no indexed pages
3. Domain registered under 30 days ago with 100+ outbound links
4. Exact-match anchor from 5+ unrelated domains
5. Doorway or keyword-stuffed thin pages
6. Hacked sites carrying injected pharma or casino links
7. Known link networks (private blog networks)
8. Site-wide footer or sidebar links from unrelated domains
9. Auto-generated or spun content
10. Domains with a known manual penalty

Likely spam (manual review):
11. Over 90% outbound link ratio
12. Language mismatch between source and target with no reason
13. Expired or auctioned domains repurposed for linking
14. Pages with over 50 outbound links
15. Parked domains with no real traffic
16. Reciprocal patterns across 10+ domains
17. Thin web 2.0 properties
18. Article directories
19. Low-quality guest post networks
20. Unrelated niches

Monitor:
21. Social bookmarking at scale
22. Forum profile links (not discussion posts)
23. Press release syndication networks
24. Coupon or deal aggregators
25. Generic directories (not industry specific)
26. Hidden or invisible anchor text
27. Cloaked content
28. Thin affiliate content
29. Comment links without editorial context
30. Nofollow-only domains (limited value, not harmful)

## Anchor text benchmarks (share of anchors)

| Business type | Branded | Naked URL | Generic | Exact match | Partial match |
|---|---|---|---|---|---|
| Software | 40-55% | 15-20% | 10-15% | 3-8% | 10-15% |
| E-commerce | 35-45% | 15-25% | 10-15% | 5-10% | 10-20% |
| Local service | 45-60% | 10-15% | 15-20% | 5-10% | 5-10% |
| Publisher | 30-40% | 20-30% | 10-15% | 3-8% | 10-20% |
| Agency | 40-50% | 15-20% | 10-15% | 5-10% | 10-15% |

Flag exact-match above 15% and branded below 15% as an over-optimization signal for manual review.

## Profile scoring bands

| Metric | Good | Warning | Critical |
|---|---|---|---|
| Referring domains | >100 | 20-100 | <20 |
| Follow ratio | >60% | 40-60% | <40% |
| Concentration | no domain >5% | one domain >10% | one domain >25% |
| Trend | growing or stable | slow decline | >20% drop per quarter |

Small or new sites legitimately have under 20 referring domains: say so instead of calling it a defect.

## Link velocity red flags (needs dated data)

| Pattern | Meaning | Action |
|---|---|---|
| 10x normal new links in a week | possible negative SEO | record the sources with dates and monitor; it becomes disavow evidence only if the decision below is met |
| 50%+ links lost in a month | penalty or site change | check manual actions, verify with verify_backlinks.py |
| no new links for 3+ months | content not earning links | review content and outreach |
| all new links from one TLD or country | coordinated building | diversify |

Free sources give point-in-time snapshots only; velocity needs a paid index or repeated exports.

## Disavow decision

Disavow only when both conditions in [Google's help page](https://support.google.com/webmasters/answer/2648487) hold: a considerable number of spammy, artificial or low-quality links point to the site, **and** they caused a manual action or likely will. Most sites do not need the tool.

- Negative SEO, link farms and networks are evidence for the two conditions, not separate triggers.
- A toxic share above 10% of a measured profile is this skill's flag for manual review, never a disavow decision.
- Order: ask the linking sites to remove the links, then disavow what could not be removed.

Do not disavow: low-quality links the search engine most likely ignores, nofollow links, legitimate low-authority sites, fewer than 2% spam links.

File format (one entry per line, UTF-8 text):
```
# Reviewed YYYY-MM-DD, total domains: N
domain:spam-example-one.test
domain:link-farm-example-two.test
```
Limits: 2 MB and 100,000 lines including comments and blanks; whole domains or single URLs, no subpaths; Domain properties are not supported, so upload per URL-prefix property. A new upload **replaces** the old list: download the current file and merge first. One wrong `domain:` line also drops that site's good links.

Prefer `domain:` entries. Keep the evidence (source URL, pattern number) next to the decision in the report, not in the file.
