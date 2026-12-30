---
name: social-strategy-calendar
description: "Social media strategy for a person or brand: positioning, content pillars, posting cadence, profile/bio audit, weekly content calendar, promo rotation. Sosyal medya stratejisi, içerik sütunları, paylaşım sıklığı, profil denetimi, içerik takvimi. Tek gönderi, video ya da kampanya için değil."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Social strategy and calendar

Builds a platform-independent social presence in a fixed order: one objective, an audience that excludes people, evidence-backed pillars, a profile audit, a cadence priced against a bad week, then a calendar with promo rotation and slot states. Follower count is never the success measure.

## When to use
- "What should I post about", "how often", "plan my socials", "audit my profile or bio", "build a content calendar", "which platforms".
- Before any posts are written: posts without pillars are noise. Offer this first, as a question, never chain silently.

## When not to use
- Writing one post, thread or carousel: `social-post-writing`.
- Video ideas and scripts: `social-video-ideation`.
- Reading performance data or comment and DM handling: the analytics and engagement skills of this cluster.
- Paid campaigns or multi-channel launches.

## Requirements
Python 3, standard library only. No credentials, no API, no scraping, nothing is sent. Run scripts from this folder: `python3 scripts/<name>.py --help`. Platform limits live in `references/platform_profiles.json` with evidence levels (official, third-party, folklore); edit that file, not the scripts. Optional: a brand voice profile from the content-writing cluster.

## Steps
1. **Context.** Read any existing marketing context file first and ask only for what is missing: current platforms, followers and cadence, goal, who produces content, minutes per week, tools. Pick the mode: from scratch, audit and optimise, or scale and systematise.
2. **Brief.** Ask the five forcing questions one at a time, each with a recommended answer (`references/objectives-and-pillars.md`), then validate: `python3 scripts/brief_check.py --input brief.json --output human`. Exit 3 (objective or audience too vague) blocks everything downstream. Template: `assets/positioning-brief-template.md`, passing example: `assets/example-brief.json`.
3. **Platforms.** One or two to start, chosen where the audience already is. Add a third only after eight consecutive weeks of holding the cadence.
4. **Profile audit.** Ask the user to describe or fill `assets/profile-worksheet.md` (never fetch the profile). Run `python3 scripts/profile_audit.py --platform <key> completeness --input profile.json --output human`. Gaps are ranked by points per hour; start with the first-hour plan, not the long text. Then `headline` (five dimensions plus the first-N-characters preview score), then `about` (refuses a fold that cuts mid-sentence, a fold with no audience or proof, a missing call to action). Iterate to exit 0 or until the user would say it aloud to a peer. Instagram (`--platform instagram`) uses its own 12-item, 100-point rubric (name field, bio line one, pinned three, highlights, grid legibility and more); input shape from `completeness --print-schema`, example `assets/example-profile-instagram.json`, fix order in `fixes_by_points_lost`, and `--previous old.json` re-scores the earlier state and prints the delta.
5. **Cadence.** `python3 scripts/cadence_planner.py --minutes 240 --stage starting --target-posts 3 --output human`. Exit 2 below 90 minutes returns a comment-only week; exit 3 names the overage. The same target over budget twice means cut the target. Every plan ships the minimum viable week.
6. **Newsletter or series, only if asked.** `python3 scripts/series_gate.py --kind newsletter --platform linkedin --followers 1800 --cadence biweekly --minutes-per-month 420 --pillar "..."`. On refusal give the reason once and propose posts on a fixed weekday (`references/series-and-newsletter-gate.md`).
7. **Calendar.** Copy `assets/example-calendar-config.json`, set pillars (shares), platforms, days, promo items, then `python3 scripts/calendar_gen.py generate --config cal.json --out cal-state.json`. Pillars are balanced by deterministic weighted round-robin per platform; promo slots rotate over items. `audit-promo --config cal.json --as-of YYYY-MM-DD` lists days since each last promo and flags overdue items (default 21 days).
8. **Slot states.** Move slots with `calendar_gen.py advance --calendar cal-state.json --slot S004 --to in_review`. States: draft, in_review, approved, handed_off, published. Never say "scheduled". Without a connector the furthest a slot goes is handed_off (approved copy to the user's own scheduler); published needs a reference read back from the platform.
9. **Weekly loop.** Best and worst three posts from the analytics skill may propose weight changes; edit pillar shares only after the user approves, then regenerate.

## Pipeline
Stage 1 (and the weekly loop, stage 14) of `social-content-system`: each produced slot becomes a content item (`content_item.py init --slot <id>`) and the slot state follows the item status (mapping in `social-content-system/references/approval-and-publishing.md`; a slot reaches approved only from z2o-outreach-growth evidence, never from a chat yes); Instagram slots and the Instagram profile score are filled through `instagram-playbook` (plan and profile routes).

## Proactive triggers
- Frequency fell below the plan, 100 percent promo, a single format, or no commenting on others' posts: say so and offer the matching fix.
- Engagement below the account's own norm: audit the last 20 posts by pillar and format before changing anything.
- A skipped week is fine; a skipped month resets the stage.

## Verification
- `brief_check.py` exits 0 and `cadence_planner.py` exits 0 (or the user accepted a named finding).
- Profile headline at SHIP and about at PASS or an accepted warning.
- Calendar JSON regenerates identically from the same config; pillar mix and promo share printed and within the config caps; every slot has a status.
- Every claim about a platform limit carries its evidence level from the profile file.

## Pitfalls
- Skipping the exclusion list because it feels negative: it is the positioning.
- Planning from a good week. Price the week from a bad week.
- Blending two objectives. Run one this quarter, the other next.
- Changing the brief monthly. Review quarterly.
- Presenting folklore (cadence tables, algorithm claims, best times) as rules. Label it.
- Claiming a slot is scheduled or published without a platform readback.
- Fabricating proof, numbers or testimonials in a profile or brief.

## References
- `references/objectives-and-pillars.md`, `references/cadence-and-consistency.md`, `references/profile-architecture.md`, `references/series-and-newsletter-gate.md`, `references/slot-states-and-handoff.md`, `references/platform_profiles.json`
- Assets: `assets/positioning-brief-template.md`, `assets/example-brief.json`, `assets/profile-worksheet.md`, `assets/example-profile.json`, `assets/example-profile-instagram.json`, `assets/example-calendar-config.json`
- Tests: `python3 scripts/test_profile_audit.py`
