# Format: newsletter issue

For a digest, weekly roundup, deep dive or industry briefing. Curated items plus original commentary.

## Gate

```bash
python3 scripts/content_gates.py issue.md --format newsletter
```

Defaults: at least 300 words, paragraphs up to 120 words, freshness marker (the issue date in the header counts).

## Parameters

| Parameter | Options | Default |
|---|---|---|
| Structure | daily digest, weekly roundup, deep dive, industry briefing | weekly roundup |
| Audience | technical, executive, general, niche | general |
| Length | short (5 min), medium (10 min), long (15+ min) | medium |
| Series | one-off or recurring (keep the structure stable for recurring) | one-off |

## Structures

**Daily digest:** top story (one item, detailed); quick hits (3-5 brief items); one stat or quote of the day (sourced); what to watch.

**Weekly roundup:** editor's note; top stories (2-3 detailed); trends and analysis (1-2, original commentary); quick bites (4-6 brief); tools and resources (2-3); closing note.

**Deep dive:** introduction and context; background and why it matters; key developments (detailed analysis); expert perspectives (attributed); what's next; further reading.

**Industry briefing:** executive summary; market developments; company news and moves; product and technology updates; regulatory and policy changes; data and metrics; outlook.

## Item shapes

- **Featured item:** clear headline (not clickbait); 1-2 sentence hook; 2-4 paragraphs of facts and context; "Why it matters" paragraph; source link.
- **Brief item:** bold headline, 2-3 sentence summary with one takeaway, source link. The reader should get the insight without clicking.
- **Commentary:** observation, context, implication, optional takeaway; every claim backed by a linked source.

## Header and footer

```markdown
# [Newsletter name]

*[Tagline], [full date]*

This issue: [topic 1], [topic 2] and [topic 3].

...

---
*[Newsletter name] curates [topic] news with original commentary. All sources are linked inline.*
```

## Source selection

| Criterion | Rule |
|---|---|
| Recency | Mostly the last 7-30 days, against today's date (never a hardcoded year) |
| Authority | Primary sources, official announcements, established publications |
| Uniqueness | Fresh angle or underreported item |
| Relevance | Every item ties to the stated topic |
| Actionability | Prefer items the reader can use |
| Diversity | Mix news, analysis, data, resources; not one source dominating |

Five excellent items beat fifteen mediocre ones. Skip paywalled content the reader cannot open.

## Rules

- The first screen does real work: no diary filler at the top.
- Section labels only when they help scanning; emoji in headings only if the series already uses them.
- Every factual claim links to its source; every link checked; no duplicate stories.

## Citation style

Inline source links on every item.
