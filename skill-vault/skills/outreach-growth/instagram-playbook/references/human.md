# Human route: sound like the account holder said it

Owner: the z2o-os skill `ai-writing-pattern-editor`. This route adds nothing to its method and runs no second humanizer; it states when to call it on Instagram text and what the Instagram tools already check mechanically.

## Why it matters more here
Captions are short and scripts are spoken. A written-sounding line is a larger share of a 600-character caption than of an essay, and a voiceover nobody could say naturally shows in the first take. The real tell is not a detector flag; it is a viewer scrolling past something that reads like a brand, or a creator stumbling over their own script.

## When to call it
Once per item, after drafting and before the linters and review: scripts, on-screen cards, captions, slide copy, story frames, comments, replies and DMs. Record `content_item.py check <item>/item.json --name ai_patterns --verdict <PASS|FLAGGED> --tool ai-writing-pattern-editor`. Two rounds on one draft is normal; five means the draft was written by formula, and the fix is a new draft, not more passes.

## Already checked elsewhere (do not duplicate)

| Tell | Where it is caught |
|---|---|
| Stock vocabulary, typography tells (long dashes, curly quotes), invisible characters, structural tells ("it's not just X, it's Y", triads, staged one-word questions), and the Instagram block ("stop scrolling", "in today's video", "follow for more", "tag someone who needs this", "the algorithm loves") | `ai-writing-pattern-editor` |
| Engagement bait, hollow closers, pseudo-bold, generic hashtags, more than one ask, emoji density, hashtag in the first line | `post_lint.py --platform instagram` |
| Greeting, video preamble, "stop scrolling", hashtag or emoji in the hook | `scripts/hook_screen.py` dealbreakers |

## Spoken text checks the editor does by hand
- Read every line aloud at the account holder's pace (`on_camera.wpm`); a line that needs a breath mid-clause is two lines.
- Contractions and the account holder's own words from the voice profile; no vocabulary they would never say.
- Concrete over abstract: a number, a name or a price in every third beat (the beat sheet flags runs without one).
- Structural tells are rewritten by hand, keeping the meaning; they are flagged, not auto-fixed, because sentence shape needs judgement.

## Honesty
The pattern checks are local heuristics. They are not a third-party AI detector and promise no detector's verdict. Never tell anyone a text is undetectable.
