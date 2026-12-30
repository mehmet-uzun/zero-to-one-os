---
name: social-post-analytics
description: "Analyze exported social post data: why reach dropped, is a pattern real, which format works, weekly social report, outlier posts of reference accounts, post experiment sizing. Gönderi performansı, erişim düştü, haftalık rapor. Not ad attribution."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Social Post Analytics

Describe your own exported post data honestly, test whether a pattern is real, and size a real experiment. Refuses to conclude anything from fewer than 10 posts.

## When to use

- "Why did my reach drop?", "do carousels really do better for me?", "what is working?", before changing strategy on one good post.
- A weekly social report with the best and worst 3 posts.
- Outlier posts of reference accounts for packaging ideas; sizing a posting experiment; logging outcomes after publishing.

## When not to use

- Paid ad attribution, campaign ROI, tracking plans: the paid-ads and analytics-tracking methods.
- Deciding what to post next or planning a calendar: `social-strategy-calendar` (this skill only proposes).
- Product A/B tests with real traffic (n is posts here, and usually too small).

## Requirements

- `python3` (standard library only). Data is the user's own export (CSV or JSON). Optional: a platform analytics API or MCP, not required.
- Input columns (aliases accepted): date, platform, format, pillar, hook, impressions (reach, views), reactions (likes), comments, shares (reposts), saves (bookmarks), clicks, chars, links_in_body. See `assets/example_post_export.csv`; `--print-schema` shows the JSON shape.

## Steps

1. **Get the export** of the user's own posts from the platform's analytics or data-export page. Analyse one platform at a time (`--platform`); denominators differ across platforms.
2. **Describe.** `python3 scripts/post_performance_analyzer.py --input export.csv --output human`. Median/MAD, percentile bands, 1.5xIQR breakout fence, per-post band, robust CV. Exit 2 means under 10 posts: describe, do not conclude, say so.
3. **Test the suspected pattern.** `python3 scripts/pattern_miner.py --input export.csv --output human`. Four gates (5 in and 5 out, 15% effect, 2,000-shuffle permutation test, multiple-comparison count). Exit 2 "nothing survived" is a real finding; report it as one and do not re-slice the data.
4. **Size the test for a survivor.** `python3 scripts/experiment_planner.py --hypothesis "..." --variable "..." --cv <cv_robust> --effect 0.30 --posts-per-week 2 --max-weeks 12 --output human`. If TOO_LONG, give the minimum detectable effect in the window and let the user decide; never shrink the effect silently. Write the falsification condition before the first post.
5. **Weekly mode.** `python3 scripts/weekly_report.py --input export.csv --out social-report-DDMMYY.md` writes best and worst 3 with comment share and calendar proposals. Proposals go to `social-strategy-calendar` only with the user's approval.
6. **Reference accounts.** `python3 scripts/outlier_finder.py --input refs.csv --output human` measures each creator against their own median for the same post type at matched age, marks posts under 48h provisional and counts title words. `--metric likes` when only likes or comments are readable (never mix metrics), a `median` column overrides a small computed baseline, `--own-followers N` marks creators more than 10x larger or smaller, `--hooks` names the hook formula of each post and compares the top and bottom thirds; bands are signal (3x and up), watch (1.5-3x) and normal, and under 40 posts or 6 creators the batch is directional. Details in [references/outliers.md](references/outliers.md).
7. **Own short-video audit.** `python3 scripts/post_performance_analyzer.py --input insights.csv --video-audit --output human` adds outlier multiple against the own median, sends per reach, follows per reach, hold at 3 seconds and length buckets; it ranks by outlier multiple and sends, never raw views, names a hook problem (hold-at-3s gap) apart from a profile problem (views without follows), and checks day and time last.
8. **Close the loop.** After publishing, log the post, read at 24-48h, 7d and 28d, compare to a baseline cohort, and promote a change only with a filled promotion record: [references/read-windows-and-feedback-loop.md](references/read-windows-and-feedback-loop.md).
9. **Track outcomes by hand** in `assets/measurement_log_template.md` (conversations, references, invitations). Optional `scripts/snapshot_tracker.py` keeps JSONL follower snapshots; its projection is informational.

## Pipeline

Stage 13 of `social-content-system`: reads at 24-48h, 7d and 28d go into each item (`content_item.py read`) and proposals go back to the calendar owner. On the Postiz route (the route comes only from `profile.py --route <account>`), the read source is Postiz itself: once the item is `published` from a `posts:list` read-back, run the read-only `postiz analytics:post <post id>` when each window opens (the item's next step in `content_item.py list` names the open windows) and record it with `content_item.py read <item> --window 24-48h|7d|28d --postiz-analytics <output.json>`; labels map to the metric names below (likes to reactions, reposts to shares, bookmarks to saves) and a read before the window opens is refused; the Instagram audit and viral research routes of `instagram-playbook` call `--video-audit` and `outlier_finder.py --hooks`.

## Verification

- Every number in the answer carries its sample size and denominator; engagement rate is stated as (reactions + comments + shares + saves) / impressions.
- Below 10 posts the answer contains no causal claim.
- Any "pattern" is labelled hypothesis unless it came from a planned experiment that passed its falsification rule.
- Script exit codes were reported (0, 2, 3).

## Pitfalls

- Concluding from one good post or from fewer than 10 posts.
- Comparing across platforms, periods or against other people's benchmarks.
- Treating followers as success; track Tier 1 outcomes.
- Calling a format validated before the read windows passed.
- Mixing post types (long and short) in one baseline; using lifetime views over age instead of matched-age comparison.
- Treating a creator-relative outlier as proof a format caused the result; copying a reference creator's wording.
- Scraping other members' data; use exports the user owns.

## References

- [references/metrics-canon.md](references/metrics-canon.md): definitions, layers, why median.
- [references/evidence-thresholds.md](references/evidence-thresholds.md): the four gates and the arithmetic of social A/B tests.
- [references/read-windows-and-feedback-loop.md](references/read-windows-and-feedback-loop.md): windows, promotion rule, failed pulls.
- [references/outliers.md](references/outliers.md): reference-account outliers and evidence tiers.
- Assets: `assets/example_post_export.csv`, `assets/example_reference_posts.csv`, `assets/measurement_log_template.md`, `assets/promotion_record_template.md`.
- Tests: `python3 scripts/test_outlier_finder.py`, `python3 scripts/test_post_performance_analyzer.py`.
