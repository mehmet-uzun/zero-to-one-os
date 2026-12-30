# Data sources, packages and connection options

Reference for `data-connect`. Source: playbook `07-f1b-teshis.md` 7.1 and `17-veri-katmani.md`. Vendor names are data sources the playbook documents; check each console's current export screen at run time.

## Minimum data package by branch (F1-B)

| Branch | Required | Add when available |
|---|---|---|
| C | App Store sales and trends summary (daily or weekly), subscription and subscription event reports, App Store analytics with peer benchmark values, subscription platform chart exports (MRR, trial conversion, churn, revenue, refunds, cohorts), 1-2 star reviews of the last 90 days | Google Play bulk reports (installs, ratings, crashes, reviews, store performance, subscriptions), Android vitals (28 days), crash and hang values from the IDE organizer, analytics funnel and cohorts, ad spend exports |
| B | Billing MRR, churn, expansion; product analytics activation and cohorts; support ticket tags; CRM pipeline summary | search console performance (brand filter), review-site ratings, marketplace installs, field web vitals |
| T | Directory or channel usage screens (installs, versions, runs, error rate), own server or trace export of tool calls and errors, external checkout | issue and star trends, extension store statistics, registry entries |

## Export notes

| Source | How | Pitfalls |
|---|---|---|
| App Store sales and trends | console report download | gzip with tab-separated text; days in Pacific time; keep the original name in the MANIFEST |
| App Store analytics and peers | analytics screen values | when no export exists, write the values into a `peer-benchmarks` markdown table and attach a screenshot |
| App Store reviews | ratings and reviews screen | when no bulk download exists, copy the last 90 days of 1-2 star reviews into a CSV (date, country, version, stars, title, text) |
| Google Play bulk reports | "copy cloud storage URI" on the download reports page | files may be UTF-16 (decode into `_norm/`), 3-7 days late, financial reports zipped; needs the view-app-information permission (and financial data permission for finance) |
| Google Play vitals | vitals screen, 28 days | bulk reports hold no detailed crash or ANR rates; copy the screen values into a table |
| Subscription platform charts | per-chart CSV export | choose resolution and range on screen before export and put them in the file name |

## Source names for the file name rule

`asc`, `play`, `rc`, `adapty`, `superwall`, `posthog`, `firebase`, `amp`, `ga4`, `stripe`, `gsc`, `crm`, `destek`, `claude-usage`, `langfuse`, `cws`, `vsc`, `applead`, `meta`, `diger`. Another value is allowed but `metrics.py` warns.

Example: `asc__sales-summary-daily__2026-07-01_2026-09-30__2026-10-01.txt.gz`.

## Connection options (connection path only)

| Option | Covers | Read-only by | Data leaves the machine | Role |
|---|---|---|---|---|
| Manual export | every source | nature (agents read files) | no | default |
| Official server in read-only mode | sources whose official connector supports a read-only key, header or role | key, header or role | no (local client) | first choice when it exists |
| Own local read-only server (stdio, GET tools only) | stores and sources without an official read-only connector | only GET tools written | no | built in F5; store keys stay out of agent context |
| Third-party integration platform | ad platforms whose official connector cannot be restricted | tool allow list (report and insight tools only) | yes: `UYARI (dış veri)` on every run | only for those sources |
| ELT and warehouse | many sources, history | source identity | yes | only for a portfolio of 3+ apps |

Rules: every write tool needs a separate key in a separate store and a G1 or G2 package; review reading is read-only work, replying is G1. Secrets live in the operating system keychain or a password manager service account and are injected at run time, never written to disk or files; key names start with `ro-`; `state.data_connections[]` holds the key name and role, never the value.

## Four-step verification

```
1. connect          -> identity or list call returns; account and app match the G0 proof
2. try a write tool -> 403, or the tool is absent
3. role evidence    -> console role or scope screen attached to F1/veri-baglantilari.md
4. record           -> state.data_connections[] row: source, path, key name, role, verification date, data leaves: true|false
```

## Cadence

| Source | Rule |
|---|---|
| Store reviews through an API | at least weekly when the API returns only the last days; console exports keep history |
| Store analytics report requests | pull at least weekly or the request stops |
| Subscription platform charts | fewer charts than the rate limit per run; cache results |
| Manual weekly folder | complete file set before the weekly table runs |
