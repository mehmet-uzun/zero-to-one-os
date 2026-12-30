# GEO audit rubric

Internal heuristic. Google publishes no numeric weights for any of this; say so in the report.

## Gates (before scoring)

| Gate | Check | If it fails |
|---|---|---|
| Indexable and snippet-eligible | No `noindex`, not blocked, canonical points to itself or an intended target, no `nosnippet` on the main text | Stop scoring. Lead the report with the blocker |
| Server-rendered main content | Compare raw HTML text to rendered text. Under about 500 visible characters in raw HTML on a content page means a client-rendered shell | Flag and hand off to `ai-crawler-readiness`. Do not score an empty shell |
| YMYL | Health, finance, legal, safety, civic topics | Apply the YMYL thresholds below |
| Fabrication scan | Stats without sources, quotes without a named person and publication, invented experts | Hard fail: no score, report the findings |

## Pillars (100 points)

### 1. Evidence density (35)

| Signal | Target |
|---|---|
| Numbers with units, dated | 5 or more per article, each traceable |
| External citations | 1 per 500 words, from 3 or more source types (primary study, official data, named publication, first-party data) |
| Direct quotes | 2 or more, verbatim, from named real people with role |
| Named entities | 3 or more with full names and roles |
| First-party data | At least one original figure, method or framework |

Citations without a URL the reader can open do not count.

### 2. Structure and position (25)

| Signal | Target |
|---|---|
| Direct answer in the first 150 words, first sentence under the H1 | Required |
| Position-weighted view | Earlier sentences count more. A reader who sees only the first 150 words must leave with the answer |
| Heading hierarchy | One H1, no skipped levels, headings that read like the questions people ask |
| Tables for comparisons, numbered lists for procedures | When the content type needs them |
| Paragraphs | 2 to 4 sentences, one idea each |
| Self-contained answer passages | Extractable without surrounding context. 130 to 170 words is a third-party readability heuristic, not a Google rule, and Google says chunking for AI is unnecessary. Use as a sanity check only |
| Visible Q and A section | Only where real questions exist. Not a schema lever |

### 3. Authority (25)

| Signal | Target |
|---|---|
| Byline | Real name, role, short bio with relevant credentials (verifiable) |
| Entity links | Real profile links for the author and organization where they exist |
| Freshness | Visible published and updated dates that are true. Stale content on fast-moving topics loses ground; set a refresh schedule instead of faking dates |
| Methodology | Sample sizes, criteria, dates disclosed for any original data |
| Limitations | Stated honestly |
| First-hand experience markers | "We tested", "our analysis of N" supported by something checkable |

Apply Google's Who, How, Why test: who created it, how it was created (disclose AI assistance where readers would ask), why it exists (to help people, not to catch clicks).

### 4. Crawl and render (15)

Keep this short here; the full audit lives in `ai-crawler-readiness`.

| Signal | Target |
|---|---|
| Main content in server HTML | Required |
| Search and citation crawlers not blocked in robots.txt or at the CDN or WAF | Required. Training crawlers are a licensing choice, not a visibility signal |
| Canonical, HTTPS, working internal links | Required |
| `llms.txt` | Report presence only. Zero weight |

## Vetoes (cap the score at 60)

1. Self-contradictory data on the page.
2. Title and content intent mismatch (clickbait).
3. No identifiable author or first-party identity on content that needs one.
4. A search or citation crawler is blocked (not merely a training crawler).
5. YMYL content without a qualified byline or required disclaimer.

Hard fail (no score): fabricated citations, statistics, quotes or expert names.

## YMYL thresholds

Composite below the threshold means: no aggressive optimize mode, add a qualified reviewer byline and a standard disclaimer, and require primary-source citations for every health, finance or legal claim.

| Area | Minimum composite | Critical signals |
|---|---|---|
| Health | 85 | Qualified reviewer byline, primary or peer-reviewed sources, regulator disclosure where relevant |
| Finance | 85 | Credentialed author, "not investment advice" style disclaimer, dated examples |
| Legal | 85 | Jurisdiction stated, attorney bio, "not legal advice" disclaimer |
| Other topics | 70 | Normal pillar targets |

## Score bands

| Score | Meaning |
|---|---|
| 80 to 100 | Well positioned. Iterate with per-engine moves |
| 60 to 79 | Solid base, 1 to 3 high-leverage gaps |
| 40 to 59 | Structural fixes before per-engine work pays off |
| 0 to 39 | Rewrite from an outline |

## Item scoring

Pass = full points, partial = half, fail = zero. Report each item with a short note and the exact location in the text. Never assign a pillar score without quoting what earned it.

## Two Google surfaces

Report AI Overviews and AI Mode separately. For AI Overviews, classic ranking strength matters most. For AI Mode, add freshness, entity clarity and citable passages from pages that do not rank in the top few positions. Give a number for either only if measured (see measurement-panel.md); otherwise write "qualitative, not measured".
