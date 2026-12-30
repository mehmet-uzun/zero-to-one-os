# Claim levels and test-data debt

The words in the final report are limited by what was observed. `success: true` or exit 0 means the run ended without an error; a run whose writes were all simulated also ends without an error. Read the evidence, not the status.

## Levels

| Level | Meaning | Words you may use |
|---|---|---|
| verified | Every required gate has current evidence from a real run, every planned part was exercised, parent re-verification agreed | verified, tested, working, done |
| partial | Some parts ran and passed, others did not run (an early exit, an empty input set, a branch not reached) | name exactly which parts were verified and which were not |
| unproven | No run exercised the claimed path (saved, linted or statically validated only) | "not verified"; never "fixed", "working", "no errors", "ready" |
| failed | A required gate failed or was abandoned | name the failing gate and the evidence |

## Rules

- A save, a build or a static validation is not execution evidence. Narration is not evidence.
- For a produced artifact (a file, a document, generated output), read the real output before calling it complete. Do not infer correctness from the fact that a step ran.
- Quantitative claims ("22 rows written", "columns matched") must be read back from the actual output or from the target system, not from the success status.
- Output of a simulated, pinned or mocked step is fixture data. Never quote it as what the system produced.
- With several triggers or entry points, coverage is the union of the passing runs only. A failed pass adds nothing.
- Coverage can hide behind an early exit: a lookup that returned zero items stops everything downstream. If a gate checked zero items, it is not "clean". Seed minimal data to reach the rest, or report partial.
- When you could not run the failing path or inspect the artifact, say so: "I could not verify X because Y", and name what is unconfirmed. An honest "could not verify" beats an unverified success claim.
- Draft versus live: a verified draft says nothing about production. State separately whether the verified version is the one that is live.
- After a failure, a changed approach counts as a retry. Report an exhausted budget as exhausted.

## Test data left behind

A live check against a real system can leave real artifacts: a row, a message, a record. That mess is yours.

1. Name what it left behind in the message that reports the run (which record, where, how to recognise it). Read it back from the actual output rather than guessing. This applies to any live run in the conversation, not only this turn.
2. Offer to remove it yourself with the same means that wrote it. Do not claim you have no way to delete it when you just used a write interface.
3. Ask before deleting. Removal is destructive; something labelled "test" may still be data the user wants. Never clean up silently.
4. Do not stack test data. Do not offer another live run against the same target while an earlier artifact is still there.
5. If the user declines, note that it is still there and move on without re-asking.
6. Not every write is test data. When the live run was the point, what it wrote is the deliverable.

## Waivers

A gate may be waived only by the human owner, with a written reason. The agent never grants its own waiver. The handoff block lists every waiver next to its gate id.
