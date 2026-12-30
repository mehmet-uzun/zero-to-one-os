# Synthesis patterns

How to turn per-platform results into signals without inventing them.

## Pattern types

| Pattern | Definition | Detection |
|---|---|---|
| Common signal | The same claim on 3+ platforms | Same factual claim (not the same word) in independent sources |
| Conflicting signal | Platforms or threads disagree | One class positive, another negative; competing threads |
| New signal | Present in the newest items, absent from the best-ranked | Terms or names in the "newest" view but not in the "best" view |
| Pain point | Recurring complaint | "I gave up on X because", "the worst part of X", repeated bug reports |
| Excitement | Recurring enthusiasm | "just shipped", "changed how I work", a wave of tutorials |
| Gap | Expected angle no source mentions | Missing major player, missing cost angle, no failure stories |

### New-signal validation

A term found only in one platform's newest items is pre-mainstream. Found in the newest items of two or more classes, or in web coverage from the last 7 days as well, it is actively emerging.

### Gaps

State each gap with two readings: "**Notably absent:** <thing>. Could mean <reading A> or <reading B>." A missing cost angle often means early hype; missing failure stories suggests survivorship bias.

## Confidence

| Level | Requirement |
|---|---|
| High | Common signal with 3+ sources, or a conflict with 2+ sources on each side |
| Medium | 2 independent sources agree, or a strong single-platform signal |
| Low | Single source; label it "single-source signal" |

## Sentiment

Group items into themes before judging overall sentiment:

- **Supportive**: praise, adoption stories, recommendations.
- **Critical**: complaints, risks, rejections.
- **Neutral or factual**: news, announcements, how-to questions.
- **Open questions**: repeated uncertainty, disagreement without resolution.

Overall sentiment is `positive`, `negative`, `mixed` or `neutral` (for market topics the user may prefer `bullish` / `bearish`), always with a confidence level and caveats: sample bias, platform skew, thin classes, freshness. Never state sentiment for a class that was not checked.

## Coverage table

Every briefing includes:

```markdown
| Source class | Status | Queries or URLs | Items in window | Notes |
|---|---|---|---:|---|
| Forums | checked | top + new, 2 threads read | 41 | consumer voice dominant |
| Tech news community | thin | stories + comments | 3 | few builders discussing |
| Open web | checked | 3 queries, 9 pages fetched | 9 | |
| Feeds | not relevant | - | 0 | no project feed for this topic |
| Social | unavailable | - | 0 | no export, no authenticated access |
```

Status values: `checked`, `unavailable`, `thin` (fewer than about 5 relevant items), `not relevant`. A class that is not `checked` or `thin` contributes no claims, no counts and no sentiment.

## Anti-patterns

- **Same word, different claim.** "Performance" may mean latency on one platform and revenue on another; read the context before merging.
- **One loud post is not consensus.** A single top-voted post is a single-source signal.
- **No citation, no claim.** Every pattern lists the URLs that support it.
- **Averaging a controversy.** Name the disagreement and who holds each side.
- **Snippets as evidence.** Cite only pages or items actually fetched in this session.

## Output per pattern

```markdown
### <Pattern type>: <short label>  (confidence: high | medium | low)
<1-2 sentences>
Sources:
- <class>: <title> - <URL>
- <class>: <title> - <URL>
```
