---
name: aso-launch-maintenance
description: "Plan an app store launch or an ongoing ASO routine: dated launch timeline, prelaunch submission checklist, soft launch, maintenance calendar, in-app events. TR: lansman planı, gönderim kontrol listesi, yumuşak lansman, uygulama içi etkinlik takvimi, ASO bakım rutini."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# ASO Launch and Maintenance

Turn an app's maturity and target date into a launch timeline with real calendar dates, a submission checklist, and a recurring ASO maintenance calendar.

## When to use

- An app is heading to the stores and needs a dated launch plan or a prelaunch submission checklist.
- Planning a soft launch (test markets, staged rollout) before a global release.
- A live app needs a recurring ASO routine: daily, weekly, bi-weekly, monthly, quarterly tasks.
- Scheduling in-app events (iOS) or promotional content (Google Play) and seasonal listing updates.

## When not to use

- Writing the listing copy: use `aso-metadata-pack`.
- Review replies, rating drops or rating prompt timing: use `app-ratings-reviews`.
- Designing or reading a listing experiment: use `store-listing-experiment`.
- Keyword or competitor research: use `aso-keyword-researcher`.
- A full multi-phase ASO run: the `/aso-plan` command chains this skill with the others.

## Requirements

- `bash` (3.2 or later) and `date` (GNU coreutils or BSD/macOS) for `scripts/launch_dates.sh`. Check: `bash -n scripts/launch_dates.sh && bash scripts/launch_dates.sh 2026-12-15 --today 2026-10-01 --event 2027-02-01` must print L-28 as 2026-11-17 (Tue) and an iOS event deadline of 2027-01-15 (Fri).
- No paid service needed.

## Inputs

| Input | Values | If missing |
|---|---|---|
| App name and platforms | iOS, Google Play, both | Ask |
| Maturity | `pre-launch`, `soft-launch`, `live` | Ask; never guess |
| Target launch date | `YYYY-MM-DD` or `TBD` | `TBD`: estimate and label `assumption` |
| Target markets and time zones | e.g. US, DE | Ask; affects launch hour and holidays |
| Output folder | path | Default `aso/<app-slug>/04-lansman/` (launch) and `aso/<app-slug>/05-bakim/` (maintenance), or the folder the caller passed |
| Existing outputs | research, metadata, test plans | Read them if present; do not redo their work |

## Steps

1. **Get today's date from the system**, never from memory or a template:

   ```bash
   date +%Y-%m-%d
   ```

2. **Compute the milestone dates with the bundled script** (bash and `date` only; GNU or BSD/macOS):

   ```bash
   bash scripts/launch_dates.sh <YYYY-MM-DD|TBD> [--weeks N] [--event YYYY-MM-DD ...]
   ```

   It prints today's date, the launch date and weekday, days to launch, warnings (past date, weekend launch, under 28 days), a milestone table anchored on launch day L (L-28 to L+30, weekend dates moved to a working day, past ones marked `OVERDUE`), the next 3 weekly, bi-weekly, monthly and quarterly maintenance dates, and, for each `--event` start date, the submission deadlines (iOS in-app event, Google Play featuring request, Google Play standard review). With `TBD` it estimates today + N weeks (default 6) moved to the next Tuesday and prints `ASSUMPTION`; carry that label into every output. For a `live` app pass the next release date instead of a launch date. Use these dates verbatim; never write "Week 1" or "Day 3".

