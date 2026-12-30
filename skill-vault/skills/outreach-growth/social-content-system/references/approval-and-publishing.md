# Ready, approval and publishing

Publishing, scheduling, commenting, replying and sending a DM are irreversible external actions (gate G1). The rule is the same on every platform: the account holder approves the exact payload in z2o-outreach-growth, on their own terminal (ssh signature) or phone page (passkey), and the z2o-outreach-growth runtime makes the one write call and reads the result back. This method prepares the payload, records the intent (`ready`) and copies the evidence afterwards; it never records an approval itself.

Not approval, whatever the wording: moving an item folder (for example into `approved/`), writing or editing an approval.md file, `content_item.py mark-ready`, a reviewer verdict, a campaign pack sign-off, or a chat message such as "yes", "approved" or "onayla". None of them publishes anything, and `content_item.py` refuses `scheduled` and `published` without z2o-outreach-growth evidence.

## The ready card for a content item

Before `mark-ready`, show the account holder what will be ingested, filled from the item:

```
Action:      publish | schedule | reply | comment | dm
Account:     <platform> @<handle> via z2o-outreach-growth (<account alias>)
Payload:     item <id>, payload hash <content_item.py hash>
  Text:      <copy or caption, verbatim>
  Hashtags:  <list>
  Assets:    <path, type, alt text, license or generator> per asset
  Disclosure:<paid partnership label yes/no, AI label yes/no; platform_options>
  Target:    <post, comment or person answered, for reply, comment, dm>
When:        <datetime> <timezone>
Checks:      lint <verdict>, ai_patterns <verdict>, review <verdict>, policy <verdict> (+ CONSTRAIN lines)
Rollback:    <see table below>
This is not an approval. After mark-ready and ingest, approve it in z2o-outreach-growth on your own terminal or phone page.
```

Then:

1. `content_item.py mark-ready <item> --by "<editor>"`: needs status review, policy ALLOW or CONSTRAIN, review PASS or WARN; stores the payload hash.
2. Resolve the route (see "One architecture, two routes" below). On the scheduler route run `social_queue.py check <item.json>` (platform limits and policy, writes nothing), fix its errors, create the draft and stop here. On the z2o-outreach-growth route: `social_queue.py ingest <item.json>`: z2o-outreach-growth validates the item against the platform spec and policy and creates one unit per account variant. After its cool-down the unit waits for approval.
3. The account holder approves the unit in z2o-outreach-growth on their own terminal or phone page. The agent does not run that step and does not ask for it in chat.
4. z2o-outreach-growth `status --sync` (or the user) records the result: `content_item.py transition <item> --to scheduled --z2o-outreach-growth-approval <approval id> --binding-sha <sha256>`, later `--to published` with the same evidence and `--ref <post URL>`. The transition checks `<social dir>/public/units.json`: same item, same binding sha, the item's current payload hash, and a unit state that backs the status.

A batch approval in z2o-outreach-growth covers only platform variants of one item (at most 5), each shown separately on the approval page.

## Connectors

| Connector | Write path | Read back | Item status |
|---|---|---|---|
| z2o-outreach-growth | The runtime's executor for the account: Composio REST API (Facebook Page, Instagram Business), own apps (YouTube, TikTok, LinkedIn company pages), manual handoff (X, Threads) | The unit state and post URL in z2o-outreach-growth `status --json` | `scheduled` while the unit is approved or queued remotely; `published` when the unit is published |
| composio | Read calls only (accounts, own media, insights, comments); publishing goes through z2o-outreach-growth | - | - |
| native | The account holder schedules in the platform's own scheduler, then marks the post in z2o-outreach-growth with a signed resolve | The URL they read back | `published` only with z2o-outreach-growth evidence |
| manual | The account holder posts the handed-off payload (write `links.handoff_file`), then marks it in z2o-outreach-growth with a signed resolve | The URL they read back | stays `ready` until `published` with z2o-outreach-growth evidence |
| postiz | A Postiz draft only (every post type set to draft); the account holder schedules or publishes in Postiz | The draft id, written to `links.scheduler_draft_id`; later `postiz posts:list` | stays `ready` until a `posts:list` read-back shows the post: QUEUE records `scheduled`, PUBLISHED records `published` (`--postiz-readback`, evidence in `postiz_evidence`); Postiz holds the decision, the read-back only records it |

