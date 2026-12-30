# Stage map: inputs, outputs, done criteria

Paths are relative to the content root (default `social/`); `items/<id>/` is the item folder. A stage reads only what the table names and writes only its own outputs. "Check" means `content_item.py check <item> --name <check> --verdict <VERDICT> --tool <name>`.

| Stage | Owner | Reads | Writes | Done when |
|---|---|---|---|---|
| 1 Strategy and calendar | `social-strategy-calendar` | `social.json`, voice profile, brand context, last reports | `plan/brief.json` (brief_check exit 0), `plan/cal.json`, `plan/cal-state.json`; one item per produced slot (`init --slot`) | Brief passes, slots have pillar, platform, format and date |
| 2 Ideation | `social-video-ideation` | brief, `research/swipe.md`, proof the user supplied | `ideas/ideas-scored.json`; per item `hooks.txt`, `script.txt`, `beats.json` (beats.py exit 0 or accepted warnings), item `hook` with `formula_id` | One idea per item, three-point script, payoff repays the hook, no unproven claim |
| 3 Copy | `social-post-writing` | item, voice profile, `platform_profiles.json` | item `copy`, `caption`, `hashtags`, `cta`; check `lint` (post_lint verdict) | Lint SHIP, or each accepted warning restated in the item `notes` |
| 4 Platform layer | `instagram-playbook` (Instagram), the optional z2o-outreach-growth plugin (LinkedIn), stages 2-3 with the platform profile elsewhere | item, format route | format files (`slides.md`, `story.md`, `cover.txt`), item fields the route names | The route's receipt is complete (for example REEL READY, CAROUSEL, STORIES) |
| 5 Visuals | design hub `frontend-ui/design-direction-hub` -> `banner-social-graphics`, `image-generate-edit`, `product-image-set`, `licensed-image-sourcing` | item copy, slide list, brand system | `assets/*`; item `assets[]` with type, path, source, license, alt_text, credit, generator, order | Every image has alt text; every non-own asset has a license or generator; paid generation went through the budget gate |
| 6 Video | `video-preproduction`, then `html-video-composition`, `footage-edit-repurpose`, `video-captions-overlays`; `video-production-pipeline` for multi-scene work | `script.txt`, `beats.json`, on-screen text, assets | video file and captions file in `assets/`; item `video` (script, beats, duration, captions) | Captions present (file or burned in), duration matches the beat sheet within the route's tolerance, safe zones respected |
| 7 AI-pattern cleanup | `ai-writing-pattern-editor` (one pass) | final copy, caption, script | edited text in the item; check `ai_patterns` | Pass done once; flagged structures rewritten by hand |
| 8 Review | `social-post-editor`, `content-publish-reviewer` | the whole item | edits returned as a diff the producer applies; check `review` (PASS, WARN, FAIL) | PASS or WARN with the warning named |
| 9 Policy | `social-platform-policy-gate` | the plan and copy in the user's words | check `policy` (ALLOW, CONSTRAIN, REFUSE); each CONSTRAIN line restated in `notes` | ALLOW or CONSTRAIN; REFUSE sends the item back to draft |
| 10 Ready | this method (`content_item.py mark-ready`) | the item payload, checks | status `ready`, history entry with the payload hash; no approval record | Policy ALLOW or CONSTRAIN, review PASS or WARN; the exact payload shown; intent only, not approval |
| 11 Route, ingest, approval, publish | One route per post from `profile.py --route <account>` (publishing.*): scheduler route, a scheduler draft only; z2o-outreach-growth route (also the backup when the scheduler is missing, does not list the account, or fails), `social_queue.py ingest`, the account holder approves on their own terminal or phone page, the runtime publishes | ready item | scheduler route: item stays `ready` with `links.scheduler_draft_id`, then `scheduled` or `published` from a Postiz `posts:list` read-back (`--postiz-readback`, `postiz_evidence`); z2o-outreach-growth route: status `scheduled` or `published` with `--z2o-outreach-growth-approval`, `--binding-sha` and `--ref`; `am_social_approvals`, `links` | Unit state read from z2o-outreach-growth `public/units.json`; calendar slot advanced |
| 12 Engagement | `social-listening-engagement`, playbook comment, reply and dm routes | comments read from own posts, listening sources | reply, comment and dm items through stages 7-11 | Every write call approved in z2o-outreach-growth, none automated |
| 13 Measurement | `social-post-analytics` | exports or read-only API reads of own posts; Postiz route: `postiz analytics:post <post id>` into `content_item.py read --postiz-analytics` | `reports/*`, item `metrics.reads` | Reads at 24-48h, 7d, 28d recorded with source |
| 14 Loop | `social-strategy-calendar` | weekly report, audit findings | proposed pillar and format weights | Applied only after the user approves |

## Format paths (which stages run)

| Format | Stages |
|---|---|
| text post, thread, poll | 1, 3, 4, 7-11, 13 |
| image post, carousel | 1, 3, 4, 5, 7-11, 13 |
| reel, short, long video | 1, 2, 3 (caption), 4, 5 (cover), 6, 7-11, 13 |
| story sequence | 1, 4, 5 or 6, 7-11 (stickers usually posted by hand) |
| comment, reply, dm | 12 (draft), 7-11 |
| profile change | 4 (profile route), 7-10; the account holder edits the fields |

## Sending an item back

A stage that finds a defect upstream does not patch it: `content_item.py reject <item> --by <stage> --note "<what and where>"` (from review or later) or `transition --to draft`, then the owner of that stage fixes it. A ready or scheduled item edited for any reason goes back to review, then mark-ready, a new z2o-outreach-growth ingest and a new approval on the account holder's own terminal or phone page.
