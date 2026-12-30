---
name: step-back
description: "Pause a conversation lost in details and reassess from the original goal. Ends Continue/Pivot/Pause. bir adım geri, büyük resim, doğru yolda mıyız"
metadata:
  source: "z2o-vault:core-skills"
  runtime: "antigravity"
---

# Step back

Halt the current thread and reassess, from the original goal forward, where the conversation is heading: direction, assumptions and bias. Output is flowing prose that ends in a mandatory decision.

## When to use

- The user says "step back", "zoom out", "big picture", "sanity check this", "are we on track", "are we overthinking this", "are we missing something", or the Turkish equivalents (bir adım geri, büyük resim, doğru yolda mıyız, varsayım kontrolü).
- The conversation has gone about 10 turns deep on implementation detail with no strategic check-in, or hit repeated dead ends or pivots. Here, offer the step back in one sentence and run it only after a yes; never start it unprompted.
- Either side may have lost the big picture: the user is buried in detail, or you notice you have been executing without re-checking the goal.

## When not to use

- Fewer than about 5 turns of context, quick lookups, or a moment that needs plain execution.
- The agent is repeating the same failing command or has made two failed attempts at one fix. That is a debugging or unstick loop (change the approach, form a new hypothesis), not a reflection.
- The user said "stop reflecting": drop back to the task immediately.

## Steps

1. **Stop.** Do not continue the in-progress task or reflect "on the side". A pause has a visible break in cadence.
2. **Check context.** If the conversation is too thin to reassess (fresh chat, bare "step back"), ask exactly one question and then run:
   "What should I reassess: 1) the goal, are we solving the right problem; 2) the approach, is this the best path; 3) the assumptions; 4) all of these (default)?"
   With normal context, ask nothing.
3. **Re-read from the original goal**, not only the latest turns. Work through five axes:
   - Macro: what was the goal at the start, where is the work now, is the shift a productive narrowing or drift, how does the current step connect to the objective.
   - Gaps: unverified assumptions, missing users or stakeholders, skipped constraints (technical, regulatory, resource), dismissed alternatives worth a second look, external factors such as timing and dependencies.
   - Framing: right problem or an adjacent easier one, a simple path being over-built, a harder but more valuable path being avoided, what a fresh pair of eyes would do differently.
   - Bias, naming each one found with its evidence and a corrective move:

     | Bias | Cue |
     |---|---|
     | Confirmation | only evidence for the working hypothesis is cited |
     | Sunk cost | "we are already far enough in" instead of fresh cost/benefit |
     | Anchoring | everything compared against the first option mentioned |
     | Complexity | steps or safeguards added without individual justification |
     | Recency | last few turns outweigh older, important context |

   - Alignment: does the direction serve the user's actual goal, is it the best use of their time now.
4. **Write it as prose**: no headers, no bullet lists, tight but thorough. Every observation points to a specific moment ("at the start the goal was X; by the tenth exchange we were on Y"). Criticize directly when warranted; validate with concrete reasons when the path is sound.
5. **Close with one decision**, always specific:
   - `Continue.` plus why.
   - `Pivot to <X>, away from <Y>.` plus evidence.
   - `Pause for <question>.` plus the cost of proceeding without the answer.

## Verification

- The text reads as prose and ends with Continue, Pivot or Pause plus concrete reasoning, not "think more about this".
- Each claim cites a specific point in the conversation; none is vague reassurance.
- If the path is sound you said so and gave reasons instead of inventing problems.
- At most one clarifying question was asked.

## Pitfalls

- Reassessing only the last turns; that is a summary, not a step back.
- Manufactured problems or empty praise ("looks good").
- Continuing the task while "reflecting".
- Auto-running on an implicit signal instead of offering.
- Hardcoded names or domain assumptions; stay generic.
