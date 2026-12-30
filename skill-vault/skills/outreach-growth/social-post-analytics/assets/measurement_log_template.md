# Measurement log

The outcome metrics tied to your objective are not in platform analytics. Write them down as they happen; five minutes a week.

## Tier 1: outcomes (count by hand)
| Date | What happened | Traceable to | Objective advanced? |
|---|---|---|---|
| | Inbound conversation started by them | post / comment / profile / referral | |
| | Someone referenced a specific post in their first message | | |
| | Invitation (talk, panel, guest post) | | |
| | Referral or intro offered unprompted | | |
| | Qualified enquiry (budget, timeline or scoped problem named) | | |

Attribution is never clean. Record what they said, not what you infer.

## Tier 2: behavioural proxies (weekly)
| Week | Posts | Median comments/post | Comment share (comments / interactions) | Notes |
|---|---|---|---|---|

## Tier 3: reach (monthly, to notice large changes only)
| Month | Posts | Median impressions | Median engagement rate | Followers | What changed |
|---|---|---|---|---|---|

## Quarterly review
- Which pillar produced outcomes, as opposed to engagement?
- Did the experimental pillar earn promotion?
- Has the audience description drifted broader? Drag it back.

## Re-run
```
python3 scripts/post_performance_analyzer.py --input export.csv --output human
python3 scripts/pattern_miner.py --input export.csv --output human
```
Expect NOTHING_SURVIVED most times; it is a finding, not a reason to keep slicing.
