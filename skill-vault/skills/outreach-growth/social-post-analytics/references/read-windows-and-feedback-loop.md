# Read windows and the analytics feedback loop

Plan, produce, publish, measure, re-plan. This skill owns the measurement; calendar changes are proposals for `social-strategy-calendar`, applied only with user approval. Scheduled runs belong to the automation library.

## Before drafting
Pull recent performance for similar topics and formats and compare impressions, engagement rate, comments, shares, saves, profile clicks, follower delta, length, hook style, proof number, CTA type and topic bucket. Prefer structures that have actually worked; cleverness without distribution does not count.

## After publishing
1. Log post id or URL, publish time, hook, title, proof number, structure, CTA, topic bucket.
2. Read after the window:
   - 24-48 hours: click-through, early retention, early reactions.
   - 7 days: watch time or dwell, comments, saves, shares, qualified responses.
   - 28 days: topic durability, subscriber or follower gain, attributable leads.
3. Compare against a baseline cohort of similar posts (same platform, type, topic bucket, age).
4. Posts younger than 48h stay provisional.
5. Do not call a packaging or format validated before analytics were read.

## Promotion rule
A format, hook or CTA change is promoted only when the record has: baseline window, candidate window, winning metric, caveats, rollback rule (`assets/promotion_record_template.md`) and the candidate beat the baseline or produced a clearly better audience signal. Otherwise it stays a candidate.

## Freshness and failed pulls
Track publication date and last successful check separately. A failed or cached pull does not advance the check date. Report incomplete coverage; fall back to an ordinary read-only source within what the user authorised; do not broaden accounts or buy quota to bypass a blocker.

## Optional automated sources
Platform analytics APIs or MCPs may supply the export. They are optional; the CSV export path always works.

Postiz route: the post id comes from the `posts:list` read-back in the item (`postiz_evidence`), the numbers from the read-only `postiz analytics:post <post id>`, recorded per window with `content_item.py read --postiz-analytics`. The windows open 24 hours, 7 days and 28 days after the Postiz publish date; an earlier read is refused, and a failed read does not count as a read.
