---
name: instagram-playbook
description: "Instagram platform layer: Reel script with on-screen text and beat sheet, carousel slides, story sequence, caption to the fold, profile score, weekly plan, comments, replies, DMs, viral research via the official API, account audit. Instagram Reels senaryosu, hikaye, profil puanı, yorum ve DM."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Instagram playbook

The Instagram layer of the social pipeline: one route per format, each adapted to how Instagram shows, crops and ranks that format, each ending in a content item the account holder approves. Craft that other methods already own is delegated to them; this playbook adds the Instagram rules, numbers and receipts around them.

## When to use

- A Reel to script from one idea (hooks, spoken lines, on-screen cards, timed beats), a carousel, a day of stories, a caption for something already made.
- Instagram profile score and rewrite, the week's Instagram plan, comments on other accounts, the comment thread under the account's own post, DMs to people who acted first.
- What is working in a niche on Instagram right now, read through the official API; a post-mortem of the account's own posts.

## When not to use

- Strategy, pillars and the calendar across platforms: `social-strategy-calendar`. Which videos to make at all and the proof behind them: `social-video-ideation`. A multi-platform post: `social-post-writing`.
- Growth tactics (bots, pods, bought followers, bulk DMs, scraping): `social-platform-policy-gate` refuses them; this playbook never builds a partial version.
- Running the whole operation and tracking every item: `social-content-system` (this playbook is its stage 4 for Instagram).
- Paid Instagram ads: the paid media methods.

## Requirements

- `python3` (standard library) for `scripts/hook_screen.py` and the scripts of the methods it calls. No network in any script. Route commands run from the project root; `<lib>` is the sosyal-medya library folder (the parent of this skill's folder), `<root>` the content root (default `social/`), `<item>` an item folder.
- Optional, for research and insights: a Composio Instagram connection for a professional (business or creator) account, made by its holder (read calls). Optional, for publishing: the z2o-outreach-growth plugin, where the account holder approves each post on their own terminal or phone page and the runtime publishes. The route of each post (a cloud scheduler draft for an account connected there, else z2o-outreach-growth) comes from the shared resolver `profile.py --route <account>`; see `social-content-system/references/approval-and-publishing.md`. Without them the user pastes or exports data, and the account holder posts.

## Steps

1. **Load the content folder** (`social-content-system/references/content-folder.md`): `social.json` (account, connector, timezone, `on_camera.wpm`, `cta`), the validated voice profile from `writing-voice-profile`, `proof.md`, `research/swipe.md`, and `content_item.py list` for what ran recently. No voice profile yet: build one from three to five of the account's own captions or reel transcripts before scripting anything; a script in the wrong voice is unusable because it has to be said aloud.
2. **Gate the plan** when it involves growth tactics, outreach volume, paid or gifted content, AI-generated media or any API write: `social-platform-policy-gate`. REFUSE stops the route.
3. **Pick the route** from the table and follow its reference. Each route names its tools, the files it writes into `social/items/<id>/` and its receipt.
4. **Shared rules for every route.** One idea per item. Numbers over adjectives, and only numbers from `proof.md` or the user: a missing number stays `{{your number}}` with a flag, never an invented one. One ask per item. One AI-pattern pass (`ai-writing-pattern-editor`), then the linters. Nothing is posted, scheduled, liked, followed or sent by this playbook.
5. **Hand over** the item at status `review` with its checks recorded; approval, publishing and measurement follow `social-content-system` (approval card, one write call through the official route in [references/official-api.md](references/official-api.md), read back, record).

## Format routes

| Route | Use when | Reference | Delegates to |
|---|---|---|---|
| reel | One idea into a Reel: three hooks, script, on-screen cards, timed beats | [reel.md](references/reel.md) | `social-video-ideation` (`assets/hook-formulas.json`, `scripts/beats.py`), `scripts/hook_screen.py`, video stage owners |
| viral | What is working in the niche now; a swipe file to shoot from | [viral-research.md](references/viral-research.md) | official API reads, `social-post-analytics/scripts/outlier_finder.py --hooks` |
| caption | The caption for a Reel, photo or carousel; hashtags; search terms | [caption.md](references/caption.md) | `social-post-writing/scripts/post_lint.py --platform instagram` |
| carousel | List, steps, framework or before/after as slides | [carousel.md](references/carousel.md) | `social-post-writing` carousel frameworks, design hub and `banner-social-graphics` |
| story | The day's story frames, stickers, the story-to-DM path | [story.md](references/story.md) | design and video stage owners for frames |
| profile | Score the profile out of 100, rewrite what loses points | [profile.md](references/profile.md) | `social-strategy-calendar/scripts/profile_audit.py --platform instagram` |
| plan | The Instagram week: what, which format, when, who to engage | [plan.md](references/plan.md) | `social-strategy-calendar` (calendar), `social-listening-engagement` (roster) |
| human | Make a draft sound like the account holder said it | [human.md](references/human.md) | `ai-writing-pattern-editor` (one pass) |
| comment | Comments on other accounts' posts and reels | [comment.md](references/comment.md) | `social-listening-engagement` (targets, caps) |
| reply | The comment thread under the account's own post | [reply.md](references/reply.md) | reel route for questions worth a video |
| dm | Keyword delivery, first message, collab pitch, two follow-ups | [dm.md](references/dm.md) | `social-listening-engagement/scripts/outreach_message_builder.py` with `assets/dm_profile.json` |
| repurpose | One long asset into a week of Reels, carousels and story frames | [repurpose.md](references/repurpose.md) | `social-post-writing/scripts/repurpose_split.py --target instagram --inventory` |
| audit | What worked in the account's own posts and what to stop | [audit.md](references/audit.md) | `social-post-analytics/scripts/post_performance_analyzer.py --video-audit` |

Official API reads and writes (Composio Instagram toolkit, slugs resolved at run time, read-only first): [references/official-api.md](references/official-api.md).

## Pipeline

Stage 4 (platform layer) and the Instagram parts of stages 12-13 of `social-content-system`: every route writes into the item folder and ends at `review`; approval, publishing and measurement follow the hub's contract.

## Verification

- The route's receipt is filled and every tool it names ran to a clean exit or a named, accepted warning.
- The item validates (`content_item.py validate`), carries its checks, and is at `review` or later only through `content_item.py`.
- No invented number, client, quote or result; every `{{your number}}` gap is listed for the account holder.
- No write call without a fresh approval; every research number from the API carries its source and sample size.

## Pitfalls

- Treating the hook screen score as a forecast. It filters weak hooks; it does not pick winners.
- Writing a caption that competes with a Reel's own hook (caption job A versus job B).
- Hashtag blocks: the cap is five, and hashtags are labels, not reach.
- Driving a logged-in browser, using a downloader or a private API for research: refused; use the official API or what the user pastes.
- Automating comments, replies, likes or DMs, or messaging anyone who did not act first.
- Dumping four finished scripts at once; they sound alike and none gets shot.

## References

- Routes: [reel](references/reel.md), [viral-research](references/viral-research.md), [caption](references/caption.md), [carousel](references/carousel.md), [story](references/story.md), [profile](references/profile.md), [plan](references/plan.md), [human](references/human.md), [comment](references/comment.md), [reply](references/reply.md), [dm](references/dm.md), [repurpose](references/repurpose.md), [audit](references/audit.md)
- [official-api.md](references/official-api.md): Composio Instagram connection, read and write rules, unverified limits
- Scripts: `scripts/hook_screen.py` (weak-hook screen with its limitation). Assets: `assets/dm_profile.json`, `assets/swipe-template.md`
