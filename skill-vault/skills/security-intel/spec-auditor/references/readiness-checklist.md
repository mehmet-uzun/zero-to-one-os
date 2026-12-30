# Readiness review: question bank

Walk routine steps 1-9 from SKILL.md. At each step ask the neutral question and, when a domain is detected, the module question. A question the document fails to answer is a finding candidate; write it in scenario form ("when the user does X during Y, Z is undefined") or drop it.

## Contents
- Neutral layer
- Module A: mobile app
- Module B: web front-end
- Module C: backend or API
- Module D: admin or B2B
- Detection signals

## Neutral layer

| # | Step | Question |
|---|---|---|
| 1 | Empty state | What shows with zero records? What does a first-time user see? Is there guidance or a call to action? |
| 2 | Maximum or overload | What if there are 10,000 items or a 200-character value? Is there a cap, truncation or paging policy? |
| 3 | Failure or exception | What if required data cannot be fetched or processing fails? How does the user learn of it and recover? |
| 4 | Permission or eligibility | What if an ineligible user arrives, or eligibility disappears mid-flow? Does what is visible differ by tier or role? |
| 5 | Concurrency or duplication | What if the same action runs twice, two actors change one target, or the action is cancelled midway? |
| 6 | Interruption or resume | Where is state left when the flow is interrupted? How are preconditions guaranteed on re-entry mid-flow? |
| 7 | Existing users or migration | What happens when an existing user or data meets this change? Migration, backward compatibility, rollback? |
| 8 | Copy, localization, accessibility | Does the layout survive longer or translated copy? Alt text, contrast, large text? |
| 9 | Out-of-boundary impact | Which adjacent features or policies does this touch? Any contradiction with their definitions? |

## Module A: mobile app

Signals: screen, tab, bottom sheet, push notification, deep link, app kill or background, permission dialog, app store, offline, rotation, iOS or Android.

| # | Question |
|---|---|
| 1 | Zero-item list: is an empty screen and call to action defined? First launch before onboarding completes? |
| 2 | Paging unit for infinite scroll? Placeholders for hundreds of images? Truncation line count for long text? |
| 3 | Offline entry: cached content or an error screen? UI per 5xx and per timeout? Retry button or automatic retry? |
| 4 | Fallback when an OS permission (camera, notification, location) is denied, including "don't ask again"? Session expiring on this screen? |
| 5 | Duplicate-request prevention on repeated taps? Rollback of an optimistic update that fails? |
| 6 | Draft saved when the app is killed or backgrounded mid-input? Preceding data loaded when entering mid-flow by push or deep link? Response arriving after back navigation? |
| 7 | Old app version against the new server? Forced-update guidance? Local database schema migration? |
| 8 | Buttons under the system large-font setting? Screen-reader labels? Layout with long translated strings? |
| 9 | Effect on other tabs' state, home widgets, app-icon badge? |

## Module B: web front-end

Signals: page, URL, routing, browser, responsive, modal, form validation, SEO, refresh, back button, duplicate tabs, cookie or session.

| # | Question |
|---|---|
| 1 | Copy for zero search results versus zero filter results? Empty dashboard before and after login? |
| 2 | Virtual scroll or server paging for thousands of rows? Wrapping or tooltip for long cell values? Upload size cap? |
| 3 | Inputs preserved when a submit fails? Partial failure (only some items)? Auto-save conflict after a dropped connection? |
| 4 | Redirect when entering a no-permission page by direct URL? Submitting after session expiry? |
| 5 | Same form edited in several tabs? Double-submit prevention? Optimistic UI failure handling? |
| 6 | Form state and scroll position on refresh or back? Multi-step wizard entered mid-way by link? Resume after the browser was closed? |
| 7 | Redirect map for old URLs and bookmarks? Cached old assets against a new API? |
| 8 | Keyboard navigation and focus trap? ARIA labels, contrast? Narrow widths? Right-to-left languages? |
| 9 | Shared components or global state affected? All entry points from other pages covered? |

## Module C: backend or API

Signals: endpoint, request or response, batch, queue, consistency, transaction, idempotency, settlement, aggregation, webhook, migration, SLA, calculation rules.

| # | Question |
|---|---|
| 1 | Response with zero records (empty array or 404)? Default for the first calculation with no baseline? |
| 2 | Pagination cap and default? Rate limit for bulk requests? Split when batch size is exceeded? Payload cap? |
| 3 | Partial commit prevented (transaction boundary) when an external dependency fails? Idempotency of a retry after timeout? Error code and message convention? |
| 4 | Expired token? Privilege-escalation requests? Data isolation across tenants? |
| 5 | Idempotency key when the same request arrives twice? Lock or version conflict on concurrent edits? Read-modify-write races? |
| 6 | Re-run of an interrupted batch without duplicate processing? Checkpoints? Query for partial completion? For a scheduled batch: which timezone, DST days, and are records written during the run counted now or next run? |
| 7 | Schema migration ordering and rollback? Old-client compatibility? In-flight records? |
| 8 | (weak) Localized error messages? Currency, timezone and decimal conventions? |
| 9 | Dependencies in both directions? Event or webhook consumers affected? Downstream consistency of settlement and aggregation? |

## Module D: admin or B2B

Signals: admin, operations, dashboard, permission tier, audit log, tenant, bulk processing, CSV upload or download, settings, approval workflow.

| # | Question |
|---|---|
| 1 | First screen of a new tenant with no data? "Zero filter results" distinguished from "genuinely zero"? |
| 2 | Tens of thousands of rows? Export cap? Progress and partial failure of bulk actions? |
| 3 | CSV upload with some bad rows: full rollback or partial commit? Failed-row report? Resume after a bulk action fails midway? |
| 4 | Visibility and action matrix per admin tier? Delegated permissions? Effect of revocation: immediate? |
| 5 | Two operators changing one setting at once? Two processing the same pending approval? |
| 6 | State of an interrupted multi-step approval? Resume point after an interrupted bulk action? |
| 7 | Does a policy change apply retroactively to existing tenant settings? Audit-log format compatibility? Operational continuity during migration? |
| 8 | Is the confirmation copy for destructive actions unambiguous? Timezone and currency in multi-country operation? |
| 9 | Effect of the setting on the end-user app? Reflected in the audit log and settlement? |

## Detection signals

When several modules match, activate all of them. If detection fails, run the neutral layer only but keep the scenario form. Document content outranks execution environment signals; never conclude a domain from the environment alone.
