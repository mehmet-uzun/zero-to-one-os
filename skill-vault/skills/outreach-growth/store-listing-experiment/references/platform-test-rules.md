# Native store test rules

Last verified: 2026-03 (source snapshot from official store documentation). Store rules change; re-verify in the console or developer docs before a plan depends on a number, and update this date when you do.

## iOS: product page optimization

| Rule | Value |
|---|---|
| Treatments | Up to 3 versus the original |
| Testable | App icon, screenshots, app preview videos |
| Not testable | Title, subtitle, description, keyword field, promotional text |
| Concurrent tests | 1 per app |
| Maximum duration | 90 days |
| Icon variants | Must be included in the published app binary before the test starts |
| Editing | A test cannot be modified once started |
| Traffic | You choose the share of product page traffic that goes to treatments |
| Decision method | Apple reports a Bayesian estimate; Apple recommends a 90% confidence threshold |

Related but not an experiment: custom product pages (up to 70 plus the default) show different screenshots, promotional text and previews to specific traffic sources, and appear in organic search. Use them for audience-specific pages, not to pick a global winner.

## Google Play: store listing experiments

| Rule | Value |
|---|---|
| Variants | Up to 3 plus the current listing |
| Testable | Icon, feature graphic, screenshots, promo video, short description, full description |
| Not testable | App title |
| Concurrent tests | No more than 1 default graphics experiment at a time |
| Audience | Signed-in Google Play users only |
| Metrics | First-time installers; retained first-time installers (1-day retention) |
| Minimum duration | At least 7 days (covers weekday and weekend variance) |
| Localized tests | Up to 5 languages in one experiment |
| Decision method | Use the confidence interval and verdict the console shows; if the console lets you set confidence level or minimum detectable effect, set them to match the plan |

Related but not an experiment: custom store listings (up to 50) target countries, pre-registration, install state, ad campaigns or users inactive for 28+ days.

## Impact order used for prioritization

1. Icon (seen in search results, browse and the product page)
2. First screenshot, or the first three as a set (most users do not scroll past the third)
3. Short description (Google Play only, visible without expanding)
4. Preview video (autoplays muted on iOS; on Google Play it does not autoplay and few visitors tap it, so expect less effect there)

## Re-verify checklist

- [ ] Number of treatments allowed
- [ ] Testable fields list
- [ ] Maximum and minimum duration
- [ ] Concurrent test limit
- [ ] Decision method and default threshold shown in the console
