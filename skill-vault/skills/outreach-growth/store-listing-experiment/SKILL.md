---
name: store-listing-experiment
description: "Plan or interpret an app store listing experiment: icon, screenshot, video or description variants, sample size, duration, significance. Not web page A/B tests. TR: ikon testi, mağaza A/B testi, kaç gösterim gerekir, test anlamlı mı, varyant karşılaştırma."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Store Listing Experiment

Plan an app store product page experiment that the platform can actually run, size it before launch, and turn the result into a recorded decision.

## When to use

- Choosing what to test next on a store listing (icon, screenshots, preview video, short or full description, feature graphic).
- Writing a hypothesis and variants for the native test tools (iOS product page optimization, Google Play store listing experiments).
- Estimating how many visitors and how many days a test needs.
- Reading a finished or running test: is the difference real, which variant to ship.
- Planning a before/after comparison for a change the native tools cannot test (for example an iOS title or keyword change).

## When not to use

- A/B tests on a website or landing page: use a web experimentation method instead.
- Writing the listing copy or captions themselves: use `aso-metadata-pack`.
- Scoring the current listing: use `aso-listing-audit`.
- Targeted variants for a traffic source (custom product pages, custom store listings): those are not randomized experiments; plan them as audience pages, not as tests.

## Requirements

- Optional: `python3` 3.8+ (stdlib only) for the shared CLI in `../aso-metadata-pack/scripts/aso_tool.py` or the fallback script in `references/statistics.md`. Without Python, compute by hand with the formulas there.
- Access to the native test tools in the store consoles is the user's; this skill plans and interprets, it does not start tests.
- No paid service needed.

## Inputs to collect

| Input | Why | If missing |
|---|---|---|
| Platform(s) and locales in scope | Test rules differ per store; results do not transfer across locales | Ask |
| Baseline conversion rate for the traffic the test will see | Drives sample size | Ask for the console number; never invent it |
| Daily eligible visitors or impressions per locale | Drives duration | Ask; if only a range is known, compute both ends |
| Share of traffic you will send to the test | Duration scales with it | Default 100% split evenly, label `assumption` |
| Planned releases, campaigns, seasonal events in the next 90 days | Concurrent changes contaminate results | Ask |
| Any test already running on the same app | Platforms limit concurrent tests | Ask |

## Steps

1. **Pick the element by impact and testability.** Default impact order: icon, first screenshot (or first three as a set), short description (Google Play only), preview video. Check the testability table below before going further. If the element is not natively testable on the chosen platform, jump to step 9.

   | Element | iOS native test | Google Play native test | Fallback |
   |---|---|---|---|
   | Icon | Yes (all icon variants must ship in the published binary) | Yes | - |
   | Screenshots, order, captions | Yes | Yes | - |
   | Preview video | Yes | Yes | - |
   | Feature graphic | n/a | Yes | - |
   | Short description | n/a | Yes | - |
   | Full description | No | Yes | iOS: before/after |
   | Title / app name | No | No | Before/after on both |
   | Subtitle, keyword field | No | n/a | Before/after |
   | Promotional text | No | n/a | Before/after |

   Platform limits and their last verification date are in [references/platform-test-rules.md](references/platform-test-rules.md). Re-check them in the console before committing to a plan.

2. **Write one hypothesis per test** in this form, with numbers:

   ```
   If we change [element: from X to Y], then [primary metric] will increase by [Z% relative],
   because [evidence: audit finding, competitor pattern, review theme, past test].
   ```

   One variable per treatment. "New icon color and new shape" is two hypotheses unless the variant is deliberately a full concept test; say which.

3. **Fix the primary metric and the decision rule before launch.**
   - iOS: the conversion rate the product page optimization report shows for each treatment versus the original.
   - Google Play: first-time installers or retained first-time installers (1-day retention). Prefer retained installers when the variant might attract low-intent installs.
   - Decision rule: the platform's own statistical method and threshold decide the winner. Do not impose a fixed 95% frequentist cut-off on top of a platform that reports a different method. Write the threshold you will use into the plan.

4. **Design variants.** Control plus 1 to 3 treatments (both platforms allow up to 3). Every extra treatment raises the visitors needed; with low traffic, run one treatment. On iOS, a running test cannot be edited and icon treatments need the icons in the shipped binary, so align with the release schedule.

