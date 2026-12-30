---
name: social-content-system
description: "End-to-end social content pipeline: plan, idea, copy, platform format, visuals, video, review, policy, approval, scheduling, engagement and measurement on one content item contract. Sosyal içerik hattı, içerik üretimini baştan sona kur, içerik durumu, onaydan yayına."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Social content system

The orchestration hub that makes every social method work as one pipeline: one content item contract (`assets/content-item.schema.json`), one owner per stage, one project-relative content folder, and status changes that refuse to record a schedule or a publish that the account holder did not approve in z2o-outreach-growth, in its exact form, on their own terminal or phone page. This method owns the sequence and the handoffs; each stage's craft stays with its owner.

## When to use

- Running social content as an ongoing operation: plan the month, produce items, hand them to z2o-outreach-growth where the account holder approves and the runtime publishes, answer the comments, read the numbers, feed the next plan.
- "Where is each post right now", "what is waiting for approval", "what was published and how did it do": `scripts/content_item.py list`.
- Connecting a new account or connector (z2o-outreach-growth, a cloud scheduler that takes drafts, a read-only Composio connection, manual handoff) to the existing methods without inventing a second process. The publishing route of every post comes from one shared resolver (`profile.py --route <account>`, profile keys `publishing.*`), never from a local rule.
- Any time two or more social methods would run on the same item and their outputs must line up (copy and caption, script and captions, visuals and alt text, approval and the published payload).

## When not to use

- One brief that must become a coordinated pack for several channels at once (posts, video, community, optional ads) with a single approval pack and staged rollout: the `multichannel-campaign-pack` workflow. Its approved items can then be tracked here as content items.
- A single craft question with no pipeline around it: go straight to the stage owner (table below).
- Paid campaigns and ad accounts: the paid media methods.

## Requirements

- `python3` (standard library) for `scripts/content_item.py`. No network. Commands below are relative to this skill's folder: run them from the project root with that folder as prefix (`python3 <this folder>/scripts/content_item.py list --root social`), so `--root` and item paths resolve against the project.
- Publishing is one architecture with two routes, exactly one per post, decided by the profile reader's resolver (`python3 <core scripts>/profile.py --route <account>`, `content_item.py` uses the same function): an account connected in the cloud scheduler named by `publishing.scheduler` (listed in `publishing.scheduler_accounts` or in the scheduler's own account list) gets a scheduler draft only, and the account holder schedules or publishes there; every other account goes through z2o-outreach-growth, which is also the backup route when no scheduler is set, the scheduler does not support the account, or it fails or hits a quota (`social_queue.py ingest <item.json> --scheduler-failed "<reason>"`). z2o-outreach-growth refuses an item whose route is the scheduler.
- Optional, for scheduling and publishing: the z2o-outreach-growth plugin. `social_queue.py ingest` takes a `ready` item, the account holder approves it on their own terminal or phone page, and the z2o-outreach-growth runtime publishes (Facebook Page, Instagram Business, YouTube, TikTok, LinkedIn company pages; X and Threads as manual handoff). A personal LinkedIn profile is not published by z2o-outreach-growth. Without z2o-outreach-growth the furthest an item goes is `ready` plus a handoff the account holder posts; it is recorded as `published` only after z2o-outreach-growth has resolved that post with the holder's signature.

## Stage map (one owner per stage)

