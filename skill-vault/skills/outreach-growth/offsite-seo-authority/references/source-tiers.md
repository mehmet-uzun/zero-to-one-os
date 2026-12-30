# Backlink data source tiers and confidence

Detect what is available before analysis and state the tier at the top of the report.

| Tier | Source | Cost | Gives | Confidence |
|---|---|---|---|---|
| 3 | Optional paid link index (API or CSV export) | paid, confirm cost first | counts, anchors, referring domains, spam signals, new/lost over time | 1.00 |
| 2 | Link export supplied by the user (any tool) | free for you | breadth, anchors, domains; no time series unless dated | 0.85 |
| 2 | Free domain-metrics API with a registration key | free tier | authority score, spam score, linking root domains, top pages | 0.85 |
| 1 | Search console Links report (owner access) | free | top linking sites, most-linked pages, top anchors (a sample, authoritative for what the engine reports) | 0.70 |
| 1 | Webmaster-tool link data for registered properties only | free | inbound links of your own verified properties; never use for arbitrary competitors | 0.70 |
| 1 | Rank-only keyed API | free tier | one rank metric plus referring-domain count, no anchors or links | 0.60 |
| 0 | Open web-graph domain ranks (quarterly public dataset) | free, no key | domain-level rank and presence only; absence means not crawled, not weak | 0.50 |
| 0 | Verification crawler (scripts/verify_backlinks.py) | free | whether a known link still exists, rel flags, anchor | 0.95 for existence |

Fallback cascade: paid index, then user export, then metrics API, then search console, then rank-only, then open web graph, always plus the verification crawler for known links. If nothing beyond tier 0 exists, say so up front and offer: connect search console, provide an export, or register for a free metrics key.

## Seven scoring factors and weights

| Factor | Weight | Best sources |
|---|---|---|
| Referring domain count | 20% | paid index, export, metrics API |
| Domain quality distribution | 20% | paid index, export, metrics API |
| Anchor text naturalness | 15% | paid index, export, metrics API, search console |
| Toxic link ratio | 20% | paid index, metrics spam score, export + verification |
| Link velocity trend | 10% | paid index or dated exports only |
| Follow/nofollow ratio | 5% | paid index, export |
| Geographic relevance | 10% | paid index, export |

Rules:
- A factor with no data is skipped and its weight redistributed proportionally across measured factors. Never give it a default value.
- Fewer than 4 measured factors: no number. Print `INSUFFICIENT DATA (X/7 factors measured)` and show only the measured factors.
- Open web graph as the only source: no number of any kind, every value reads `Not Assessed`.
- Weight each factor score by the source confidence above and print the label next to every number, for example `Export (0.85)`.
- A vendor spam score is a vendor's own scale: report the raw value with its source and apply thresholds only if the vendor documentation says so.
