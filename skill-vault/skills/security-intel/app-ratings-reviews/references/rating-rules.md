# Rating thresholds and prompt rules

Last verified: 2026-03. Platform rules come from official store documentation; benchmark figures are industry estimates from ASO data vendors and are for direction only. Rules marked (verify) were not in that snapshot; confirm them in current docs before relying on them. Update this date when you re-check.

## Rating thresholds (benchmark snapshot 2026-03)

| Average | Meaning |
|---|---|
| Below 3.0 | About half of users reject apps in this range |
| Below 3.5 | Sharp visibility drop on both stores |
| 4.0 | Floor for featuring, user trust and viable conversion; most featured Google Play apps are 4.0+ |
| 4.1-4.9 | Healthy zone; 4.5+ is the target |
| 5.0 | Can look suspicious to users |

Conversion effect estimates (use as `estimated`, never as a forecast):

| Change | Estimated effect on conversion |
|---|---|
| 3.0 to 4.0 stars | Large gain (reported around +89%) |
| 4.0 to 4.5 stars | Around +20-30% |
| 0.4-star gap versus a competitor in the same search | Around 25% fewer installs from that search |

## iOS

- The system review request is shown at most 3 times per user in any 365-day period, and the system decides whether it appears at all; a call is a request, not a guarantee.
- Do not trigger the system review request from a custom button or your own alert; it may not appear and custom review prompts are not allowed. A user-initiated "Write a review" link to the store page (for example in settings) is a separate, allowed route (verify).
- Developers can reply to every review in the store console; replies can be edited.
- The summary rating is per territory (country). Analyze each country separately.
- When releasing a new version you can reset the summary rating; written reviews stay, all previous ratings stop counting, including good ones (verify). Use it only with a release that fixes the cause of a drop.

## Google Play

- The in-app review API has a time-bound quota that is not published; a call may not show the dialog. Do not trigger it from a button (verify).
- Do not ask any question before or while showing the review dialog (for example "Do you like the app?"), do not predict or steer the rating, and do not alter the dialog (verify).
- Developer replies are limited to 350 characters (verify).
- The displayed rating gives more weight to recent ratings, and users may see ratings specific to their country and device type (verify). A fix can recover the rating faster than on a lifetime average.
- Crash rate above 1.09% or ANR rate above 0.47% (28-day rolling) reduces visibility; bad vitals and bad ratings usually move together.

## Prompt timing policy template

```markdown
# Rating prompt policy: <App>

- Trigger event: <success moment, e.g. third completed <key task>>
- Minimum engagement before first request: <e.g. 3 sessions on 2 different days>
- Excluded moments: first launch, onboarding, errors or crashes in the session, mid-task, checkout, open support case
- Mechanism: native in-app review API only; no pre-question, no gating, no rewards
- Per-user cap: <e.g. one request per 120 days>, within the platform limits above
- Settings link: "Write a review" opens the store page (user-initiated)
- Measurement: log "review_requested"; compare rating average and rating volume 14 and 28 days before and after the change, per country
- Owner and review date: <role>, <YYYY-MM-DD>
```
