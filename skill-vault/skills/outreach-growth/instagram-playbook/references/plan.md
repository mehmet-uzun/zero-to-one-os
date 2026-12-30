# Plan route: the Instagram week

The control room for Instagram: every other route executes, this one decides what gets executed. Run it once a week on the same day. The cross-platform calendar, its pillars and slot states belong to `social-strategy-calendar`; this route fills the Instagram slots of that calendar.

## Input
`research/swipe.md` (the account's own evidence of formulas working now; it outranks defaults), `content_item.py list --root social --platform instagram` (stops the plan repeating a theme or formula from the last fortnight), `plan/brief.json` and `plan/cal-state.json`, the voice profile. If these do not exist, ask four things and write them into the brief and `proof.md`:
1. What the account sells, and to whom.
2. The three or four themes it wants to be known for.
3. What actually happened this week: a client call, a number, a mistake, something built, an argument. Posts come from here.
4. Ten accounts worth being visible to.

## What to post
Four to five posts a week, at least three of them Reels: Reels are the format that most reliably reaches non-followers; carousels go deep with followers; stories are daily and planned separately (story route). Never two of the same type back to back.

| Type | Share | Job |
|---|---|---|
| Proof | 1 per week | Something that happened, with a number. Reel |
| Teach | 1-2 per week | One thing the viewer can do today. Reel or carousel |
| Opinion | 1 per week | A position that could lose followers. Reel |
| Story | 1 per fortnight | A scene with a cost. Reel |
| Offer | 1 per fortnight | What is sold, said plainly, no apology. Carousel or stories |

Each slot gets the theme, the specific angle from this week, the format and the hook formula id from `hook-formulas.json`. An angle, not a topic: "AI" is not a plan; "the proposal we lost because of one sentence" is a Reel.

## When to post
When the audience is awake and not at work: for many consumer audiences early evening local time, for business audiences early morning (folklore-level advice, check against the account's own insights). Anchor times to the audience's timezone. Say it plainly: the hour matters far less than the first two seconds; a Reel that performs keeps being shown for days. Optimising posting times before the hooks work is polishing the wrong thing.

## The engagement round (not optional)
20 minutes a day, before posting. Ten accounts: 5 reach (an audience the account wants; comment early, before the thread is hundreds deep), 3 peers (same size and field, the group that reciprocates), 2 buyers (people who could buy; comment for weeks before any DM, never pitch in a comment). Build the roster and caps with `social-listening-engagement/scripts/comment_target_planner.py` (at most two comments per account per week) and draft each comment in the comment route.

## Output
1. The week table, written to `plan/week-<date>.md`:

```
WEEK OF <date>
MON  engage only (20 min)
TUE  19:30  REEL      PROOF    #5 Time Collapse     5 h proposal to 20 min
WED  stories + engage
THU  19:00  CAROUSEL  TEACH    caption job B        the 4-slide clause breakdown
FRI  19:30  REEL      OPINION  #2 Negative Command  stop doing discovery calls
SUN  18:00  REEL      STORY    #21 Mid-Sentence     the refund email
STORIES  daily, 3-5 frames, question box on Thursday
ENGAGE   5 reach / 3 peers / 2 buyers
```

2. The slots in the calendar (`calendar_gen.py` of the strategy owner) and one content item per slot: `content_item.py init --root social --id <id> --platform instagram --format reel --objective "..." --slot <S>`.
Nothing is scheduled or posted by this route. Say "write Tuesday" and the matching route drafts it.
