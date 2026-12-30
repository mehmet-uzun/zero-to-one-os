# Idea evaluation: sharpening a new project

Goal: leave with a sharper idea, a bounded risk list, an explicit success metric and one deliberately fixed parameter.

## Step 1: Sharpen before judging

State the idea precisely enough to evaluate it. Watch for:

- **A method looking for a question.** "I want to apply technique X" is not a project until paired with a specific question X answers that nothing else can.
- **Wrong altitude.** Too abstract ("understand resistance") cannot be risk-assessed; too narrow ("run this one assay") skips why it matters. Aim for a level where one falsifiable claim can be stated.
- **Exciting part and actual plan do not match.** Ask what result would make this a big deal, then check whether the method could produce that result, not just adjacent data.
- **Borrowed excitement.** Excitement from someone else's paper or talk, with no line to what this project adds, needs another pass.

Reflect the sharpened idea back in one paragraph and confirm before moving to risk.

## Step 2: Count the miracles

For each major risk ask: is it a known uncertainty (an experiment resolves it either way) or a hoped-for one (the plan only works if it comes out a specific way)? Hoped-for ones matter.

| Independent hoped-for outcomes | Reading |
|---|---|
| 0-1 | Well-bounded. Pursue largely as scoped. |
| 2 | Acceptable, with an explicit go/no-go checkpoint after the first resolves, before committing to the second. |
| 3 or more | Narrow to the single riskiest assumption and test that alone first, instead of building the chain before an early link fails. |

For each risk record what would falsify it fastest and cheapest, and what happens to the rest of the project if it does. Run the precedent check ([precedent-check.md](precedent-check.md)) before calling a risk novel or unaddressed.

## Step 3: Define the success metric

One sentence: what specific result, if obtained, means this was worth doing. This differs from "what am I measuring"; it is the threshold separating success from a null or inconclusive result worth reporting as such. If the answer is vague, ask:

- What would make you say "this did not work, and here is why", rather than "still ambiguous, run it again"?
- Would a strong reviewer agree that hitting this threshold is the interesting outcome, or is a more interesting question hiding one level up?

Also write the stop criterion: the result or the budget at which the project ends.

## Step 4: Fix one parameter, float the rest

List the 3-5 major design choices (model system, cohort or dataset, comparator, readout, timeline). Classify each:

- **Fixed:** committed now; changing it later restarts the project.
- **Floating:** deliberately open, decided from early results.

Pick exactly one parameter, the one that most determines whether the rest of the plan makes sense, and fix it explicitly. Everything else is flagged as intentionally flexible.

## Closing deliverable

A 1-2 page markdown summary: Sharpened Idea, Risk List (cheapest de-risking step per risk), Success and Stop Criteria, Fixed Parameter with the floating ones listed under it. Not a grant-style proposal unless asked.
