# ASO maintenance calendar

Last verified: 2026-03 (platform rules from official store documentation; benchmarks are industry snapshots). Re-verify rules before scheduling; update this date when you do.

Instantiate with real dates: copy the next 3 dates of each cadence from `scripts/launch_dates.sh` (and event deadlines from its `--event` option). Time budgets are targets; if a cadence regularly overruns, cut scope rather than skip it.

## Daily (about 15 minutes)

- [ ] New reviews in both stores: critical ones (data loss, security, payment, privacy) go to `app-ratings-reviews` immediately
- [ ] Crash and ANR dashboards: any spike since yesterday
- [ ] Installs and conversion versus the previous day and the same weekday last week
- [ ] Remaining reviews replied within 24 hours

## Weekly (Monday, about 1 hour)

- [ ] Keyword positions for the top 5-10 keywords (store search by hand is acceptable): which entered or left the top 10, which dropped out of the top 50
- [ ] Conversion rate this week versus last, split by source (search, browse, referral)
- [ ] Competitor watch list: new versions, metadata or screenshot changes, new entrants
- [ ] Review themes this week: positive/negative ratio, new complaint themes, new feature requests
- [ ] Google Play quality: user-perceived crash rate below 1.09%, ANR rate below 0.47% (28-day rolling, checked daily by the store; per-device threshold 8%)

## Bi-weekly (about 2 hours)

- [ ] Running listing test: check health only; conclude only at the planned sample (`store-listing-experiment`)
- [ ] First screenshot still matches the current app and the season
- [ ] Promotional text (iOS) refreshed if a feature, event or season changed (no new version needed)
- [ ] Metadata changes queued for the next release (iOS title, subtitle, keywords ship with a version)

## Monthly (first Monday, 2-3 hours)

- [ ] Listing score with `aso-listing-audit` (same rubric every month; record the trend)
- [ ] Deep look at the top 5 competitors: what changed, which gaps they closed
- [ ] Keyword performance: which terms drive installs; candidates to swap
- [ ] Review report: top issues, top requests, sentiment trend, reply coverage (`app-ratings-reviews`)
- [ ] Events plan for the next month (rules below)
- [ ] Deliverables: one-page monthly report, prioritized improvement list, next month's plan

## Quarterly (first Monday of January, April, July, October; 4-6 hours)

- [ ] Full keyword research refresh (`aso-keyword-researcher`)
- [ ] Localization review: which locales perform, which to add, which need local keyword research rather than translation
- [ ] Visual refresh decision: screenshots, preview video, icon test candidates (top apps update screenshots 2-4 times a year)
- [ ] Positioning check against the market
- [ ] Deliverables: quarterly strategy update, targets for next quarter

## Annual (once a year)

- [ ] Full listing audit and keyword research from scratch
- [ ] Market expansion decision for new locales
- [ ] Major visual refresh planned as tests, not as a blind swap

## Event-driven

| Trigger | Tasks |
|---|---|
| New app version | What's New written for the change (generic notes for significant changes risk rejection on iOS); screenshots updated if the UI changed; metadata refresh considered |
| Season or holiday in a target market | Promotional text, seasonal keywords, event or promotional content planned with lead time |
| New OS release | Compatibility tested; listing updated if new OS features are supported |
| Competitor launch or redesign | Analyze their listing; adjust differentiation if needed |
| Rating drop or review spike | Hand off to `app-ratings-reviews` the same day |
| Quality threshold breached (Google Play) | Pause rollouts, fix, monitor the 28-day rolling rate back under threshold |

## In-app events (iOS)

| Rule | Value |
|---|---|
| Maximum duration | 31 days per event |
| Pre-event promotion | Up to 14 days before the start |
| Limits | Up to 10 published at once; up to 15 approved in the console |
| Text | Name 30 characters (title case), short description 50, long description 120 |
| Images | Card 16:9 (min 1920 x 1080); details 9:16 (min 1080 x 1920) |
| Badges | Challenge, Competition, Live Event, Major Update, New Season, Premiere, Special Event |
| Not suitable | Repetitive daily tasks, price promotions without new content, general awareness campaigns |

Event names and short descriptions are indexed for search. Scheduling rule used here: submit at least 17 days before the start (the 14-day promotion window plus a 3-day review buffer, since app review typically takes 1-3 days) if you want the full promotion window. `scripts/launch_dates.sh --event <start>` computes this date.

## Promotional content (Google Play)

| Type | Duration |
|---|---|
| Offer (discount, free item, bundle) | Up to 28 days |
| Event | Must have a time limit |
| Major update | Up to 1 week |
| Crossover (games) | Varies |

Submit at least 4 days before the start for standard review, at least 14 days before if you request featuring (both computed by `scripts/launch_dates.sh --event <start>`).

## Event cadence benchmark (snapshot 2026-03)

- 2-4 active events per month is the common pattern for apps that use them.
- The visibility boost is short-lived and returns to baseline when the event ends; plan a sequence, not one-offs.
- Utility apps with a very large installed base may not need events; judge by category.

## Metrics to track

| Store console | Metrics |
|---|---|
| iOS | Impressions (search, browse, referral), product page views, conversion rate, first-time downloads, redownloads, average rating and count per territory |
| Google Play | Store listing visitors, installers, conversion rate, traffic sources, ratings, reviews, crash rate, ANR rate |

## Automate versus keep manual

- Automate: daily install and conversion pulls, crash alerts, review alerts, keyword position logging.
- Keep manual: review replies, competitor interpretation, metadata writing, test hypotheses.