## One architecture, two routes

Every post takes exactly one route, and one shared resolver decides it: `publishing_route` / `item_route` in the profile reader (`python3 <core scripts>/profile.py --route <account> [--connected a,b] [--scheduler-failed "<reason>"]`). `content_item.py` (next step), z2o-outreach-growth ingest and the campaign pack handoff all call it; none keeps its own copy of the rule.

| Situation | Route | One-line reason |
|---|---|---|
| The account is connected in the cloud scheduler named by `publishing.scheduler` (for example Postiz Cloud, connector `postiz`): the scheduler's live account list, else `publishing.scheduler_accounts`, else the item's connector | scheduler: a draft only (every post type draft), draft id into `links.scheduler_draft_id`; the account holder schedules or publishes there; the item stays `ready` until a Postiz read-back (`--postiz-readback`) | `account ... is connected in <scheduler>` |
| No cloud scheduler set, or it does not list the account | z2o-outreach-growth | `no cloud scheduler ...` or `account ... is not connected in <scheduler>` |
| The scheduler call failed or hit a quota | z2o-outreach-growth, backup: `social_queue.py ingest <item.json> --scheduler-failed "<reason>"` | `<scheduler> failed (<reason>): z2o-outreach-growth is the backup route for this post` |
| A scheduler draft already exists (`links.scheduler_draft_id`) | scheduler, never ingested | `... one route per post` |

z2o-outreach-growth ingest refuses an item whose resolved route is the scheduler (`route_scheduler`), so a post is never in both. Neither route ever publishes from an agent: the scheduler route stops at a draft, the z2o-outreach-growth route waits for the account holder's approval.

A personal LinkedIn profile is not published by z2o-outreach-growth: ingest refuses it. The account holder posts such a draft by hand.

If a write call fails or a hook or the user refuses it, record nothing new, report the error, and do not retry through another tool, a CLI or a raw HTTP call. A retry is a new z2o-outreach-growth approval.

## Calendar slot mapping

| Item status | Calendar slot state (`calendar_gen.py advance`) |
|---|---|
| draft | draft |
| review | in_review |
| ready | in_review (note: waiting for z2o-outreach-growth approval) |
| scheduled | approved, then handed_off (the z2o-outreach-growth approval id as note) |
| published | published (`--ref` with the URL) |

The slot reaches `approved` only from z2o-outreach-growth evidence (the item's `scheduled` transition), never from a chat yes, a moved folder or an approval.md file.

## Rollback per action

| Action | Rollback | Note |
|---|---|---|
| Scheduled post | Cancel the unit in z2o-outreach-growth before its time (`social_queue.py cancel <unit id>`); a remote schedule becomes held through a signed unschedule card | Then `transition --to ready` (unchanged) or `--to review` |
| Published post | Delete or archive the post through a separate signed z2o-outreach-growth card, or by the account holder | Engagement already received is lost; say so on the card |
| Comment or reply | Delete the own comment | Notifications already sent cannot be recalled |
| DM | None reliable | Treat as irreversible; the card says so |
| Profile field change | Restore the previous text kept in the item `notes` | The account holder edits the field |

## Legacy items

Items written under the old contract may sit in status `approved` with an in-item G1 record. `content_item.py migrate <item>` (or `--root social`) moves a fresh one to `ready` and a stale one to `review`; it never changes the connector. The old record stays in `approvals` as history; it is not an z2o-outreach-growth approval.

## Read-only first

Testing a connection, listing accounts, reading own media, insights and comments, and looking up public professional accounts are read calls and need no approval; they still follow the policy gate (official API only). A write call is never used to test anything.
