# Closed Loop for Refresh and Playbook Changes

Before promoting any content or playbook change, read results against a baseline.

Inputs: search console clicks, impressions, CTR, position by query and page; analytics sessions and conversions; rank and backlink data if available; AI-answer visibility where tracked; the page change log.

Read windows: content refresh 7, 14, 28, 56 days; new content 14, 28, 56, 90; technical fix daily for 7 days then a 28-day read; AI-answer visibility weekly (noisy).

Decision record per change: change made, owner, page or query affected, baseline window, candidate window, sources, primary and secondary metric, caveats (seasonality, indexing lag, brand spikes, campaigns, tracking changes, unrelated edits, algorithm updates), decision (promote, keep testing, roll back, unproven), next patch.

Promote only when the candidate beats baseline or shows a repeatable signal; otherwise mark `unproven`.

Prioritization of the refresh list: Impact (volume, value, funnel stage, trend) times Confidence (difficulty, current position, topic authority), maximum 100. Decaying pages: traffic down more than 30 percent against the previous window.

## Algorithm updates as a confounder

Before explaining a change, open the [Search Status Dashboard](https://status.search.google.com/products/rGHU1u87FJnkP6W2GwMi/history) and record whether a core or spam update overlapped the baseline or candidate window. Read it live; do not keep a list.
- Do not judge results or start rewrites while a rollout runs. For core updates Google advises waiting a full week after it ends, then comparing with the week before it began ([core updates](https://developers.google.com/search/docs/appearance/core-updates)). A second read about 14 days later is our practice; trust the later one.
- Split the change by whole site, section and template first. An update is a possible cause, not proof; when it overlaps and there is no control group, the decision is `unproven`.

## Control pages

Search visitors cannot be randomized, so compare changed pages with unchanged pages.
- Control: pages of the same section and template that nobody edits during the test, chosen before the change.
- Windows: equal, complete weeks before and after, with a gap after the change for recrawling. Same weekdays, newest incomplete days left out.
- Metric: clicks per page. Keep pages with zero clicks; dropping them inflates the result.
- Effect: change in the treated group minus change in the control group, valid only if both moved in parallel before. For the interval use the difference-in-differences recipe in `statistical-analysis` (`references/quasi-experimental.md`), errors clustered by page.
- An update inside the window may hit both groups unequally; note it.
- "Insufficient data" is a valid verdict, and the usual one for a handful of pages with few clicks. Minimums quoted by SEO tools are defaults, not evidence of enough data.

## Content decay

Rule out causes that are not the page: measurement, technical, demand, result page changes, updates, in that order. `organic-traffic-drop` has the checks. Then name the type:

| Type | What the page shows | Action |
|---|---|---|
| Demand fell | Impressions down, position steady | Leave it; correct the forecast |
| Snippet or result page | Impressions and position steady, CTR down | Read the live result page, then title and description |
| Ranking lost | Position worse on the same queries | Refresh, or rewrite if the intent moved |
| Replaced by own page | Another of our URLs now ranks for the query | Merge (bucket E) |

Decision per page:
- **Refresh:** intent unchanged, facts or depth out of date.
- **Rewrite at the same URL:** the result page now rewards another format or intent.
- **Merge and 301:** a stronger page of ours answers the same intent.
- **Retire:** no demand, no role in a journey, nothing worth merging. Redirect, 410 or 404 as in `site-information-architecture`, `references/restructure-and-redirects.md` section 2.

Never delete a page that has external backlinks or a query in the top 20; merge or refresh it. Missing evidence means "watch", not "delete". Deletion is a last resort, not a general cure. Change the visible date and `dateModified` only with a substantial edit.

## Discover

Discover has no queries: its [report](https://support.google.com/webmasters/answer/9216516) has pages, countries, dates and appearance only, so keyword buckets do not apply. Plan it as an extra to search traffic, never as the base of a forecast. Eligibility, image rules and the drop checks are in `page-seo-review`, `references/ctr-and-metadata.md`.
