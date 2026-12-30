# Viral and competitor research route

The research route: it reads, it never writes to the platform. Run it monthly, not daily; formulas last a season. Commands run from the project root: `<lib>` is the sosyal-medya library folder (the parent of the `instagram-playbook` folder), `<root>` the content root (default `social/`), `<item>` an item folder `<root>/items/<id>/`.

## The idea that makes it worth doing
Raw views are not evidence. A very large account with an ordinary number had a quiet day; a small account with the same number found something copyable. Rank every post on its **outlier multiple**: the post's value divided by that account's own recent median for the same format. Above 3x is a signal; under 1.5x is that account's normal day and teaches nothing, however big the number looks. Collect accounts within about 10x of the user's own size; a formula that works at two million followers often works because of the two million.

## 1. Pick the accounts (6-12, approved by the user)
- 4 direct: same niche, same offer, slightly ahead.
- 4 adjacent: different niche, same audience; formats arrive here before the niche has them.
- 2-4 outsized: much bigger, studied for format only, never for cadence or tone.
- The user's own Saved collection is the fastest relevant corpus; it is not readable through the API, so ask the user to paste or list what they saved.

## 2. Read through the official route
Use the Composio Instagram connection of the user's professional account ([official-api.md](official-api.md)): resolve the tool for the task at run time, inspect its schema, execute read-only.
- **Public professional accounts:** business discovery returns profile fields (followers, media count) and recent media with caption, timestamp, media type, permalink and the counts the API exposes for others' media (often likes and comments; views of other accounts' Reels may not be exposed). Read 12 or more recent posts per account so the median exists.
- **Hashtags:** hashtag search returns top or recent media for a hashtag; the number of unique hashtags per week is limited (at most 30 unique hashtags per 7 days, official), so choose them deliberately.
- **Own account:** own media and insights (for the size band and later comparison).
- Personal (non-professional) accounts, private content, stories of other accounts, saved collections and audio are not available. For those, the user pastes what they see. Never: a logged-in browser driven by an agent, session cookies, a private API, a scraping service, a crawler loop or a video downloader. The policy gate refuses all of them.
- The hook is the first spoken line or first on-screen card. The API gives the caption, not the spoken line: take the caption's first line, or the user watches and types the spoken first line verbatim, bad grammar included.

## 3. Rank
Write `research/reference-posts.json`, one row per post:

```json
{"creator": "@acct_a", "type": "reel", "post_id": "1789...", "title": "first line of the caption",
 "hook": "nobody tells you your first 20 reels are supposed to flop", "likes": 4120, "views": null,
 "followers": 48000, "median": null, "age_hours": 160}
```

Then: `python3 <lib>/social-post-analytics/scripts/outlier_finder.py --input <root>/research/reference-posts.json --metric likes --hooks --own-followers <n> --output human` (use `--metric views` when views are available for every row; never mix metrics). The script computes each creator's median per post type (or uses a supplied `median`), the multiple and its band, marks posts under 48 hours provisional, names the hook formula from `hook-formulas.json`, compares the top third with the bottom third and states whether the sample is enough.

## 4. Say what it means, carefully
Report three things and no more:
1. Which formulas over-index in the top third, with counts. Two formulas appearing four times each across six accounts is a finding; one appearing twice is not.
2. What the top third share structurally that the bottom third do not: hook length, whether the payoff is visual, whether the first frame moves, where the ask sits.
3. The unclassified rows, read by hand: each is noise or a formula not in the set yet. This is the most valuable column.
State the sample size and the confidence in plain words: 40 posts across 6 accounts supports a claim, 12 does not. A creator-relative outlier does not prove the format caused it.

## 5. Turn it into something to shoot
For the top three formulas write the user's own version: their story, their number, in the shape that works. Hand each to the reel route with the formula id chosen. Never hand back "make one like this one". Copy the formula, never the video, script, voice or edit, and attribute every swipe-file row to its account.

## Output
`research/swipe.md` from `assets/swipe-template.md`: sample line, outliers above 3x with formula and median, what over-indexes, unclassified rows, the user's versions. The reel and plan routes read it. Nothing is posted, followed, liked or messaged by this route.
