# Review (post-mortem) mode

Score a decision against the criteria written before the decision, not against what you now wish you had written. Run at the revisit date, when a kill criterion fires, after a reversal, or quarterly on the past quarter's decisions. Output: `reviews/<date>-<slug>.md`, and update the record (`status: REVIEWED`, `reviewed: DATE`).

## Inputs

The decision record, the actual outcomes (numbers, events, signals), and the execution plan if one exists. If outcome data is missing, say which and mark that row "not measured"; do not estimate from memory.

## Steps

1. **Event description.** Expected outcome, actual outcome, when the gap first became visible, impact. Precise numbers beat adjectives.
2. **Score the criteria.** One table row per success criterion (threshold, actual, met yes/no) and per kill criterion (threshold, actual, triggered yes/no). Overall: WIN, PARTIAL, LOSS or MIXED.
3. **Re-score the dissent.** For each preserved objection: did it materialize (yes, no, partly), what did it cost if yes, one-sentence lesson. Dissenters are directionally right more often than expected; this builds calibration.
4. **Assumption audit.** Each framing assumption: held, did not hold, partly, and why.
5. **First instinct versus final call.** Was the first instinct better, worse or the same as the analyzed call? Did the analysis add information or only rationalization? Record the pattern across reviews.
6. **Blameless root cause (only for PARTIAL, LOSS or MIXED).**
   - Run "why" up to five times until you reach a condition you can change with a concrete action. Bad chain: ends at "that is just how the market is". Good chain: ends at an owner, a criterion or a process that did not exist.
   - Separate contributing factors (made it worse, would recur as a similar failure) from the root cause (fix it and the class of problem stops).
   - List warning signs that were visible earlier, who saw them, and why nothing happened.
   - Separate in-control from out-of-control factors; "out of our control" must not be used to dodge accountability.
7. **Change register.** Each change: what exactly changes, owner, due date, how it will be verified. Vague items ("communicate better") are rejected.
8. **Verification date.** Set one date to check that the changes happened and worked. Without it the review is theater.
9. **Disposition.** WIN: archive and log the lesson. LOSS or MIXED: schedule a fresh decision for the follow-up, or record a supersede.

## Tone

Blame is cheap, understanding is hard. "The person did not qualify the deal" is blame. "Our qualification criteria had not been updated when the segment changed and nobody owned them" is understanding. Prefer the second; ask which one prevents recurrence.

## Anti-patterns

- Editing the original criteria. Add a dated note instead.
- Scoring "met" because the spirit was met. Use the threshold.
- Skipping the review because the outcome was good. Lucky wins teach the wrong lessons; score them the same way.
