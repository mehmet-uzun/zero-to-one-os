# Platform endpoints and limits

Example public endpoints for each source class. They need no key, but they are rate-limited per IP and their formats can change: if a call returns an unexpected shape, report the class as `unavailable` rather than guessing.

## Forums (community discussion)

Public search JSON of a large link-and-comment forum:

```
https://www.reddit.com/search.json?q=<topic>&sort=top&t=<forum_t>&limit=50
https://www.reddit.com/search.json?q=<topic>&sort=new&t=<forum_t>&limit=50
https://www.reddit.com/r/<community>/search.json?q=<topic>&restrict_sr=1&sort=top&t=<forum_t>
<post permalink>.json?limit=20&sort=top          (top comments of one thread)
```

- `t` is a coarse bucket (`day|week|month|year|all`); `window.py` picks the smallest bucket that covers the window. Drop items whose `created_utc` is before `cutoff_unix`.
- Read `score`, `num_comments`, `subreddit`, `permalink`, `created_utc`, `title`, `selftext`.
- Send a descriptive User-Agent. If blocked: try `raw_json=1`, then a community-restricted search, then mark the class `unavailable`.

## Tech news community (stories and comments)

Public search API of a technology link aggregator:

```
https://hn.algolia.com/api/v1/search?query=<topic>&tags=story&numericFilters=created_at_i><news_created_after>
https://hn.algolia.com/api/v1/search?query=<topic>&tags=comment&numericFilters=created_at_i><news_created_after>
https://hn.algolia.com/api/v1/search_by_date?query=<topic>&tags=story&numericFilters=created_at_i><news_created_after>
```

- `search` ranks by relevance and points (the "best" view); `search_by_date` is the "newest" view.
- Read `title`, `url`, `points`, `num_comments`, `objectID` (discussion link `https://news.ycombinator.com/item?id=<objectID>`), `created_at`.
- Empty result: drop uncommon words from the query. As a last resort drop the time filter and label those items "outside window".

## Open web

Use the built-in web search and fetch tools (the web-search method covers provider choice and fallbacks). Query rotation with the `web_after` date:

```
"<topic>" after:<web_after>                                  news and announcements
"<topic>" review OR "hands-on" after:<web_after>             reviews
"<topic>" problems OR complaints OR "worth it" after:<web_after>   honest opinion
```

Fetch the top 3-5 results per query before citing any of them. A timed-out fetch is used as far as it loaded and marked `truncated`.

## Feeds

RSS or Atom feeds of the publications, project blogs or release pages that matter for the topic. Use the feed reader of the web-search method, keep entries whose published date is inside the window, and treat each entry as a source of its publisher's tier.

## Social platforms (optional)

In priority order:

1. A user-supplied JSON export: `python3 scripts/audit_log.py import --session S --input export.json --platform social --since <cutoff_iso> --until <reference>`. No network call; rows are normalized, window-filtered and deduplicated by post id; the audit keeps only the file name and SHA-256.
2. An official API the user has already authenticated in this environment (usually paid; never required).
3. Browser automation, if available and the user agrees.
4. Otherwise skip, and write `Skipped: <reason>` in that section. Never imply coverage.

## Rate limits

| Signal | Action |
|---|---|
| Calls to one platform | Sequential, at least 1 second apart |
| `X-Ratelimit-Remaining: 0` | Stop this platform for the run; mark it partial |
| `X-Ratelimit-Reset` within 5 s | Wait, then continue; otherwise stop this platform |
| `Retry-After: N` | Honor it; if N > 10 s, mark the platform partial and move on |
| 429, 5xx, timeout | Wait 3 s, retry once, then `audit_log.py fail` |
| 3 consecutive failures across platforms | Stop the run and deliver what was collected |

A successful response resets the consecutive-failure counter (`audit_log.py received` does this).

## Platform voice and bias

| Class | Voice | Strong for | Bias to state |
|---|---|---|---|
| Forums | End users, lived experience | Sentiment, problems, unmet needs | Community norms; voting amplifies strong opinions; brigading on contested topics |
| Tech news community | Builders, engineers, founders | Technical critique, feasibility, scaling realism | Technical and contrarian skew; consumer views under-represented |
| Open web | Editorial, professional | Trend coverage, breadth, vetted facts | Publication agenda, news-cycle timing, paywalls |
| Feeds | Publisher or project voice | Announcements, release notes | Self-promotional; one side of the story |
| Social | Real-time, personality-driven | Breaking reactions, individual voices | Algorithmic amplification, short takes, account-verification gaps |
