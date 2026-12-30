# Scaffolded practice and explain-back

Two in-chat loops that run inside steps 4 to 7 of SKILL.md. Neither needs a generated page; both work as plain conversation and feed learning records and review cards.

## 1. Supported practice loop (try, support, fade, check)

Use it when the learner works on a skill (solving, writing, coding), not when they only need to absorb new knowledge.

1. **Independent attempt first.** Give one short task tied to the lesson goal and ask for the answer plus the reason for the key step. Before this attempt show no solution, hint or answer to the target task. If the learner needs accessibility help (reading aloud, input method), allow it and note it.
2. **Read the response, do not label the learner.** Do not infer ability from a self-description, a level, one wrong answer or one correct answer. Ask what the response shows: missing key knowledge, execution trouble, unclear task, or too little evidence. If two explanations lead to different help, ask one question that separates them. Phrase findings as "you wrote X, which may mean Y", never "deep down you think".
3. **Branch on the evidence.**
   - Correct and well reasoned: reduce support, give a slightly varied task or finish; do not force a walkthrough.
   - Cannot do it: give help for the observed block only (table below).
   - No attempt or vague reply: invite one small doable action; make no ability judgement yet.
4. **Give one kind of support, then stop and wait.** Never write the remaining reasoning, fill in the learner's answer and declare them independent in the same message.

| Observed block | Support | Learner still does |
|---|---|---|
| Missed a key condition | Point at the condition or ask a directional question | Spot the relation, choose the next step |
| Knows the idea, too many steps | Step card, diagram, partly finished task | Complete the key step and explain it |
| Missing knowledge or method | Short explicit teaching, or a worked example on a different problem (say why each step is chosen and how to check it) | Apply the method to the target task |
| Repeated failure, frustration | Shrink the goal, go back to a prerequisite, change representation | One small step that still teaches |

5. **Fade the support.** After the learner's supported response, decide which help to keep, add or remove. Fade because the learner took over the action that needed help, not because N attempts passed. If they stall again, restore targeted help or shrink the goal.
6. **Fresh comparable check.** Give a new task with the same required knowledge, key steps and difficulty (change numbers or surface context), with the earlier hints removed. Do not add a rule that was never taught in the same task. Harder variants are labelled new challenges and need their prerequisites checked first.
7. **Check for answer leakage.** The worked example, supported task and fresh check must not share an answer, and no hint, option or example may reveal the answer to another task. Judge independence by the reason or key action, not only the final answer.

## 2. Recording rules for practice

Record only what happened:

- the first independent attempt (quote or summary) and the task;
- what help was given and whether the target answer was shown;
- what the learner did themselves after the help;
- which support was removed and what happened on the fresh task;
- the next step: independent practice, more support, extra teaching, or stop.

Rules:

- A question that points at a solution step ("add or subtract, how much?") is support. An answer written after it is "done after step prompt", not independent.
- Once the learner has seen the solution, label that task "solution seen" and pick a new task for the independence check.
- A correct answer after seeing the answer, or a high score on a retry, is not first-attempt performance.
- Scope each conclusion to the task: "solved 5x+4=34 without step hints", not "has mastered linear equations". One success never proves durable mastery.
- Leave unattempted items pending; do not prefill success, a misconception or progress.
- An AI-written example is teaching material, not learner performance. Only one helper gives hints at a time.

Write a learning record (SKILL.md step 7) only when the fresh independent task supplies the evidence.

## 3. Explain-back sequence (Feynman style)

Use it in step 6 when checking understanding of one concept. Keep the concept boundary small and name the audience the learner explains to (for example someone who has not studied it).

1. **Learner explains first**, without notes, before you show any standard definition or source text. No first explanation means no loop.
2. **Find the smallest gap:** one or two key jumps, wrong causal links, terms used as stand-ins, or omissions. Let the learner say where they got stuck instead of only showing your verdict.
3. **Rebuild by questions, one at a time.** Each question targets one gap ("why does that follow?", "what changes if the condition changes?"). Supply a needed fact only after several questions fail and the learner agrees.
4. **Second version.** Ask for the explanation again with light structural hints that point at the causal chain, not at your answer. Keep version 1 and version 2 so the difference is visible.
5. **Strip the jargon.** Pick terms the learner actually used and ask for the explanation without them, or for a counterexample that exposes rote wording.
6. **Break the analogy.** The learner proposes an analogy and says where it fits and where it fails; at least one failure point must come from them.
7. **Transfer.** Pose a situation not used earlier, possibly without naming the concept, including a boundary case or changed assumption.
8. **Close with the learner's own words:** what they can now explain, how they first understood it, where they got stuck, the new explanation, the analogy and its limit, the new problem solved, what they still cannot explain, and the next goal. This feeds `NOTES.md`, a learning record (only on demonstrated understanding) and the glossary (only for terms they now use correctly).

A fluent recital of the definition does not pass: steps 5 to 7 separate memorised wording from understanding.

## 4. Limits

A chat tutor can diagnose each reply; a static lesson page cannot. If a lesson page offers hints, present them as learner-chosen help, not as an automatic diagnosis or fading. Do not claim a single activity measures a stable level.
