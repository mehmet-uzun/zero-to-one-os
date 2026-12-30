# Metrics canon: what each number is and is not

Platforms show a few numbers with few definitions, and definitions change without notice.

## The numbers
- **Impressions**: times a post was rendered. Not unique people. Compare posts from the same period and platform; an old and a new impression may not be the same object.
- **Reach (members or accounts reached)**: closer to unique people and the better denominator where exposed.
- **Reactions, comments, shares (reposts, quotes), saves (bookmarks)**: counts of interaction types. Saves and shares show reuse value; comments are the costliest and closest to distribution.
- **Engagement rate**: no shared definition. These scripts use `(reactions + comments + shares + saves) / impressions`, stated explicitly because definitions that add clicks or divide by followers differ by 3-5x. Any published benchmark is on an unknown denominator.
- **Profile visits, clicks**: weakly attributable, lagged; useful as trend, not per post.
- **Followers gained**: the metric people optimise and should not; it moves for reasons unrelated to whether the work works.

## Three layers to track
- **Outcomes (Tier 1)**: inbound conversations, specific references, invitations, referrals, qualified enquiries. Counted by hand in `assets/measurement_log_template.md`.
- **Behavioural proxies (Tier 2)**: comment count and comment share.
- **Reach (Tier 3)**: impressions, engagement rate, followers; noisy, track to notice large changes only.
Metric layers by funnel: awareness (impressions, reach, follower growth rate), engagement (rate, comments, shares, saves), conversion (link clicks, profile visits, DMs received, leads attributed).

## Why median and MAD
Post performance is heavy-tailed. A few posts reach far outside the normal range and drag a mean to a value that describes none of them. Bands are Tukey's: Q1, Q3 and a 1.5xIQR fence above Q3 for BREAKOUT. Robust CV = 1.4826 * MAD / median.

## The floor
Under 10 posts, describe; do not conclude. Between-post variance routinely exceeds any group difference eight posts could show.

## Do not benchmark against other people
Denominators differ and are rarely stated; audience composition dominates (a small circle of acquaintances is not comparable to a large cold audience); published benchmarks come from vendor-measured samples. Your own history is the only honest baseline.

## Your own data only
Use the platform's export for your own posts. Scraping other members' data breaks platform terms and none of this analysis needs it. Reference-account analysis (outliers) uses data the user supplies or an optional official API.
