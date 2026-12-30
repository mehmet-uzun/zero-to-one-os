# Story route

Stories are not a smaller feed. The feed is how strangers find the account; stories are how people who already follow decide whether this is someone worth buying from, and the one surface where a tap turns into a conversation in one move. The job is depth, not reach.

## The daily shape: 3-7 frames
Beyond about seven the tap-forward rate climbs and the last frames play to nobody, which is exactly where people put the ask.

| Frame | Part | Content |
|---|---|---|
| 1 | Open | Something happening today, with a face or a hand in it |
| 2-3 | Middle | The actual content: the process, the result, the mistake |
| 4 | Ask | One sticker (table below) |
| 5 | Close | The answer, the outcome, or tomorrow's setup |

Put the ask at frame 4, not 7: completion drops with every tap.

## Stickers and their jobs

| Sticker | Job | Use when |
|---|---|---|
| Poll | The cheapest tap | You want volume of response, not information |
| Question box | Harvest the exact words people use | You need ideas or objections verbatim; every answer is a caption, a hook (formula #16, verbatim question) or a DM opener |
| Quiz | Teach by letting them be wrong | The niche holds a common misconception |
| Slider | Vibe check | Nothing important; low value |
| Link | The only clickable surface besides the bio | There is somewhere real to go |
| Countdown | A deadline people can subscribe to | A launch, a live, a close date |
| Add yours | Occasional reach beyond followers | The prompt is one anyone in the niche can answer |

## Rules
- A face or a hand in the first frame; text on a coloured background gets tapped through.
- One idea per frame; nobody reads a paragraph on a story.
- Text inside the middle: on 1080x1920 nothing above y=250 or below y=1600 (the profile row sits on top, the reply bar underneath; third-party layout measurement).
- Talk to one person: "you", singular.
- Never repost a feed post with no comment; say what happened in the comments and why it is worth going back.
- Sell on stories, not posts: three frames of context, one of offer, one of proof.

## Story to DM, honestly
A frame names a problem, a poll or question box lets people say "that's me", then the account holder replies to each person who answered. The conversation starts because they spoke first. Keyword-triggered replies exist as a setting in the platform's own tools or approved partners; the account holder configures them, the agent never builds or runs one. Messaging people who did not interact is refused by the policy gate.

## Publishing
Frames with interactive stickers are posted by the account holder in the app; sticker support through the publishing API is limited (unverified, check the current documentation). Plain image or video frames can go through the approval and official-API path like any item.

## Output
`<item>/story.md` with each frame: what is on screen, what is said, which sticker, and what to do with the answers. One item with `format: story`; frame images or clips as assets with alt text.

```
STORIES  Tuesday  5 frames
1 [selfie, walking]     "Third refund request this year. Same reason."
2 [screen recording]    the clause, highlighted
3 [talking]             "Sign-off is a mood. Delivery is a date."
4 [poll]                "Ever been burned by a late sign-off?"  Yes / Not yet
5 [text on photo]       "Reply and I will send you the clause."
After: everyone who votes Yes gets a personal reply (dm route).
```
