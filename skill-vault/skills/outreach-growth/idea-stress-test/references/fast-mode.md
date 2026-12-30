# Quick and deep mode

## Seven-risk checklist (use when the basic verdict is not obvious)

| Risk | Questions |
|---|---|
| Demand | Who has the painful problem today? What workaround do they use now? What behavior shows urgency: payment, repeated manual work, switching tools, asking for the same outcome more than once? |
| Positioning | Can the target user say what it is for without hearing implementation details? Is the promise a concrete outcome, not a broad category? Is there a clear alternative it must beat? |
| Monetization | Who controls the budget or the time saved? Is the value large enough for the build and maintenance cost? Would the first useful version justify payment, adoption or internal sponsorship? |
| Retention | What makes it useful after the first session? Does it create a saved workflow, history, collaboration loop or recurring decision? Would users return without reminders? |
| Trust | What data, permissions, integrations or behavior changes does it need? What proof would let a cautious user try it? What failure would make it feel unsafe? |
| Distribution | Where can the exact target user be reached repeatedly? Which existing channel, community, workflow or integration exposes the product? Is there a path beyond one launch post? |
| Feature adoption | Which existing behavior will it change? Is it tied to an active pain or just a product idea? Can adoption be measured with one clear event? |

Separate product risk from engineering difficulty. If the idea is already validated, say which evidence lowers the risk and suggest the smallest implementation slice. If facts are missing, name the missing evidence instead of inventing market claims. Be direct about weak evidence without dismissing the person.

## Pre-mortem

1. Set the scene with a date: "It is [timeframe] later. This initiative was a complete disaster."
2. Describe the disaster vividly and concretely ("the database corrupted", not "something went wrong").
3. Generate 8-12 plausible failure causes without filtering for likelihood, spread across categories:

   | Category | Failure mode | How it played out |
   |---|---|---|
   | Execution, External, People, Technical, Assumptions | what failed | the story of how |

4. Include uncomfortable possibilities: a key person leaves, a competitor moves, we were simply wrong.
5. Prioritize by likelihood (high, medium, low) times impact; look for single points of failure.
6. For the top three risks write: early-warning signs, prevention (reduce likelihood), mitigation (reduce impact), and an owner.
7. Close with what the exercise revealed that was not obvious, and the revised confidence plus what would raise it.

When several people take part, write failure narratives independently before sharing, so uncomfortable concerns surface; use it for decisions, not in the fragile early generative phase; do not manufacture fears when there are no real concerns.

## Inversion check

State the goal, ask how to guarantee the opposite, list 5-10 specific actions that would, mark which ones the plan already does or could drift into, and fix those first.

## Diagnostic questions (when the idea is vague)

1. Who is this for (a specific person, not "developers")? 2. What is the pain: how often, how bad, what do they do today? 3. Why now: what changed? 4. What is the ten-star version if time and money were unlimited? 5. What is the MVP that proves the thesis? 6. What is the anti-goal, what are you explicitly not building? 7. How will you know it works: a metric, not vibes?

Output a short product brief with the answers, risks and a go/no-go recommendation; if the answer is "build", the next step is a specification, not more diagnosis.

## Reading a project as an outsider

For an existing repository, infer what it is trying to be from the README, dependency file, recent commits and the presence of payment or billing code. Score product signals 0-10: usage growth trajectory, retention indicators (repeat contributors, returning users), revenue signals, competitive moat (what is hard to copy). Name the one thing that would 10x it and flag what is being built that does not matter. Optionally audit time to first value as a new user: install, note each friction point with timing, compare with a competitor's onboarding, recommend the top three fixes.

## Prioritizing among candidates

List the candidates; score impact (1-5), confidence (1-5) and effort (1-5); rank by impact times confidence divided by effort; apply constraints (runway, team size, dependencies); output a prioritized list with rationale. Do not rely on a single ranking: check whether ranks flip when one estimate changes by a step, and for work where a delay erodes value compare cost of delay as well.

## Deep mode rules

- One question per turn, always with your recommended answer and why.
- Explore the workspace before asking; never ask what a search would answer.
- Walk the decision tree depth first; track answered questions and their dependencies.
- Question format: `Q[i]/[total]: <question>` then `Recommended: <answer and rationale>` then `Confirm, or override?`
- Do not invoke other methods or start building until the outcome-defining decisions are locked; if the user says to run it anyway, carry unresolved branches as flagged open items.
- Save a partial interrogation to a file if it is abandoned.
