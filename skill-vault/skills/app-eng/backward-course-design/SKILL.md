---
name: backward-course-design
description: "Design a lesson, workshop or training session backward: enduring understanding, essential question, assessment evidence first, then activities. Ders planı, eğitim tasarımı, atölye planı, ters tasarım, öğrenme hedefi, değerlendirme kanıtı."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Backward course design

Plan one teaching session (lesson, workshop, training, tutorial) by deciding first what learners must understand and how that will be proven, and only then choosing activities. The output is a session blueprint the user can deliver or hand to a generator.

## When to use

- The user is designing a lesson, a class, a workshop, an onboarding session or a training for other people, and the content is a list of facts rather than a designed experience.
- "Design a lesson on X", "plan a workshop for my team", "ders planı hazırla", "eğitim tasarla", "öğrenciler bunu gerçekten anlasın".
- A draft session exists and every part must be tested against "which understanding does this serve".

## When not to use

- Learning a subject yourself over many sessions: use `tutoring-workspace`.
- Choosing the delivery format (lecture, workshop, hands-on exploration, procedural training): use `learning-session-formats` after this skill fixes the goals.
- A multi-session series with sign-off and spiral revisits: use `course-series-planning`.
- Stress-testing a plan that is not a teaching plan: use `plan-grilling`.
- Slide visuals, brand style or importing an existing deck: not this skill.

## Steps

1. **Scope.** Single standalone session, or a unit of several? For a unit, do stages 1 to 3 for the whole unit first (big idea, unit-level essential question, unit performance task), get the user's confirmation of that blueprint, then derive each session's sub-understanding, sub-question and sub-assessment. Ask only if the request cannot tell which one it is.
2. **Fix the unknowns cheaply.** Learner level, session length, subject, setting. Ask at most two load-bearing questions in one message; default the rest (45 to 90 minutes, mixed prior knowledge) and state the defaults as decisions the user may overrule.
3. **Stage 1, desired results.**
   - Enduring understanding: 1 to 3 sentences of an idea learners can still use and transfer after the session. Not a fact list.
   - Essential question: 1 or 2 open questions with no single answer, which the session returns to repeatedly.
   - Write the learning contract: "Learners will do X so that Y becomes visible through evidence Z." Use observable verbs (annotate, compare, justify, test, revise, design, decide, present), never "understand" or "master".
4. **Stage 2, assessment evidence before activities.**
   - Performance task, written as GRASPS: Goal, Role, Audience, Situation, Product, Standards.
   - Misconception diagnosis: a check whose wrong options come from real misconceptions and requires a reason, not just a choice.
   - Transfer check: a new case with changed conditions, same reasoning structure.
   - The performance task is the end of the learning path: earlier activities supply concepts, evidence or practice for it. Never bolt an unprepared task on at the end.
5. **Stage 3, learning plan with WHERETO.** Check every activity against: Where and why (learners know the destination and its value), Hook (a real, conflicting situation that opens the essential question), Equip (evidence and logic to build the concept), Experience (learners operate, simulate or make the concept), Rethink and revise (re-apply in another context and correct the understanding), Tailor (scaffolds and extensions for different starting points), Organize (order that builds understanding and returns to the essential question).
6. **Carry the authentic context through.** The real-world context must open the session, be used in the central task, and return in the assessment with a new case. A story dropped after the opening is decoration.
7. **Sequence the segments.** A workable default for one session: frame the question and situation; build the concept from evidence; hands-on making of the core idea; diagnose or transfer in a new case; performance task; check and return to the essential question. Adjust to the evidence, do not force the template. Each segment entry states: title, learner action, evidence collected, link to neighbors.
8. **Title segments by what learners do or discover** ("Drag the angle and watch the range change"), not by topic headings ("Introduction", "Case study", "Summary").
9. **Optional parallel goal** (add only when the user asks, at most one or two). Declare it separately from the concept goal and make it serve the concept task: a learning-strategy goal (retrieval before looking, self-explanation, predict-then-check, monitoring understanding) or a social-emotional goal (noticing confusion, taking another stakeholder's view, critiquing the idea rather than the person, weighing consequences). Delete any embedded element that cannot answer "which concept does this serve". Keep planning labels out of learner-facing text; use plain actions ("write the answer before you look"). Do not force personal disclosure or diagnose anyone. Frustration paths must offer feedback and a retry, never a dead end.

## Verification

- Contract sentence present with an observable verb and named evidence.
- Every segment answers "which understanding or essential question does this serve"; unanswerable segments are removed or rewritten.
- The performance task, the misconception check and the transfer check all exist and the earlier segments feed them.
- At least one segment has learners operate, judge or create, not only listen.
- The authentic context appears in opening, task and assessment.
- No planning jargon in learner-facing text; no invented standards, quotes or source facts.

## Pitfalls

- Activity-first planning, then retrofitting an objective.
- "Students will understand" objectives.
- A final project with no earlier practice for it.
- Distractors that are random, so the diagnostic reveals nothing.
- Parallel goals turning into a second course; if the user wants study skills or social-emotional learning as the main subject, confirm the scope first.
- Unit work started session by session before the unit blueprint is agreed.

## References

Related: `learning-session-formats` (format and structural ratios), `course-series-planning` (multi-session series).
