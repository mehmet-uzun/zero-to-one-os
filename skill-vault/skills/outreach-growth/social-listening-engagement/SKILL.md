---
name: social-listening-engagement
description: "Social listening and relationship growth: daily top posts to comment on, comment angles, brand and competitor mentions, request notes, personal DMs, pre-launch community contribution. Sosyal dinleme, kime yorum yapmalı, kişiye özel DM. Not cold email."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Social Listening and Engagement

Grow reach through comments and one-to-one relationships: find the posts worth answering, pick the angle, keep outreach volume human. Nothing is ever sent or posted automatically; the user writes the final text.

## When to use

- "Give me today's top posts to comment on", "who should I comment on", brand or competitor mention checks, people asking for a tool like yours.
- A connection request note or a personal DM for one specific person, including someone who commented, asked for a resource, went quiet or could refer you; a check on whether an outreach plan is safe.
- Networking plan, weekly comment roster, or contributing to other communities ahead of a launch.

## When not to use

- Writing posts or threads: `social-post-writing`. Calendars and strategy: `social-strategy-calendar`.
- Unsolicited B2B email sequences: the cold-email method in the e-posta-satis library.
- Platform automation, pods, bulk or scheduled commenting: refuse; see `social-platform-policy-gate`.
- Creator deals and owning a community: `creator-community-marketing`.

## Requirements

- `python3` (standard library only) for the scripts. Optional `curl`, `jq`, `xmllint` for the keyless listening recipes. No account, key or paid service is needed.
- Platform numbers (invitation limits, character caps) are parametric working assumptions in `scripts/platform_profile.py`; override with `--profile profile.json` (see `assets/platform_profile.example.json`).

## Steps

1. **Set sources and ICP.** Fill `assets/listening-sources-template.md` (target accounts, intent keywords, communities, do-not-engage list). Ask only for what is missing.
2. **Pull.** Use the keyless recipes in [references/listening.md](references/listening.md) for forums, tech news, open social networks and RSS. For logged-in feeds, ask the user to paste posts or use the platform's own lists and exports; do not scrape or drive a logged-in session. Comments on the user's own posts may be read through an official API connection the account holder made (for Instagram: `instagram-playbook/references/official-api.md`).
3. **Score and rank.** Rate each post 1-10 for audience fit, intent, reach, comment opportunity (recency from age) and run `python3 scripts/listening_scorer.py --input posts.json --top 10`. Drop rules apply automatically (older than 24h with 50+ comments, generic, nothing to add).
4. **Suggest an angle, not a comment.** For each kept post give the counter-example, number or failure case the user could add, matched to the tier in the reference. Never produce ready-to-paste comment text; agreement is not a comment.
5. **Weekly roster.** Name 8-12 accounts with overlap, frequency and size tier, then `python3 scripts/comment_target_planner.py --account "Name:5:4:larger" --account "Other:5:3:peer" --minutes-per-day 18 --output human`. Max two comments per account per week, at least one peer slot a day, huge tier at most half.
6. **Outreach: check volume first.** `python3 scripts/outreach_volume_guard.py --invites 20 --pending 5 --minutes 120 --acceptance 0.42 --output human`. Pending invitations count against the weekly limit; low acceptance is a stop signal; exit 4 means refuse (see Pitfalls).
7. **One message, one person.** `python3 scripts/outreach_message_builder.py --type request_note --recipient "Alex" --specific-line "..." --reason "..." --output human`. It refuses without a person-specific line, refuses an ask or pitch in a first-touch note, enforces the character cap and flags dead phrases. For Instagram DMs pass `--profile ../instagram-playbook/assets/dm_profile.json` (DM caps, unverified, and the two-follow-up rule). Prep with `assets/outreach_worksheet.md`.
   Message shape by situation (commenter, new connection, resource request, old lead, referral ask, stalled thread): [references/warm-dm.md](references/warm-dm.md).
8. **Order of play.** Comment on their work for two weeks, then invite referencing something specific, then after acceptance ask once, small. One follow-up a week later only with something new.
9. **Before a launch in other communities.** Contribute 2-4 weeks first and follow each community's rules: [references/community-contribution.md](references/community-contribution.md).
10. **Log.** Record which comments went live, which drew replies, acceptance rate; that is the dataset for the next loop.

## Pipeline

Stage 12 of `social-content-system`: every comment, reply or DM that goes out through an API is a content item (`format: comment|reply|dm`, `links.target`) and passes review, policy and the account holder's approval in z2o-outreach-growth (own terminal or phone page) first, or the account holder sends it by hand where z2o-outreach-growth does not cover the kind (the route of each item comes from the shared resolver `profile.py --route <account>`); Instagram comment, reply and DM routes live in `instagram-playbook`.

## Verification

- The scorer output lists ranked posts with angle slots and the reasons for every dropped post.
- Every message came from the builder with exit 0 or 2 (no blocking findings) and the user confirmed the specific line is true.
- Volume guard exit code is 0 or 2; exit 3 was resolved by reducing the plan, exit 4 was refused.
- No comment text, DM or invitation was sent or auto-generated for posting.

## Pitfalls

- Exit 4 from the volume guard: do not quietly build a smaller version. Explain once, offer the manual cadence; if the user insists on the original, say the risk is theirs and decline to build it.
- Engagement pods and "mutual engagement with similar accounts" arrangements are inauthentic engagement; offer a real reciprocity list instead.
- Identical comments or messages across targets, template merge fields, praise with no specifics.
- Treating third-party benchmarks as platform facts: they are directional vendor samples (see [references/outreach-limits.md](references/outreach-limits.md)).
- Scraping logged-in feeds or reading private data; use pasted text and official exports.
- Replying to a brand mention without saying who you are.

## References

- [references/listening.md](references/listening.md): triage loop, rubric, angle tiers, keyless endpoint recipes.
- [references/comment-strategy.md](references/comment-strategy.md): what a comment competes on, tiers, pods, replies.
- [references/warm-dm.md](references/warm-dm.md): warm messages by situation, moving to an offer, reading a stalled thread.
- [references/outreach-limits.md](references/outreach-limits.md): benchmarks with evidence level, caps, person-specific line, order that works.
- [references/community-contribution.md](references/community-contribution.md): contribute before you announce.
- [references/network-hygiene.md](references/network-hygiene.md): review-gated network cleanup and growth queues.
- Assets: `assets/listening-sources-template.md`, `assets/outreach_worksheet.md`, `assets/example_outreach.json`, `assets/example_posts.json`, `assets/platform_profile.example.json`.
- Tests: `python3 scripts/test_outreach_message_builder.py`.
