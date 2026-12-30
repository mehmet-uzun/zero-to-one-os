# Workspace file formats

Formats for the files a tutoring workspace keeps at its root and in its folders. Keep every file short: these are working documents for the learner and the tutor, not reports.

## MISSION.md

The reason the learner is studying this topic. Every decision (what to teach next, which sources, which exercises) traces back to it.

```md
# Mission: {Topic}

## Why
{1-3 sentences: the concrete real-world goal. What changes in the learner's life or work once they have this skill? Push past "to understand X" to the underlying outcome.}

## Success looks like
- {A specific, observable thing the learner will be able to do}
- {Another one}

## Constraints
- {Time per week, budget, deadlines, equipment, learning preferences}

## Out of scope
- {Adjacent topics deliberately not pursued now}
```

Rules:

- One mission per workspace; two unrelated topics are two workspaces.
- Concrete over abstract: "run a half marathon by October" beats "get fitter"; "ship a small command-line tool to my team" beats "learn the language".
- If the learner cannot say why, interview them before writing anything. A bad mission is worse than none.
- Missions change. Confirm the change with the learner, update the file, and write a learning record about why it changed.
- If it runs past one screen it has become a plan; cut it back.

## RESOURCES.md

The curated, trusted sources. Lesson content comes from here, not from the tutor's memory.

```md
# {Topic} Resources

## Knowledge
- [Book: {title} by {recognised author}]({link})
  Foundational text on {area}. Use for: {when to reach for it}.
- [Article: "{title}" ({publisher})]({link})
  Evidence review of {question}. Use for: {specific decisions}.

## Wisdom (communities)
- [{Forum or group name}]({link})
  Well-moderated, practitioner-heavy. Use for: critique of the learner's work, troubleshooting plateaus.
- Local: {weekly class or meetup}
  Use for: real-time feedback from a practitioner.

## Gaps
- {Area the mission needs where no good source was found yet}

## Preferences
- {For example: the learner does not want community suggestions}
```

Rules:

- High trust only: primary sources, recognised experts, peer-reviewed work, official documentation, communities with strong moderation. Marketing dressed as education stays out.
- Every entry gets one line saying what it covers and when to use it; a bare link is useless three months later.
- Group by Knowledge and Wisdom; list gaps explicitly, they drive the next search.
- Prune sources that proved wrong, shallow or off-mission. Five sharp sources beat thirty mediocre ones.
- Record community opt-outs so later sessions stop proposing them.

## learning-records/NNNN-slug.md

Decision-grade notes about what the learner now knows, the teaching equivalent of architecture decision records. They are the main input for choosing the next lesson. Create the folder when the first record is written; number by taking the highest existing number plus one (`0001-`, `0002-`, ...).

```md
# {Short title of what was learned or established}

{1-3 sentences: what is now known (or what prior knowledge was established) and why it matters for future sessions.}
```

Optional, only when they add value:

- `Status: active` or `Status: superseded by 0007` at the top, when a later record replaces this one.
- **Evidence**: how the learner showed it (explained it back correctly, solved an exercise, cited real experience).
- **Implications**: what this unlocks or rules out next.

Write a record when:

1. The learner demonstrated real understanding of something non-trivial (evidence, not exposure).
2. The learner disclosed prior knowledge; record the depth they claimed.
3. A misconception was corrected; these predict future stumbling blocks.
4. The mission shifted because of what they learned; link to MISSION.md and update it.

Do not write one for material that was merely covered, for a term already defined in GLOSSARY.md, or as a session log. When understanding is revised, mark the old record superseded instead of deleting it; the history is useful.

## GLOSSARY.md

The canonical vocabulary of the workspace. Lessons, exercises, flashcards and records use these terms.

```md
# {Topic} Glossary

{One or two sentences on what the glossary covers.}

## Terms

**Progressive overload**:
Systematically increasing the demand on a muscle over time through load, volume or intensity.
_Avoid_: pushing harder, levelling up

**Working set**:
A set performed at the target load for the session; warm-up sets are tracked separately.
_Avoid_: hard set, real set
```

Rules:

- Add a term only once the learner can use it correctly; building the glossary is evidence of understanding, not a dictionary to read.
- Be opinionated: pick one word per concept and list the alternatives under _Avoid_.
- One or two sentences that say what the term **is**; use other glossary terms inside definitions.
- Group under subheadings when clusters appear; note how the workspace resolves terms the field uses loosely.
- Revise in place when understanding deepens.

## reference/*.html

The compressed essence of lessons, built for quick lookup and printing: cheat sheets, syntax tables, algorithms and flowcharts, exercise routines, poses or drills, formula sheets. Lessons are rarely reopened; reference documents are. One topic per file, linked from the lessons that use it, styled with the shared stylesheet.

## lessons/NNNN-slug.html

One self-contained lesson per file, numbered like learning records. See the starter template in `templates/lesson.html` and the rules in SKILL.md step 5.

## assets/

Reusable components shared by lessons: the stylesheet (always first), quiz widgets, simulators, diagram helpers. Read this folder before writing a lesson and build from what is there; anything a second lesson could reuse becomes a component here instead of inline code.

## NOTES.md

The tutor's scratchpad: how the learner likes to be taught (examples first, short sessions, no audio), schedules, things to keep in mind. Free form, newest first.

## review/cards.json

Flashcards for spaced repetition, managed only through `scripts/flashcards.py --file review/cards.json ...`. Never edit by hand.
