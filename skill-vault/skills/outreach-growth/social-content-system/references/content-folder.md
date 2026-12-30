# Content folder contract

All social state lives in one project-relative folder, committed with the project unless it holds private material (then it goes where the user keeps private files and `social.json` says so). Default root: `social/` at the project root. Nothing is stored in the user's home configuration folder.

```
social/
  social.json                 accounts, connectors, timezone, voice profile, approver (copy assets/social.example.json)
  proof.md                    numbers, outcomes and stories the account holder is willing to sign (never invented)
  plan/
    brief.json                positioning brief (social-strategy-calendar brief_check.py)
    cal.json, cal-state.json  calendar config and slot states (calendar_gen.py)
    week-<date>.md            weekly plan note (Instagram plan route)
  research/
    reference-posts.json      rows read through the official API or pasted by the user (outlier_finder.py input)
    swipe.md                  research summary: formulas over-indexing, sample size, the user's own versions
    listening.json            listening rows (listening_scorer.py)
  ideas/
    ideas.json, ideas-scored.json   video and post ideas (idea_score.py)
  items/<id>/
    item.json                 the content item (assets/content-item.schema.json)
    hooks.txt                 hook options, one per line (hook_screen.py input)
    script.txt, beats.json    spoken script and beat sheet (beats.py)
    slides.md, story.md       carousel slide copy, story frames
    caption.md                caption draft (post_lint.py input)
    assets/                   images, slides, cover, video, captions file
  sources/
    <name>.md, .post-ledger.json   long sources and the repurpose ledger (repurpose_split.py)
  reports/
    insights-<date>.csv, social-report-<date>.md, audit-<date>.md
```

Use the date form the project already uses in file names. Item ids are kebab-case and equal the folder name.

## social.json

```json
{
  "root": "social",
  "language": "en",
  "timezone": "Europe/Istanbul",
  "voice_profile": "voice/acme.md",
  "brand_context": "docs/product-marketing.md",
  "approver": "account holder",
  "accounts": [
    {"platform": "instagram", "handle": "acme.studio", "type": "professional",
     "connector": "z2o-outreach-growth", "connection_ref": "acme-studio-ig", "timezone": "Europe/Istanbul"}
  ],
  "on_camera": {"wpm": 165, "face": "sometimes", "delivery": "to-camera"},
  "cta": {"keyword": "GUIDE", "delivers": "the one-page guide", "link": "bio"},
  "caption_style": {"emoji": "rare", "hashtags": "up to 3 topic labels"}
}
```

`connector` is `z2o-outreach-growth` (ingest, approval on the account holder's own terminal or phone page, the runtime publishes), `composio` (read calls only), `native` (the platform's own scheduler, operated by the account holder), `manual` or `postiz` (an account connected in Postiz: the agent only creates a Postiz draft, the account holder schedules or publishes there, and the item is never ingested into z2o-outreach-growth). The connector only declares the route; the shared resolver (`profile.py --route <account>`, publishing.*) decides it, and a live or profile list of accounts connected in the scheduler wins over the connector. `connection_ref` is the account alias in z2o-outreach-growth (or the name the connector shows for a read-only connection), never a token. Connections are made by the account holder in the connector's own sign-in flow; z2o-outreach-growth accounts are set up by the account holder in their own terminal. A personal LinkedIn profile is not an z2o-outreach-growth account.

## Where the old per-user state goes

Instagram-only setups often keep four files in a personal state folder (voice, swipe, log, plan). They map onto this contract:

| Old file | New home | Owner |
|---|---|---|
| voice template | validated profile from `writing-voice-profile` (path in `social.json`); audience and offer in `brand-product-context`; on-camera pace and delivery in `social.json` `on_camera`; the keyword ask in `social.json` `cta`; usable proof in `proof.md` | voice and context methods |
| swipe file | `research/swipe.md` plus `research/reference-posts.json` | instagram-playbook viral route, social-post-analytics |
| post log (date, formula, first line) | the items themselves: `content_item.py list` (status, formula in `hook.formula_id`, `history`) | this method |
| weekly plan | `plan/cal-state.json` and `plan/week-<date>.md` | social-strategy-calendar, instagram-playbook plan route |

Voice template fields, field by field: who the account is and who it talks to -> brand context; three own posts or reels that sound most like the account -> voice profile samples; words used and never used, swearing, emoji -> voice profile fingerprint and banned moves; face on camera, voiceover or to-camera, words per minute -> `on_camera`; three to five positions part of the audience disagrees with -> the opinion pillar in `plan/brief.json`; off-limits topics, names and claims -> voice profile banned moves and the policy gate's C4 constraint; proof the account holder will sign -> `proof.md`; keyword, what it sends, where the link goes -> `cta`. If `proof.md` is empty every draft carries `{{your number}}` and a flag instead of a figure.