| # | Stage | Owner | Writes into the content folder |
|---|---|---|---|
| 1 | Strategy and calendar | `social-strategy-calendar` | `plan/brief.json`, `plan/cal.json`, `plan/cal-state.json` |
| 2 | Ideation (video and post ideas, hooks, beat sheet) | `social-video-ideation` | `ideas/ideas-scored.json`; per item `hooks.txt`, `script.txt`, `beats.json` |
| 3 | Copy | `social-post-writing` | item `copy`, `caption`, `hashtags`, `cta`; lint result as check `lint` |
| 4 | Platform layer | `instagram-playbook`; LinkedIn through the optional z2o-outreach-growth plugin; other platforms through stages 2-3 with their profile in `platform_profiles.json` | format-specific files (slides, story frames, cover text) |
| 5 | Visuals | the design hub `frontend-ui/design-direction-hub`, then `gorsel-uretim/banner-social-graphics`, `image-generate-edit`, `product-image-set`, `licensed-image-sourcing` | `assets/*` with type, source, license, alt text, credit, generator |
| 6 | Video | `video-ses/video-preproduction`, then `html-video-composition` (HyperFrames), `footage-edit-repurpose` or `video-captions-overlays`; the `video-production-pipeline` workflow for multi-scene videos | video file and captions in `assets/`, item `video` |
| 7 | AI-pattern cleanup, one pass | `ai-writing-pattern-editor` | check `ai_patterns` |
| 8 | Review | `social-post-editor` (independent edit) and `icerik-yazim/content-publish-reviewer` (PASS/WARN/FAIL) | check `review` |
| 9 | Policy | `social-platform-policy-gate` | check `policy` |
| 10 | Ready (intent, not approval) | `content_item.py mark-ready` after showing the exact payload | status `ready`, history entry with the payload hash |
| 11 | Route, then ingest, approval, publish | `profile.py --route <account>` picks one route. Scheduler route: a scheduler draft only, the account holder schedules or publishes there. z2o-outreach-growth route (also the backup): `social_queue.py ingest <item.json>`; the account holder approves on their own terminal or phone page; the runtime publishes | scheduler route: item stays `ready` with `links.scheduler_draft_id` until a Postiz `posts:list` read-back records `scheduled` (QUEUE) or `published` (PUBLISHED) with `--postiz-readback`; z2o-outreach-growth route: status `scheduled` or `published` recorded with `--z2o-outreach-growth-approval` and `--binding-sha` (z2o-outreach-growth `status --sync`) |
| 12 | Engagement | `social-listening-engagement`; Instagram comment, reply and DM routes in `instagram-playbook` | reply, comment and dm items (same contract and gate) |
| 13 | Measurement | `social-post-analytics`; Postiz route: `content_item.py read --postiz-analytics <analytics:post output>` once each window opened | `reports/*`, item `metrics.reads` (24-48h, 7d, 28d) |
| 14 | Back to the calendar | `social-strategy-calendar` weekly loop | pillar and format weight proposals, applied only with approval |

Inputs, outputs and done criteria per stage: [references/stage-map.md](references/stage-map.md).

## This pipeline or the campaign pack

| Situation | Use |
|---|---|
| Recurring content on one or two accounts, item by item, week by week | this pipeline |
| One launch or campaign brief that must become posts, video, community items and optional ads for several channels at once, with a claim inventory, cross-channel consistency and one approval pack | `multichannel-campaign-pack` workflow (stage pack, then stage handoff) |
| A campaign pack was approved and its items now need publishing, replies and measurement | import each approved pack item as a content item (copy, assets, schedule, `links.brief` to the pack), record the pack's policy and review results as checks, then run stages 10-13 here (mark-ready and z2o-outreach-growth ingest of the unchanged payload; the pack sign-off is not a publishing approval) |

Never run both on the same item: the pack owns drafting and its approval pack; this pipeline owns publishing, engagement and measurement afterwards.

## Steps

