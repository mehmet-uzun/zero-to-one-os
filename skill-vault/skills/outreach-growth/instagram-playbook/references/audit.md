# Audit route: what the account's own posts say

The only honest source of what works for an account is that account. Every rule in every guide, this playbook included, is a prior; the last 30 posts are the evidence.

## Input
Whichever the account holder has:
- Per-post insights read through the official API (read-only, own media): views, reach, likes, comments, saves, shares, follows where exposed, and video metrics such as average watch time where exposed. Resolve the metric names from the tool schema at run time; metric names change.
- Or the platform's export or screenshots of insights per post, including the non-follower share of reach and the retention graph of the best and worst recent Reels (that one screenshot is worth more than the rest combined).
- Or just the posts and their view counts, enough for a first pass.
Also `content_item.py list --platform instagram` for the hook formula of each post (`hook.formula_id`). Put the rows in `reports/insights-<date>.csv` with columns: date, title, format, views, reach, likes, comments, shares, saves, follows, non_follower_share, hold_3s, duration_s, avg_watch_s, hook_formula.

## What to measure

| Metric | How | What it tells |
|---|---|---|
| Outlier multiple | views / the account's own median views | A real hit or a normal day |
| Non-follower reach | share of reach from non-followers | Whether it travelled at all |
| Hold at 3 s | viewers still there at 3 s / viewers who started | Whether the hook worked; the hook's grade |
| Average watch time | from insights | Whether the middle worked |
| Sends per reach | shares / reach | The strongest signal a post earns: someone put their name on it |
| Follows per reach | follows / reach | Whether the profile converted the attention |

Rank by outlier multiple and sends per reach, never raw views: a Reel with 4,000 views and 90 sends beat the one with 60,000 views and 11.

`python3 <lib>/social-post-analytics/scripts/post_performance_analyzer.py --input <root>/reports/insights-<date>.csv --video-audit --output human`. It ranks top and bottom five, computes the ratios, and below 10 posts describes without concluding.

## Find the pattern (top five against bottom five), in this order
1. Hold at 3 seconds: if top and bottom differ here, it is the hook and nothing else; everything downstream is a distraction.
2. Hook formula ids in the top five.
3. Format (Reel, carousel, single image).
4. Length: under 15 s, 15-30 s, 30-60 s, over 60 s.
5. Theme.
6. Whether comments were answered in the first hour.
7. Day and time, last, and only if the others show nothing; it is almost never the cause and it is where people want it to be.
State each finding as a claim with its evidence and confidence. With 30 posts a pattern can be seen; with 6 it cannot, and saying so beats inventing one.

## The distinction that saves months
A Reel with views and no follows is not a failed Reel; it is a profile problem. A Reel with no views is a hook problem. Separate the two before recommending anything: high non-follower reach with low follows per reach means stop rewriting hooks and go to the profile route.

## Output and handoff
```
AUDIT  31 posts  <period>  median views 4,100
TOP 5 BY OUTLIER MULTIPLE
  18.2x  #3 Nobody Tells You  74,600 views  62% non-follower  hold@3s 71%  128 sends
BOTTOM 5
   0.3x  #11 Numbered          1,200 views   9% non-follower  hold@3s 31%    2 sends
WHAT THE DATA SAYS
1. Hold at 3 s is the story: top five 66%, bottom five 33%.
2. Posts where the account holder looked bad: mean 8.1x against 0.9x, n=5.
3. Tool listicles: reach, no sends, no follows; three of the bottom five.
4. Day of week shows nothing; stop optimising it.
STOP: listicles.  DO MORE: a cost paid, with a number.
```
Write it to `reports/audit-<date>.md`, record per-item reads with `content_item.py read`, then hand the conclusions to the plan route (next week on the account's own evidence) and to the viral route (filter the swipe file to formulas that work for this account). Weight changes in the calendar wait for the user's approval.
