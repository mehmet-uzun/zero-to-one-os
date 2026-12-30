# Automation recipes and CRM data handling

Platform-neutral recipes (trigger, actions, outcome) that map onto any CRM's workflow builder or a general integration tool, plus data hygiene rules and API filter pitfalls. Building or changing a live automation is a persistent change: propose the recipe, get the user's approval, test on a small segment, then read back.

## Recipes

### 1. MQL alert and assignment
**Trigger:** lifecycle stage changes to MQL.
**Actions:** assign the owner by routing rules; notify the owner with lead context (recent pages, downloads, score breakdown); create a follow-up task due in 4 business hours; pause marketing nurture; optionally post to the team channel.
**Outcome:** every MQL has an owner and a clock within seconds.
**Note:** exclude leads that already have an active owner.

### 2. MQL SLA escalation
**Trigger:** MQL with no logged contact after the SLA window.
**Actions:** remind the owner; at 24 hours alert the manager; at 48 hours reassign through the rotation and create an urgent task for the new owner.
**Note:** exclude records whose last activity is a call or meeting.

### 3. Score threshold to MQL
**Trigger:** score reaches the MQL threshold.
**Actions:** set stage to MQL; stamp the MQL date; suppress from nurture; fire recipe 1.
**Note:** suppress existing customers and competitor domains.

### 4. Meeting booked
**Trigger:** a meeting is booked through the scheduling tool.
**Actions:** match the invitee to an existing record (or create one and route it); notify the owner with context; promote Lead to MQL; create a prep task one hour before.
**Note:** if the contact already has an owner, the meeting goes to that owner, overriding round-robin.

### 5. Closed-won handoff
**Trigger:** deal stage changes to closed won.
**Actions:** set contacts to Customer; stamp the customer-since date; assign a CS owner by segment; create "schedule kickoff" due in 2 business days; start onboarding; remove from all sales sequences; send CS the deal notes, contract value and stakeholders.

### 6. Stale deal alert
**Trigger:** days in stage exceed 2x the stage average (or per-stage limits such as discovery 14, proposal 10, negotiation 21 days).
**Actions:** alert the owner; task "update or close" due in 3 business days; after 7 days without update, alert the manager; add to a stale-deals list.

### 7. Recycle rejected MQLs
**Trigger:** a rejection reason code is set.
**Actions:** set stage to Recycled; reset engagement score, keep fit; enroll in recycling nurture; stamp the recycle date; re-fire recipe 3 if the threshold is crossed again.

### 8. Daily activity digest
**Trigger:** schedule, each business morning.
**Actions:** for SQLs and opportunities with meaningful activity in the last 24 hours (not a single homepage visit), send each owner a digest of pages, downloads and email engagement.

### 9. Close-lost loop
**Trigger:** deal stage changes to closed lost.
**Actions:** require a loss reason and competitor; add to the win/loss list; schedule revival scoring per [lifecycle-and-sla.md](lifecycle-and-sla.md).

### 10. No-show follow-up
**Trigger:** meeting time passed and no notes logged within 30 minutes.
**Actions:** draft a "sorry we missed you" email for the owner to send; task to reschedule next business day; flag on a second no-show.

Any recipe that sends email to prospects runs through the outbound send controls (suppression list, approval, quiet hours). Sequence content belongs to `cold-outreach` or `lifecycle-messaging`.

## Data hygiene

### Deduplication
- Match keys: email domain plus company name plus phone as the primary key set.
- Merge priority: the CRM record wins over the marketing automation record; the most recent activity wins per field.
- Run automated dedup weekly with manual review of edge cases. Merges are destructive: export the affected records first and get the user's approval for bulk merges.

### Required fields
- Enforce required fields per lifecycle stage and per pipeline stage; block advancement when empty.
- Use progressive profiling; do not demand everything on the first form.
- Prefer picklists over free text for stage, source, industry, loss reason and country.

### Quarterly audit
- Merge duplicates.
- Re-validate email deliverability on stale contacts.
- Archive contacts with no activity in 12+ months.
- Review the lifecycle stage distribution for bottlenecks.
- Spot-check enrichment accuracy on a sample.

## A spreadsheet as a lightweight CRM

When there is no CRM, a shared sheet works if it is append-only:

1. Read the existing rows first: confirm the header (for example date, account, stage, amount, close quarter, owner), the date format and whether the deal already has rows.
2. Append one new row per status change; never overwrite earlier rows, so the history doubles as stage history for conversion and velocity.
3. Keep stage names identical to the agreed stage list.
4. Export to the analyzer's JSON format for analysis mode.

## CRM and API filter pitfalls

- **Unknown filter fields can be silently ignored** by some APIs and connectors, returning the full unfiltered set with a success status. The same happens when a filter expects an ID and receives a display name (a country, industry or owner name): the value is dropped and the query runs unfiltered. Resolve names to IDs first, then test every new filter: run the query with and without it and compare counts; equal counts mean the filter did nothing.
- **Custom fields** often need a special reference syntax (an ID-based form rather than the display label); organization-level fields may need a prefix.
- **Address fields** are frequently top-level (city, state, country, zip), not nested under an address object.
- **Country filters** usually expect ISO 3166-1 alpha-2 codes ("US", "GB"), not names.
- **Object names differ from the UI** (for example "projects" stored under another entity name); check the API reference.
- **Pagination** defaults are small (often 50, max 100 per page); always page through to completion and compare the total with the record count shown in the CRM.
- **Deleting sub-items** (emails, phones, tags) usually requires the item's ID; read the record first.
- **Embedded or related data** options differ per object; unsupported options may be ignored without error.
