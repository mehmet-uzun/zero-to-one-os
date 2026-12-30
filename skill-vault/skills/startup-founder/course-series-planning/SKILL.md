---
name: course-series-planning
description: "Plan a multi-session course or training series: narrowing brief rounds, one explicit sign-off on the full list, sessions built from what really exists, optional spiral revisits. Kurs serisi planla, 7 günlük eğitim programı, müfredat."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Course series planning

Plan several teaching sessions that belong together (a 7-day course, a four-week onboarding track, a semester unit, one lesson per chapter of a book): get the brief straight, get explicit approval of the whole list before producing anything, then build session by session without losing the thread.

## When to use

- The request is a sequence of sessions: "7 gün Python", "onboarding programı", "turn this book into a lesson per chapter", "design a 6-week workshop series".
- A series where core ideas should return at deeper levels (spiral mode, below).
- Any bulk production job where the whole list should be approved before the work starts and a brief must be collected in rounds.

## When not to use

- One session, however large: use `backward-course-design` and `learning-session-formats`.
- Self-study over time for one person: use `tutoring-workspace`.
- Interviewing the user about a plan that already exists: use `plan-grilling`. This skill reuses its round-based questioning for a brief that does not exist yet; do not duplicate its design-tree procedure.
- A series that only needs sequential coverage with no deliberate revisits: stay in default mode, not spiral.

## Steps

1. **Clarify in two or three rounds, each narrower than the last.** One message per round, at most three big questions each.
   - Round 1, where this lands: who the learner is and what they want out of it. Put the example into each option ("complete beginner, never wrote code", not "beginner").
   - Round 2, the shape, built from Round 1 answers: session length, pace, language, how hands-on, case domain. If options could have been written before the answer, it is a form, not a conversation.
   - Round 3, only if real: a source book or syllabus to build from, how much checking (quiz per session, one at the end, none). Skip when neither would change the plan.
   - Open each round by saying what you took from the previous answer. Never ask what the request already settled; state it as your decision for the user to overrule ("30 minutes per session, English instruction, change it if wrong"). If the request is already specific, skip to step 2.
   - Facts you would have to verify rather than recall are researched before the sign-off, not after.
2. **Sign-off gate. Build nothing before the user approves the full series.** In its own message after the rounds, present: series title and session count; every session on one line (title, what it is for, what the learner can do at the end); every decision you made that they may disagree with (level, order, omissions). Then ask for an explicit go and offer alternatives: change the count, reorder, drop or add, adjust level. Silence or an ambiguous answer is not a go. After any change show the revised list and ask again.
3. **Design the series.**
   - Progression: each session opens where the last closed; assumed knowledge was taught earlier in a recognizable form.
   - Self-contained: each session stands alone with its own opening, payoff and enough framing. Half a lesson is not a lesson.
   - Review hooks from session 2: reactivate earlier material by using it on the new problem, not restating it.
   - Difficulty curve: rises steadily. Check for the three-easy-then-one-hard failure; split the heavy session and say so at the gate.
   - Titles say what the session does ("Day 3: turn repeated chores into a function"), not "Basics (3)".
4. **Execute after the go.** Create one shared folder or index for the series. Per session in order: build it with the single-session skills; before starting one that builds on an earlier session, read what was actually produced for that session (outline or content), not what was planned; write a three or four sentence recap (what it covered, what the next one starts from); verify the session is filed in the series location, fixing it immediately instead of at the end.
5. **Keep context lean.** The recap is the series memory: about the session, not tool detail or ids. Re-read earlier outputs instead of re-quoting them or restating the whole plan each step.
6. **Failures.** One failed session does not abort the series; record it for the rework list.
7. **Finish** with the series location, an ordered summary of what was built and a rework list (or "none").

### Spiral mode (only when the user explicitly wants revisits at rising depth)

1. **Concept spine first.** Choose 3 to 6 core ideas, each one transferable sentence (not a noun), each with an initial and a final understanding target.
2. **Spiral map.** For each concept, the encounter history across sessions: intuitive experience, mechanism, multi-variable relations, formal model, transfer to an unfamiliar case, integration with other concepts. Mark first contact, deepening, synthesis, and beside each mark write what structure is new; a table of symbols with no new-structure note is worthless.
3. **Every revisit answers "what is higher this time than last time"** in at least one dimension: complexity, abstraction, relation density, representation, transfer distance, boundaries and counterexamples. If none is higher, it is repetition: rewrite.
4. **Growth operators** (one main plus a few helpers; stacking all just piles on difficulty): add complexity (variables, interactions); add relation (a necessary link to another concept); abstract (case to general model); formalize (symbols, model, professional language); change representation (hands-on, picture, symbol); increase transfer distance; add exception (counterexample, limit).
5. **Plan each revisit:** what to keep (no reteaching), what to add, what to reorganize into a mechanism, where to transfer.
6. **Per-session contract (teacher-side):** returning concepts; new concepts; added complexity; new relation; representation shift; transfer target; future hook (deliberate incompleteness is fine: a usable but incomplete early model, reorganized later).
7. **Concept memory kept in the working conversation:** concept id, encounter history, representation history, complexity level, known relations, misconceptions seen, examples used, transfer distance, mastery evidence, next revisit target. Update it from what was really built before each next session.
8. **Approve the architecture** (spine, timeline, spiral map, learner progression, contracts) at the sign-off gate, before building. Then build the whole approved series without pausing between sessions unless the user asked for batch reviews.
9. **False-spiral check after the series, per concept:** same concept, no rise in complexity (repeated, not spiraled); only new terminology (vocabulary inflation); old concepts never return (linear curriculum); review only at the end (review curriculum); same context and representation each time (context repetition); only harder exercises, not deeper concept (difficulty escalation). Fix the contract or briefs and recheck.
10. Keep the spiral metadata (spine, encounter, operator, contract, markers) out of learner-facing text; the "what grew" note lives in the brief.

## Verification

- At most three rounds happened, each consuming the last answer; no question was asked that the request already answered.
- A recorded explicit go exists for the full list before the first session was built.
- Each session stands alone, opens from the previous one's real output, and the difficulty curve has no cliff.
- Every session is in the series location and the final summary lists them in order.
- Spiral mode: every concept has start and end targets and a full history; every revisit names its main operator and new structure; false-spiral check passed.

## Pitfalls

- Writing questions as prose and treating silence as consent.
- Planning from the original outline instead of what was actually built.
- One huge questionnaire disguised as rounds, or a fourth padding round.
- A session that only works as the continuation of another.
- Spiral without discipline: more terms or harder exercises are not deeper understanding.

## References

Related: `backward-course-design` (each session's goal, evidence, activities), `learning-session-formats` (each session's format), `plan-grilling` (questioning an existing plan).