3. **Pick the plan shape by maturity.**

   | Maturity | Timeline | Checklist | Maintenance |
   |---|---|---|---|
   | `pre-launch` | Full L-28 to L+30 | Full | Starts after L+7 |
   | `soft-launch` | Soft-launch window, then global date | Full, plus soft-launch gates | Starts in the soft-launch markets |
   | `live` | Only for a relaunch or major update | Update subset (metadata, assets, What's New) | Starts now |

4. **Build the launch timeline** (`timeline.md`). For every milestone row from the script, list concrete tasks, an owner role and a done criterion:
   - **L-28:** keywords and metadata final (from `aso-metadata-pack`), visual assets briefed, analytics SDK events defined (installs, activation, key action, rating prompt shown).
   - **L-21:** release candidate in internal testing (iOS beta testing, Google Play internal testing track), crash triage, compliance forms started.
   - **L-14:** submit for store review. Store review times are estimates (iOS typically 1-3 days; Google Play initial review can take up to about a week, updates are faster): keep at least 5 working days of buffer before L.
   - **L-7:** approval target; staged rollout plan; announcements scheduled; review monitoring and reply templates ready (`app-ratings-reviews`); rating prompt trigger agreed.
   - **L-3 and L-1:** final validation in every target locale (listing preview, links, pricing, availability), go/no-go.
   - **L:** verify the app is live in each store and market, announce, start the review reply cycle.
   - **L+1 to L+7:** daily monitoring of installs, conversion, crashes and ANRs, reviews (replies within 24 hours).
   - **L+7:** retrospective against projections; list quick fixes and the first metadata update.
   - **L+14:** first update shipped with refreshed metadata or What's New.

   Launch timing rules: Tuesday or Wednesday; morning in the main target market's time zone; avoid public holidays in target markets and known large competitor launches; align with category seasons (e.g. fitness in January, education before term starts).

5. **Soft launch (when maturity is `soft-launch`).** Choose 1-3 test markets that resemble the target market but are smaller and share its language. Google Play: staged rollout (for example 10%, then 50%, then 100%) with a gate at each step on crash and ANR rates and on rating. iOS: release in the test markets' territories only, then expand availability; phased release applies to automatic updates of an existing app, not to the first release. Define pass criteria before starting (crash rate, D1 retention, store conversion, average rating) and the date each gate is checked.

6. **Prelaunch submission checklist** (`prelaunch-checklist.md`): copy [references/prelaunch-checklist.md](references/prelaunch-checklist.md), keep only the platforms in scope, and fill in counts (`XX/limit`) where known. Each item needs a done criterion. Report status as `X of Y done` and list blockers.

7. **Maintenance calendar** (`maintenance-calendar.md`): instantiate [references/maintenance-calendar.md](references/maintenance-calendar.md) with the 3 dates per cadence from the script. Add an events plan: 2-4 in-app events or promotional content items per month for apps whose category supports them (rules in the reference). Pick the start dates, rerun the script with one `--event` per start date, and copy each submission deadline into the plan; a deadline already passed means a later start date or no featuring request.

8. **Contingency plan** (append to `timeline.md`):

   | Trigger | Response |
   |---|---|
   | Store review delayed or rejected | Use the buffer; fix and resubmit the same day; if one store is late, launch the other first only if marketing allows a split |
   | Critical bug after release | Halt the staged rollout; hotfix; push launch announcements back 3-5 days |
   | Crash or ANR rate above the Google Play threshold | Pause rollout, fix, re-check the 28-day rolling rate |
   | Store conversion below plan | Plan an icon or screenshot test with `store-listing-experiment` |
   | Average rating falls below 4.0 | Hand off to `app-ratings-reviews` for a rating drop analysis |

9. **Write files and summarize.** Save `timeline.md`, `prelaunch-checklist.md` (launch folder) and `maintenance-calendar.md` (maintenance folder). Reply with today's date, launch date, days left, the 3 nearest milestones, open blockers and every `assumption` label.

## Verification

- No placeholder dates remain:

  ```bash
  grep -nE 'Week [0-9]|Day [0-9]|\{\{|\[Date\]|YYYY-MM-DD' <output files>
  ```

  must print nothing (except inside quoted templates you intentionally kept).
- Every date is a real ISO date with the correct weekday (taken from the script output, not typed by hand), and none is earlier than today unless marked `OVERDUE`.
- A review buffer of at least 5 working days exists between submission and launch.
- `TBD` launches are labeled `assumption` everywhere they appear.
- The checklist covers metadata, visual assets, technical, compliance, business setup, analytics and marketing for each platform in scope.
- The maintenance calendar has the next 3 dated occurrences of each cadence, and every planned event has its submission deadlines from the script.

## Pitfalls

- Copying a timeline template with its example dates; the dates must come from today and the target date.
- Planning launch day on a Friday or weekend, or at a time that is night in the main market.
- Forgetting that iOS keyword, title and subtitle changes need an app version, while promotional text does not; Google Play listing text changes need no build.
- Scheduling an in-app event without its submission lead time, so it misses its own start date.
- Treating Android vitals as an engineering-only concern; crash and ANR rates above threshold reduce store visibility.
- Using an old Google Play title limit of 50 characters; the limit is 30.
- Writing review reply templates here; they belong to `app-ratings-reviews`.

## References

- [references/prelaunch-checklist.md](references/prelaunch-checklist.md): submission checklist by category and platform.
- [references/maintenance-calendar.md](references/maintenance-calendar.md): cadence tasks, in-app event and promotional content rules, quality thresholds, with last verification date.
- `scripts/launch_dates.sh`: milestone, maintenance and event deadline calculator (usage in its header; `--help`).