1. **Set up the content folder once.** Default `social/` at the project root; layout and `social.json` (accounts, connector, timezone, voice profile path, approver) in [references/content-folder.md](references/content-folder.md). Copy `assets/social.example.json`. The voice comes from a validated `writing-voice-profile`; positioning from `brand-product-context`.
2. **Plan.** Stage 1 produces the brief and the calendar. Each slot that will be produced becomes an item: `python3 scripts/content_item.py init --root social --id <id> --platform instagram --format reel --objective "..." --slot S004 --account <handle> --connector z2o-outreach-growth`.
3. **Produce.** Run stages 2 to 6 in order for the item's format; each owner writes into `social/items/<id>/` with the file names in the stage map, then the item's fields are filled (hook, copy, caption, hashtags, cta, assets, video, schedule). Skip a stage only when the format does not need it (a text post has no video stage).
4. **Clean, review, gate.** Stage 7 once, then `python3 scripts/content_item.py transition social/items/<id>/item.json --to review` (refuses missing hook, copy, alt text, license, captions). Record each check as it comes back: `content_item.py check <item> --name lint|ai_patterns|review|policy --verdict <VERDICT> --tool <name>`. Advance the calendar slot to `in_review` with `calendar_gen.py advance`.
5. **Mark ready (intent, not approval).** Show the exact payload (account, text, hashtags, assets with alt text, time and timezone, rollback), then `content_item.py mark-ready <item> --by "<editor>"`. It refuses without a policy check of ALLOW or CONSTRAIN and a review check of PASS or WARN, and stores the payload hash. It records an intent only; nothing in this method records an approval (`approve` is refused). Details: [references/approval-and-publishing.md](references/approval-and-publishing.md).
6. **Resolve the route, then hand off on that route only.** `content_item.py list` shows the resolved route in the next step (same resolver as `profile.py --route <account>`). Scheduler route: create the scheduler draft (every post type draft), write its id into `links.scheduler_draft_id`, never ingest; the item stays `ready` until the account holder schedules or publishes in Postiz, then `content_item.py transition <item> --to scheduled|published --postiz-readback <posts:list output>` records what the account holder did there (post id, state, channel, publish date in `postiz_evidence`); the read-back records, it never decides. If the draft call fails or hits a quota, the post takes the z2o-outreach-growth backup route with that reason. z2o-outreach-growth route: `social_queue.py ingest social/items/<id>/item.json` (add `--scheduler-failed "<reason>"` on the backup route; ingest refuses an item whose route is the scheduler). On the z2o-outreach-growth route approval happens only in z2o-outreach-growth, on the account holder's own terminal (ssh signature) or phone page (passkey); the agent never runs the approval step. Moving folders, writing approval.md, mark-ready or a chat "yes" / "onayla" is not approval and publishes nothing. The runtime publishes; z2o-outreach-growth `status --sync` then records `content_item.py transition <item> --to scheduled|published --z2o-outreach-growth-approval <id> --binding-sha <sha> [--ref <URL>]`. Any edit after ingest (text, time, asset file, platform options) changes the hash, and the transition refuses until the item is reviewed, marked ready and ingested again. Legacy items still in `approved`: `content_item.py migrate --root social`.
7. **Engage.** Replies, comments and DMs are items too (`--format reply|comment|dm`, `links.target` set) and pass the same review, policy, mark-ready and z2o-outreach-growth approval before any write call.
8. **Measure and loop.** Read the item at 24-48h, 7d and 28d (`content_item.py read <item> --window 7d --values '{...}' --source <export or API read>`; on the Postiz route `content_item.py read <item> --window 7d --postiz-analytics <postiz analytics:post output>`, refused before the window opens), run the analytics owner on the export, and return proposals to the calendar owner. Weights change only with the user's approval.

## Handoff rules

- The item file is the single source of truth between stages; a stage reads the fields and files named in the stage map and writes only its own.
- Status moves only through `content_item.py`; the calendar slot follows (mapping in [references/approval-and-publishing.md](references/approval-and-publishing.md)) with `calendar_gen.py advance`.
- A stage that finds a problem in an earlier stage sends the item back (`transition --to draft` or `reject`) with a note instead of patching another owner's output.
- `python3 scripts/content_item.py list --root social --output human` shows every item, its z2o-outreach-growth approval state (fresh, stale, none) and the next step.

## Verification

- `python3 scripts/content_item.py validate <item>` exits 0 for every item past draft; no item is left in the legacy `approved` status; `list` shows no stale ready or scheduled item.
- Every scheduled or published item has an `am_social_approvals` record (z2o-outreach-growth route) or a `postiz_evidence` record (Postiz route) whose `item_payload_hash` matched at the transition, published ones a reference read back (`--ref`, or the Postiz post id and release URL), and its checks (lint, ai_patterns, review, policy) recorded.
- `python3 scripts/test_content_item.py` passes (in this repository also `python3 -m unittest tests.test_content_item`).

## Pitfalls

- Treating mark-ready, a moved folder, an approval.md file or a chat yes as approval: none of them is. Only the account holder's approval in z2o-outreach-growth on their own terminal or phone page counts, and an edit after ingest needs a new ingest and approval.
- Running the humanizer twice or letting two methods own the same stage; the stage map names one owner.
- Recording `published` while the z2o-outreach-growth unit is only approved, scheduled_remote or inbox_delivered: use `scheduled`, then `published` once the unit state is published and the post URL is read back.
- Calling write tools to "test" a connection: test with a read call.
- Starting production before the brief exists, or planning a calendar inside this method instead of the strategy owner.

## References

- [references/stage-map.md](references/stage-map.md): per-stage inputs, outputs, done criteria
- [references/content-folder.md](references/content-folder.md): folder layout, `social.json`, voice mapping
- [references/approval-and-publishing.md](references/approval-and-publishing.md): ready card, z2o-outreach-growth ingest and approval, connectors, calendar mapping, rollback
- Assets: `assets/content-item.schema.json`, `assets/example-item.json`, `assets/social.example.json`
