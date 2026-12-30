---
name: mobile-observability
description: "Set up and read mobile stability for an app: crash and ANR reporting with symbols, crash-free sessions per release, Play core vitals thresholds, iOS hang rate, release health table; Mode B reads console exports. TR: mobil gözlemlenebilirlik, çökme oranı, ANR, crash-free, stabilite"
metadata:
  source: "z2o-vault:appbuilder"
  runtime: "antigravity"
---

# Mobile observability

Make crashes, ANRs and hangs visible per release with readable stack traces, compare them with the store thresholds that cost visibility, and write a stability table the K5 gate and later phases can read.

## When to use

- Step F5.16 through the `mobile_observability` slot (dal C, and B when there is a mobile client).
- Mode B F5 re-entry: the stability sprint starts here when the diagnosis found a vitals threshold breach.
- Maturity: draft; not yet validated by an acceptance run.

## When not to use

- Server or web uptime and logs: use the production health check and telemetry library methods.
- Product analytics funnels: `product_analytics` slot.
- Tool (T) error rates: measured from server logs and traces under the `analytics_instrumentation` slot (`tool_error` event).

## Requirements

- Code repo and branch from the prompt; the ADR in the code repo's `docs/adr/` (linked from `F5/mimari.md`) naming the crash reporter (for example Firebase Crashlytics or Sentry).
- Mode B: console exports (Play Console Android vitals for the last 28 days, App Store Connect or Xcode Organizer crash and hang figures) placed by the human under `F5/raw/`. Raw exports are read only by the main session or a V-profile agent (`appb-growth-lead`); `appb-build-lead` receives the aggregate numbers as text, never the raw path.

## Steps

1. **Reporter setup (code).** Add the crash reporter the ADR names; capture crashes, Android ANRs and non-fatal errors on the core action path. Upload symbols on every release build (iOS dSYM, Android mapping and native symbols) so stack traces are readable. Tag every report with the app version and build number.
2. **Privacy.** Reports carry no personal data (no email, no free text the user typed); custom keys are ids and states only. The reporter appears in the privacy manifest, the App Store privacy declaration and the Play Data safety form.
3. **Thresholds to compare against.**
   - Google Play core vitals, last 28 days: user-perceived crash rate 1.09 percent overall (8 percent per phone model), user-perceived ANR rate 0.47 percent overall (8 percent per model). Above the overall threshold the app may lose visibility and show a store warning. Read the current values from the official Android vitals page and write the date.
   - Excessive wake locks and memory thresholds where the official page lists them for the current period.
   - iOS: hang rate (seconds of unresponsiveness per hour, hangs over 250 ms) and crash rate against the App Store Connect peer benchmark; Apple publishes no official threshold, so no gate value is invented.
   - Crash-free sessions: vendor references (median about 99.95 percent, 25th percentile about 99.77 percent) are context only, labelled vendor data.
4. **Release health table.** Per release: crash-free sessions and users, crash rate, ANR rate (Android), hang rate (iOS), top three issues with counts and affected versions, and whether any store threshold is crossed. Mode B: fill it from the exports and name each source file and period.
5. **Decision rules.** Overall Play threshold crossed: freeze new features, stability sprint first, the top issue is P0. A new issue older than seven days is an emerging issue and P0. Below thresholds: list the top issues as backlog items.
6. **Test.** Trigger a test crash and a test non-fatal in a debug or beta build; confirm both appear with symbolicated stack traces and the right version tag. Record the command or action and the result.
7. Write `F5/stabilite-{date}.md`: setup summary (reporter, symbol upload, privacy declarations), the release health table, threshold comparison with sources and dates, test results, open items.

## Verification

- A test crash appears in the reporter with a readable (symbolicated) stack trace and the correct version.
- The release health table has a source and a period for every number.
- For Mode B with Android, the K5 vitals criterion (`K5.B_mod.vitals`) can be read directly from the table: crash and ANR rates against 1.09 and 0.47 percent.
- No personal data field is sent in crash custom keys.

## Pitfalls

- Shipping without symbol upload: traces are unreadable when they matter.
- Reading only crash-free users and missing ANRs on Android.
- Treating vendor benchmarks or an unofficial hang target as a gate threshold.
- Giving raw console exports to the build agent.
- Logging user text in crash breadcrumbs.

## References

- `{plugin_root}/docs/playbook/11-f5-mimari.md`: 11.10 build loop (mobile observability note), 11.12 Mode B stability sprint and platform thresholds.
- `{plugin_root}/docs/playbook/17-veri-katmani.md`: 17.2 source inventory (console exports, manual data mode).
- `{plugin_root}/docs/playbook/18-guvenlik-regulasyon.md`: 18.2 store policies (core vitals visibility), 18.4 data and privacy.
- Gate criterion: `K5.B_mod.vitals` in `.appbuilder/gates/K5.yaml`.
