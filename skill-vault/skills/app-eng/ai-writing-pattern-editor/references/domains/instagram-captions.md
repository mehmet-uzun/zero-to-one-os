# Domain: Instagram captions and Reel voiceover scripts

Covers captions for feed posts, carousels and Reels, voiceover and on-screen text scripts, and story text; the same block applies to captions on other short-video platforms. Context profile `social` (detector `--context marketing`). Writing a new caption, the preview fold and the hashtag cap belong to the drafting methods in the social cluster; this file covers only the cleanup of AI-writing tells in a caption or script that already exists.

## Human baseline

Captions are short and scripts are spoken, so one written-sounding line is a large share of the text, and a voiceover nobody could say aloud is obvious on the first take. A human caption opens on the claim, the result or the scene, uses the creator's own words, and carries one ask at most, an ask that follows from the post. A script reads aloud at a natural pace without a stumble.

## Tells and fixes (platform block)

These are the caption and voiceover tells that rarely appear on other surfaces. Detector: partial (`social-cta-closer`, `hashtag-stuff`, `novelty-inflation`); the rest is judgment.

| Tell | Examples | Fix |
|---|---|---|
| Scroll-stop opener | "Stop scrolling", "Don't scroll past this", "Wait, don't scroll" | Delete; open on the claim or the result that earns the stop |
| Video preamble | "In this video I'm going to show you", "In today's video", "I'm going to teach you how" | Delete and start at the payoff |
| Retention bait | "Watch till the end", "You won't believe what happens" | Delete; if the ending carries the payoff, say what it is only when the source does |
| Reflex follow and tag bait | "Follow for more", "Hit follow for more", "Double tap if", "Tag someone who needs this", "Share this with someone who needs it", "Let me know in the comments", "Comment below if" | Keep at most one ask, specific to this post and taken from it ("Which of the two layouts would you ship?"); otherwise end on the last concrete line |
| Algorithm talk | "The algorithm loves", "Beat the algorithm", "Go viral overnight" | Cut the claim; keep a reach statement only with a source the user supplies |
| Sign and permission frames | "This is your sign to", "Run, don't walk" | State the recommendation and the reason the source gives |
| Story-arc connectives | "Little did I know", "Fast forward to today", "And just like that", "The rest is history" | Keep the events in order with their dates or numbers; drop the connective |
| Caption hype words | skyrocket, effortlessly, captivating, iconic, must-have, no-brainer, hidden gem, secret sauce, ultimate guide, level up, hack (as in "a productivity hack") | The plain verb or noun, or the number the source gives ("grew from 2,000 to 9,000 followers"); cut when nothing stands behind it |
| Emoji bullet lists | every line opening with a check mark, arrow, sparkle or pointing hand | Hyphens or plain line breaks; one or two emoji at the end of a line stay (tolerance matrix, `social`) |

## Already in the catalog (report there, do not double-count)

- "nobody is talking about this": Novelty inflation and invented labels.
- "this changed everything", "read that again": One-line closers, kickers and dramatic fragments.
- "don't sleep on this", "trust me on this one", "save this for later": Social endorsement closers.
- "supercharge", "unleash", "stunning", "breathtaking", "game-changer": vocabulary tiers and promotional language.
- Three or more shouted words in a row: One-line closers (all caps).
- Hashtag walls: Hashtag stuffing. Decorative rocket, fire or sparkle emoji: Emoji and decoration in headings.
- "It's not just X, it's Y", reflex triads, "The result?": families B and D.

## Rules

1. The first line carries the claim. Do not move content above the fold that the source did not put there; fold length is the drafting method's check.
2. One ask per post at most, built from the post's own content. Never invent a question, a number or a result to replace the bait you removed.
3. Voiceover: read each line aloud; a line nobody would say gets rewritten from its own words. Keep the creator's contractions, fillers and slang when they are the voice.
4. Turkish captions: the English lists above do not apply. Use `../languages/tr.md` (it carries Turkish caption bait) and the language-neutral shapes.
5. One cleanup pass per caption: if the caption came out of another cleanup step, do not run this block again (`../writing-quality-chain.md`).

## Draft checks

- Read only the first line. Does the post still make its claim?
- Strike the ask. Did the post lose anything? If not, it was bait.
- Portability test: could the caption run unchanged under another creator's post?
