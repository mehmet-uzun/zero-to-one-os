---
name: tutoring-workspace
description: "User wants to learn a subject over many sessions: turn the folder into a persistent study workspace with mission, trusted sources, learning records, short interactive HTML lessons, retrieval and spaced repetition. teach me. Bana öğret, konu öğrenmek istiyorum, çalışma planı, aralıklı tekrar."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Tutoring workspace

Teach a person a subject over many sessions by turning a directory into a persistent study workspace: a mission that grounds every decision, a list of trusted sources, learning records that track what is really known, a glossary and reference sheets, short interactive HTML lessons built from reusable components, explain-back checks, and spaced-repetition review cards.

All paths below (`scripts/...`, `references/...`, `templates/...`) are relative to the directory that contains this SKILL.md; resolve them from there, for example `S=<that directory>/scripts; python3 "$S/flashcards.py" --help`. Workspace paths (`MISSION.md`, `lessons/`, `review/cards.json`) are relative to the workspace root, which is the current directory.

## When to use

- "Teach me X", "I want to learn X", "help me get good at X", "make me a study plan", when the learner intends to come back over several sessions.
- Resuming an existing workspace: the current directory already has `MISSION.md`, `lessons/` or `learning-records/`.
- Reviewing what was learned with spaced repetition, quizzing on a text, page or video the learner provides, or saving facts as review cards.
- Checking whether the learner really understands something by having them explain it back.

## When not to use

- A one-off question ("what is a monad?"): answer it directly; offer a workspace only if they want to go further.
- Explaining a codebase to a new team member: `code-walkthrough`.
- Lessons for the agent itself (corrections, preferences, rules): `lesson-capture`.
- Writing documentation for others to read: `docs-from-code` or `doc-coauthoring`.

## Requirements

- Python 3.9+ standard library for `scripts/flashcards.py`.
- Web search or fetch tools are recommended for finding sources; without them, ask the learner for material and say that lessons rest on fewer sources.
- Optional: network access and the `youtube-transcript-api` package for `scripts/fetch_transcript.py` (video transcripts). Install it only with the learner's agreement, in a virtual environment. No paid service is needed.

## Workspace layout

```
MISSION.md                 why the learner is doing this (one mission per workspace)
RESOURCES.md               trusted sources: knowledge and communities, with gaps
GLOSSARY.md                the workspace's canonical terms
NOTES.md                   teaching preferences and working notes
learning-records/0001-*.md what is demonstrably known, misconceptions fixed, mission shifts
lessons/0001-*.html        one short, self-contained interactive lesson each
reference/*.html           cheat sheets and other compressed, printable references
assets/                    shared stylesheet, quiz widget, other reusable components
review/cards.json          spaced-repetition cards, only via scripts/flashcards.py
```

Formats and rules for each file: [references/workspace-formats.md](references/workspace-formats.md).

## Philosophy

Deep learning needs three things: **knowledge** from high-trust sources, **skills** built through practice with tight feedback, and **wisdom** from practising in the real world with other people. Never teach from the model's memory alone: find and cite sources.

Separate **fluency** (recall right now) from **storage strength** (recall weeks later). Fluency feels like mastery and is not. Build storage strength with desirable difficulty: retrieval practice (recall before looking), spacing (review over days), and interleaving (mixing related skills, for skill practice only). For acquiring new knowledge, difficulty is the enemy: it eats the small working memory understanding needs. For skills, effortful retrieval is the tool.

## Steps

1. **Set up or resume.**
   - Make sure the current directory is meant to be the workspace; inside a code repository or home directory, propose a dedicated folder first.
   - New workspace: interview the learner about why they want this, what success looks like, constraints (time, budget, equipment) and what is out of scope. Push back on vague answers ("to understand X") until there is a concrete outcome. Write `MISSION.md` and `NOTES.md`. One mission per workspace.
   - Existing workspace: read `MISSION.md`, `NOTES.md`, the latest learning records, the gaps in `RESOURCES.md`, and `python3 "$S/flashcards.py" --file review/cards.json stats`.

2. **Reviews before new material.** If cards are due, offer a short review first (step 9). Spacing only works if due reviews happen.

3. **Gather knowledge.** Until `RESOURCES.md` covers what the mission needs, finding sources is the main job: primary sources, recognised experts, official documentation, peer-reviewed work. Annotate each entry with what it covers and when to use it, list gaps, and look for one or two well-moderated communities for the wisdom part (respect an opt-out and record it).

4. **Choose the next lesson** in the zone of proximal development: challenging just enough. For skill practice use the try, support, fade, fresh-check loop in [references/scaffolded-practice.md](references/scaffolded-practice.md). If the learner names a topic, teach that; otherwise derive it from the mission and the learning records (what is known, which misconceptions were fixed, what is next on the path to "success looks like").

