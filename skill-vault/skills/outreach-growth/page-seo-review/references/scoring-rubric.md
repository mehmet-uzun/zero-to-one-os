# Scoring rubric for one page

Internal heuristic. It evaluates on-page quality only; off-page factors (links, brand, domain strength) are roughly half of ranking ability and are not measured here. A 10 on a brand-new domain will not beat strong incumbents for competitive terms. Say this in every report.

## Weights

| Dimension | Weight | Why |
|---|---|---|
| Search intent alignment | 20% | Wrong intent will not rank whatever the quality |
| E-E-A-T signals | 20% | Quality framework used by raters |
| Content quality and depth | 20% | Does it satisfy the query better than the competition |
| On-page elements | 15% | Title, description, headings, links, images, URL |
| Structure and UX | 15% | Readability and first-screen value |
| Technical | 10% | Indexability, mobile, speed proxies, markup |

Overall = weighted average. Bands: 9 to 10 excellent, 7 to 8 good, 5 to 6 average, 3 to 4 below average, 0 to 2 poor.

## Calibration anchors (avoid the average trap)

- 2: auto-generated city page, template text, no author, no unique content, missing description, no markup, stock images.
- 5: decent post that covers the topic, adds no original insight, basic metadata, no author bio or citations.
- 8: expert guide with original data or examples, credentialed author, comprehensive coverage, correct markup, title aimed at real queries, strong internal links.
- 10: industry-defining resource with original research others cite and flawless execution.

## 1. Search intent alignment

Set the intent from the live results, never from the page. Intent types and the format that fits:

| Intent | Signals | Fitting format |
|---|---|---|
| Informational | how to, what is, guide | Guide, tutorial, explainer |
| Commercial investigation | best, vs, review, compare | Comparison, list, review |
| Transactional | buy, price, near me, order | Product or service page with a clear action |
| Navigational | brand or product name | Home or the specific product page |

| Score | Meaning |
|---|---|
| 9 to 10 | Format matches what the results reward |
| 7 to 8 | Matches, minor format issues (too thin for the depth the query wants) |
| 5 to 6 | Right topic, wrong format |
| 3 to 4 | Significant mismatch (blog post chasing "buy product") |
| 0 to 2 | Unrelated to the intent |

Also check feature alignment where the results show it: featured snippet (is the answer extractable as a definition, list or table), related questions, video, image pack, local pack.

## 2. E-E-A-T (this skill's model, trust weighted highest)

Google publishes no numeric split, only that trust is most important. Score each axis 0 to 10, then weight experience 20, expertise 25, authoritativeness 25, trust 30 when a single number is needed. Do not use an equal split.

Google's three questions first: **Who** created it (byline, bio, credentials, required for YMYL), **How** was it made (disclose process where readers would ask, especially AI assistance), **Why** does it exist (to help people, not to attract clicks).

| Axis | 9 to 10 | 5 to 6 | 0 to 2 |
|---|---|---|---|
| Experience | First-hand evidence: specifics, real data, case studies, original media | Compilation of public information | Contradicts practice, factual errors a practitioner would catch |
| Expertise | Edge cases, caveats, correct technical terms explained | Accurate but surface level | Inaccurate or misleading |
| Authoritativeness | Credentialed author, site covers the topic across pages, strong internal linking | No author or no visible credentials | None |
| Trust | Claims sourced, limits disclosed, contact info, secure, current | Some claims unsourced | Deceptive or harmful |

YMYL (health, finance, legal, safety, civic): raise the bar. A 7 on a YMYL page is effectively a failing grade; list the exact gaps.

## 3. Content quality and depth

Positive signals: clear target audience, answers the query completely, original value (analysis, data, insight), passes the last-click test (the searcher does not need another result), first-hand knowledge, appropriate depth.

Negative signals: exists to attract traffic, summarizes others without adding value, hedges without committing, outside the site's expertise, automated or mass-produced feel, promises an answer in the title and does not deliver.

Depth is judged against the real competing pages: comprehensiveness, subtopics covered, unique value, follow-up questions answered. Word-count floors by page type (home 500, service 800, post 1,500, product 300 or more) are topical coverage floors, not targets. A short page that answers fully beats a long one that does not.

Freshness: visible dates that are true, current references, working outbound links, fast-moving topics flagged when older than a year without review. Faking dates is itself a quality problem.

## 4. On-page elements

| Element | Ideal | Penalize |
|---|---|---|
| Title | About 50 to 60 characters, primary phrase early, matches intent, unique | Truncated, generic, duplicate |
| Description | 120 to 160 characters, says what the title does not, reason to click | Missing, echo of the title, stock call to action |
| H1 | Exactly one, matches intent | Missing, several, vague |
| Hierarchy | No skipped levels, descriptive | "More info", random levels |
| Internal links | Scale with length and type, descriptive anchors, inbound links exist | None, "click here", orphan page |
| External links | Sources for claims from reputable domains | No citations, spammy targets, paid links without the right rel |
| Images | See image-seo.md | Missing alt, oversized, no dimensions |
| URL | Short, readable, hyphenated, consistent | Parameters, deep nesting |

## 5. Structure and UX

Paragraphs of 2 to 4 sentences, varied sentence length, scan aids (bold phrases, lists, tables), value visible in the first screen, a visual break every 300 to 500 words on long text, a table of contents past about 1,500 words, readable on mobile without horizontal scroll. Readability grade is a quality indicator, not a ranking factor.

## 6. Technical

Indexability (robots, noindex, canonical, inspection status), mobile (viewport, tap targets, font size), speed proxies from HTML (render-blocking resources, image weight, third-party scripts, DOM size), markup (type fits the page, required properties present, checked on the rendered DOM), HTTPS and no mixed content. Core Web Vitals cannot be measured from HTML alone; flag likely causes only (huge hero image, missing dimensions, heavy scripts) and point to field data.

## Per-report rules

1. Evidence for each score, quoting the page.
2. Specific fixes only. "Improve the title" is useless; give the exact replacement and its length.
3. Ground advice in first-party data when available (position, impressions, CTR) and estimate the click gain from a better position or title honestly, marked as an estimate.
4. Compare to competitors.
5. Lead with the biggest single unlock even if smaller issues are more numerous.
