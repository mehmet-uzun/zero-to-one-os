# Listening and daily triage

Goal: a short, scored list ("top 10 posts to comment on today") instead of an open feed. Listening feeds commenting and relationships; it is not content creation.

## Daily loop (about 20 minutes)
1. Pull new posts from your sources (target accounts, keywords, forums). See endpoint recipes below.
2. Filter: drop anything older than 24h, low signal, off-topic.
3. Score each post 1-10 on five dimensions with `scripts/listening_scorer.py`; keep the top 10.
4. Pick an angle per post (not a comment): the counter-example, number or failure case you can add.
5. You write and post the comment by hand.
6. Log what went live and what drew replies.

## Rubric (weights)
| Dimension | Measures | Weight |
|---|---|---|
| Audience fit | Is the author your target customer or an influencer in the space | 2x |
| Intent signal | Asking, complaining, shopping, switching | 2x |
| Reach | Traction rising | 1x |
| Comment opportunity | Can you add something useful beyond agreement | 2x |
| Recency | Under 1-4h wins early comments | 1x |

High-intent examples: "looking for a tool that does X", "we just switched from [competitor] because", "is [competitor] worth it", a complaint about a known competitor.

Drop when: author is neither target nor influencer; older than 24h with 50+ comments; generic motivational post; promotion thread where comments get no reach; you can only say "great post".

## Angle tiers (match effort to opportunity)
- Tier 1, relationship builder (target accounts, high intent): a specific insight or counter-example, a real experience with numbers, a follow-up question. 2-4 sentences, no link.
- Tier 2, visibility (high-reach post, adjacent topic): one sharp sentence adding what most miss.
- Tier 3, light touch: quote one specific line and react to it. One sentence.
- Never: "great post", emoji-only, "+1", "this is gold".

## Brand and competitor mentions
Output per mention: reply needed (yes/no), tone (positive/negative/neutral), suggested response angle. Switching language ("moving from", "alternatives to", "frustrated with") scores high on intent. Replying on your own brand's mentions is transparent when you identify yourself.

## Keyless endpoint recipes
Public JSON endpoints, no key. Needs `curl` and `jq`. Respect rate limits and each site's terms; send a descriptive User-Agent; fetch read-only.

Forum search, last day, newest first:
```bash
curl -s -A "listening/1.0" "https://www.reddit.com/search.json?q=KEYWORD&sort=new&t=day&limit=25" \
 | jq '.data.children[].data | {subreddit, title, author, score, created_utc, url: ("https://reddit.com"+.permalink)}'
```
Tech news search (stories, last 24h):
```bash
SINCE=$(($(date +%s) - 86400))
curl -s "https://hn.algolia.com/api/v1/search_by_date?query=KEYWORD&tags=story&numericFilters=created_at_i>${SINCE}" \
 | jq '.hits[] | {title, author, points, num_comments, created_at, url: ("https://news.ycombinator.com/item?id="+.objectID)}'
```
Tech news search (comments): same URL with `tags=comment`, fields `author, comment_text, story_title`.

Open social network search:
```bash
curl -s "https://public.api.bsky.app/xrpc/app.bsky.feed.searchPosts?q=KEYWORD&limit=25&sort=latest" \
 | jq '.posts[] | {author: .author.handle, text: .record.text, likes: .likeCount, replies: .replyCount}'
```
Blog or video-channel RSS: `curl -s FEED_URL | xmllint --xpath "//item[position()<6]" -`.

Logged-in feeds (professional networks, microblogs, photo and short-video apps): no public API and scraping or driving a logged-in session breaks platform terms and risks the account. Use the user pasting text, the platform's own saved searches and lists (a private list of target accounts is cleaner than the algorithmic feed), or the platform's official data export. Feed pasted posts into the scorer as JSON.

## Per-platform timing notes (third-party, directional)
- Feed platforms: first-hour comments matter most; replying to other commenters puts you in front of their network.
- Microblog: reply within 30 minutes on big accounts; a quote with added data beats a bare reply.
- Forums: read the rules, earn standing before linking anything you own, answer before mentioning your product.
- Tech news: quality bar is high; transparency about being the maker is welcomed.