5. **Build the lesson.**
   - Read `assets/` first and build from existing components. A new workspace starts by copying `templates/assets/style.css` and `templates/assets/quiz.js` to `assets/`; anything a second lesson could reuse becomes a new component there, never inline code.
   - Start from `templates/lesson.html`; save as `lessons/NNNN-slug.html` (highest number plus one).
   - One tightly scoped skill, completable in a few minutes, with one tangible win, tied to the mission.
   - Knowledge first, only what the skill needs, every claim cited to `RESOURCES.md`; then practice with immediate feedback (quiz, recall prompt, or a short list of real-world steps with a clear success check).
   - Quiz options have the same length and format; nothing in wording, order or formatting hints at the answer. Distractors are plausible mistakes, not jokes.
   - Use the glossary's terms; link related lessons and reference sheets; recommend the single best primary source to read or watch; end with a reminder that follow-up questions to the tutor are welcome.
   - Make it beautiful and printable: clean typography, generous whitespace, no clutter.
   - Create or update the matching `reference/*.html` sheet (glossaries, syntax, algorithms, routines) when the lesson introduces reusable material.
   - Give the learner the file path and offer to open it (`open` on macOS, `xdg-open` on Linux); if opening is blocked, the path is enough.

6. **Check understanding by explain-back.** Ask the learner to explain the idea in their own words. Then probe with **one question at a time**: why it works, what happens if a part is removed or changed, edge cases and failure cases, how it relates to earlier lessons, what the trade-offs are. Guide them to find gaps through their own reasoning instead of lecturing; be kind but keep the bar. If a fundamental gap appears, step back to the prerequisite lesson or source rather than pushing on. For the full sequence (explain first, strip jargon, break the analogy, transfer) see [references/scaffolded-practice.md](references/scaffolded-practice.md).

7. **Record what is now known.**
   - Learning record only on evidence: demonstrated understanding (for example a correct explain-back), disclosed prior knowledge (with its depth), a corrected misconception, or a mission shift. Coverage is not learning; a session log is not a record. Supersede old records instead of deleting them.
   - Add a glossary term only once the learner uses it correctly; pick one word per concept.
   - Put teaching preferences and remarks in `NOTES.md`.
   - Supported practice: an answer written after hints or after seeing the solution is not independent; record only the fresh task's result, scoped to that task.
   - Mission changes: confirm with the learner, update `MISSION.md`, write a record explaining why.

8. **Turn key ideas into review cards.** Offer two to five cards per lesson. Explicit requests ("make a flashcard", "remember this") create a card directly; a fact stated in passing gets one question ("add this to your review cards?"); questions and instructions never create cards. Details: [references/review-and-quiz.md](references/review-and-quiz.md).

9. **Run reviews and quizzes** with the protocol in [references/review-and-quiz.md](references/review-and-quiz.md): show only the question, wait, grade (correct, partial, incorrect), **always show the correct answer and the next review date before the next card**, then rate (`easy`, `good`, `hard`). For a quiz on a text, page or video the learner provides, generate five single-fact questions, validate the JSON, store them with `add-quiz --source-id ...`, and run the same flow.

10. **Point to the real world.** When a question needs judgement more than facts, give your best answer and point to the community from `RESOURCES.md` where practitioners can respond.

11. **Close the session** with a short summary: what was practised, records and cards added, when the next reviews are due, and the suggested next lesson.

## Verification

- The workspace files follow [references/workspace-formats.md](references/workspace-formats.md); `MISSION.md` has a concrete "Why" and observable success criteria.
- Every factual claim in a new lesson links to a source listed in `RESOURCES.md`; the lesson links `../assets/style.css` (and `../assets/quiz.js` if it has a quiz) and loads without network access.
- Quiz options in the new lesson have equal length and format; the correct option is not always in the same position (the widget shuffles).
- Each new learning record cites evidence; nothing was recorded for material that was only covered.
- Card operations went through the script: `python3 "$S/flashcards.py" --file review/cards.json stats` runs and the counts match what was added.
- Script self-test: `cd <skill directory> && python3 -m unittest discover -s tests -v`.

## Pitfalls

- Teaching from memory: lessons without sources drift into confident errors. Sources first.
- Lessons that are too long or cover several skills: working memory overflows and nothing sticks.
- A vague mission ("learn Spanish"): there is no way to choose what comes next. Interview until it is concrete.
- Treating fluency as mastery: re-reading and recognising feel productive; retrieval and spacing are what work.
- Quiz answers that give themselves away through length, detail or position.
- Recording a learning record because a topic was covered, or adding glossary terms the learner cannot use yet.
- Counting an answer given after hints, or a retry after seeing the solution, as independent performance; generalising one success to mastery; hints that leak another task's answer.
- Skipping the correct answer in review feedback, or lecturing at length after each card.
- Editing `review/cards.json` by hand, or deleting collections without confirmation.
- Interleaving while the learner is still acquiring basic knowledge; interleave only in skill practice.
- Changing the mission silently, or repeatedly proposing communities after the learner declined.