5. **Compute sample size and duration.** Use the shared ASO CLI shipped with `aso-metadata-pack` (path relative to this skill's folder; `--arms` counts control plus treatments, `--daily-visitors` is the daily traffic that enters the test across all arms):

   ```bash
   python3 ../aso-metadata-pack/scripts/aso_tool.py sample-size --baseline 0.25 --mde 0.10 --confidence 0.90 --power 0.80 --arms 2 --daily-visitors 600
   ```

   It returns `per_variant`, `total` and `days` as JSON. If only part of the traffic enters the test, pass `daily visitors x share in test`. Round `days` up to whole weeks, never below 7. If the CLI is not available, use the stdlib script in [references/statistics.md](references/statistics.md). Show the inputs next to every number. Worked example (the command above): 3,830 visitors per arm, 7,660 in total, 13 days, planned as 14.

6. **Check feasibility and adjust.** If the duration exceeds the platform maximum (iOS: 90 days) or about 6 weeks, do one of: test a bolder change (larger MDE), drop treatments, test a higher-impact element, or pool fewer locales. If none works, say the app does not have the traffic for this test and recommend a before/after or a qualitative check instead.

7. **Pre-launch check.** Confirm: no other listing change planned during the window; no release that changes the icon or screenshots; no large paid campaign or featuring change starting mid-test; window avoids known seasonal peaks or covers them for both arms equally; only one test running per platform rule.

8. **Monitor without peeking.** Check weekly for broken assets or traffic anomalies only. Do not stop early because a variant looks ahead. Stop when the planned sample and duration are both reached, or when the platform declares a result. Then classify:

   | Relative lift (platform-confirmed) | Action |
   |---|---|
   | > 10% | Strong winner: apply |
   | 5-10% | Meaningful winner: apply, keep monitoring 2 weeks |
   | 2-5% | Marginal: apply only if cost is low; note as weak evidence |
   | < 2% or not significant | Inconclusive: keep control, test a bolder change |

   These bands are industry rules of thumb (source snapshot 2026-03); the platform's significance verdict comes first. To cross-check raw counts (control `a`, treatment `b`):

   ```bash
   python3 ../aso-metadata-pack/scripts/aso_tool.py significance --a-conv 950 --a-n 3900 --b-conv 1060 --b-n 3900 --confidence 0.90
   ```

   It returns rates, relative lift, z, p-value and the confidence interval of the difference; the fallback formula is in [references/statistics.md](references/statistics.md). If the cross-check and the platform disagree, follow the platform and record the disagreement.

9. **Before/after plan for non-testable changes.** Use equal windows before and after (14 or 28 days), aligned on weekdays; exclude the release day and the indexing lag (Google Play metadata changes index within hours, iOS metadata ships with a version); split by traffic source (search vs browse vs referral); list every concurrent change (release, campaign, featuring, season, competitor launch). Label the result `directional`, never `significant`.

10. **Record the plan and the result.** Write the test log from [references/test-record.md](references/test-record.md) into the project test folder (default `aso/<app-slug>/03-test/`, or the folder and file name the caller passed, for example `test-plan.md`). Fill the plan sections before launch and the result sections when the test ends. Then add one record per tested element of a finished test to the example library of `aso-metadata-pack`: `../aso-metadata-pack/references/ornekler/<category>/<YYYY-MM-DD>-<element>-<short-slug>.json`, following the schema in that folder's `README.md` (a filled example is in `test-record.md`). If the plugin folder is read-only or replaced on update, write the record to the project's `aso/ornekler/<category>/` instead (same layout). Later caption and visual work loads these records as few-shot references.

## Verification

- The plan names one element, a numeric hypothesis, the primary metric and the decision threshold.
- The element is natively testable on the chosen platform, or the plan is explicitly a before/after with the `directional` label.
- Sample size and duration show their inputs, and duration is within platform limits.
- The decision quotes the platform's result first, then the cross-check.
- Each finding carries a label: `verified` (console data), `estimated` (computed from assumed inputs) or `assumption`.
- A test log exists in the project folder and, for finished tests, a record exists in the example library.

## Pitfalls

- Planning a title or subtitle test as a native iOS test; it cannot run there.
- Using a sample size table copied from somewhere instead of computing it from your baseline and MDE.
- Stopping on the first day a variant leads (peeking inflates false positives).
- Changing screenshots, shipping a release or starting a campaign mid-test.
- Reading relative and absolute lift as the same number (24.4% to 27.2% is +2.8 points, +11.6% relative).
- Google Play experiments only see signed-in users; treat the result as a strong signal, not a census.
- Novelty: a striking icon can win for two weeks and fade; monitor after applying.
- Results from one locale or category do not transfer automatically; re-test in large markets.
- Plugin folders can be replaced on update; the project test folder is the source of truth for test history.

## References

- [references/platform-test-rules.md](references/platform-test-rules.md): native test limits per store, with last verification date.
- [references/statistics.md](references/statistics.md): sample size, duration and significance formulas with a stdlib fallback script.
- [references/test-record.md](references/test-record.md): test log template and example library record.
