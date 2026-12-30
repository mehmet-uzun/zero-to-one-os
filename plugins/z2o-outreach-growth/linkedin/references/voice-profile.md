# Voice & Brand Profile

Your voice, niche, and rules in one place. Fill this once (or let
`linkedin-humanizer` build it from a few of your real posts), and every writing
skill in this bundle reads it before drafting, so you stop re-explaining who you
are on every request. This file is yours: edit it freely, keep it as long or
short as you like. Nothing here is sent to us or to any service; it only steers
the drafts.

> **This file in the plugin is a blank template. Never fill it here.** The filled
> profile lives outside the plugin, in the z2o-outreach-growth data folder:
> `$AM_LINKEDIN_DATA/voice-profile.md` (default `~/.config/z2o-outreach-growth/voice-profile.md`).
> Create it with `python3 "${CLAUDE_PLUGIN_ROOT}/linkedin/scripts/data_path.py" init`, which
> copies this template there.

Skills only load this profile when `filled: yes` below. An empty template is
ignored, so drafts fall back to the generic voice rules until you populate it.

## Status

- filled: no
- source: template
- updated: --

## 1. Voice fingerprint

How your writing actually sounds. Be specific; examples beat adjectives.

- Sentence rhythm: (e.g. mostly short, one long every few lines; or steady medium)
- Signature openers: (lines/phrases you tend to start with)
- Punctuation habits: (e.g. you use `..` as a soft pause; you never use em dashes)
- Words and phrases you use a lot:
- Words and phrases you NEVER use: (banned vocab, cliches you hate)
- Emoji: (none / one occasionally / which ones)
- Formatting: (one idea per line? lists? no hashtags?)

## 2. Who you are and who you write for

- You are: (role, what you build/do, one line)
- Your audience (ICP): (who you want reading and engaging)
- Your content pillars: (2-4 recurring themes you post about)

## 3. Hard rules (always / never)

- Always: (e.g. one concrete number per post; first-person; end on a real question)
- Never: (e.g. no engagement-bait, no "in today's fast-paced world", no naming competitors)

## 4. Links and CTA

- Primary link you point people to:
- Where it goes: (in the first comment, in bio, etc.)
- Your CTA style: (soft invite / direct ask / none)

## 5. Signature examples

Paste 2-4 of your own real lines or short posts that sound most like you. The
writing skills mirror the rhythm and word choice of these, not a generic voice.

-
-
-

## 6. Brand assets (for illustrations)

Used by the illustration step (`lib.illustrate`) to keep every generated image
on-brand via a pixel-exact overlay. All optional; leave blank to skip the overlay.

- Handle to stamp on images: (e.g. @yourname)
- Brand color (hex): (e.g. #0A66C2)
- Logo: (path or Pixfaro `logo_id`, if you have one — a path can be uploaded
  once with `lib.brand_logo(path)`, which returns the `logo_id` to record here)
- Overlay position: (e.g. bottom-right)
- Visual style default: (e.g. minimal flat vector; bold editorial; muted photo)
- Card style: (quote-card `style` — "brand", "auto", or a fixed palette/font)
