# Case calibration and the improvement loop

Calibration right-sizes assertions against a real run. It never makes a case pass.

## Write from intent, then calibrate once against a real run

1. State the must-haves any correct solution satisfies, from the request alone.
2. Draft the case: the conversation in the user's voice (goal and real constraints, not the implementation); the smallest number of turns that still reproduces the behaviour (keep a turn only if it is load-bearing: a value the agent must ask for, a correction the case tests, an approval that gates the work); trim oversized requests to fit the run budget and note the trim in the case description.
3. Smoke-test the environment with one case before any batch.
4. Run the case once for real and read the transcript and the artifact.
5. Calibrate: relax an assertion that pins a choice the user left open; tighten one a wrong output would slip past. Do not transcribe the observed run into assertions; that tests "did it repeat this run", not "did it solve the problem".

## A red is signal

**Rule out the environment first.** If every case fails the same way (identical execution error, or every run erroring before doing anything), suspect the environment: stale build, missing dependency link, wrong endpoint, expired auth. Fix it, restart whatever holds the old build in memory, re-run one case, then the batch.

Then classify each remaining red, and keep it:

| Class | What it means | Action |
|---|---|---|
| Real capability gap | The system is wrong or misses what the user asked | Keep red. Prefix the case description `Capability-gap finding: <X>; flips to a regression guard once fixed.` Propose (do not file unasked) a ticket with the case link, the failing assertion verbatim, what happened instead, and the blast radius if known |
| Harness limitation | Output is correct but the harness cannot exercise the path (mock shape, untestable trigger, real-time wait) | Keep the scenario; prefix `Harness note: <limitation>`; keep it out of gating tiers if it hard-fails every run |
| Genuine non-determinism | Same system flips across runs | Confirm with repeated runs, de-tier and note it; delete last |

Never weaken a case so a known-bad output would pass: no deleting failing scenarios, no loosening until a wrong output passes, no quiet conversion to a lighter check. Classification that flips a case's meaning is stated in the open, never committed silently.

## A green you did not expect: reproduce, then reclassify

A case built from a real failure that comes back green usually means the case never set up the situation, not that the system improved.

- **Confirm the precondition fired.** For "when X happened, the agent did Y", check that X actually happened in the trace. For "did not call X with bad input", check that X was called at all; never-called and called-correctly both show green.
- **Find the turn, not the topic.** Go back to the raw trace, find the exact failing call, and read what the agent said right before it; that sentence names the real precondition (a state, not a subject).
- Three moves, in order: rebuild the case on the real precondition; move the assertion to the first attempt (a self-corrected mistake is still a finding: wasted round-trips and guessed schemas); keep whatever real defect the attempt caught even if it is not the one you targeted, and say so in the description.
- Stop after about three attempts when a mechanism is unreachable in this harness; write the negative result into the case description and ask whether the defect belongs in a ticket instead of an eval.

## Time-sensitive goldens

Cases about the live world (prices, "latest" products, current events) go stale. Keep the original dataset untouched and record fixes in a separate patch file keyed by case id: each patch carries `reason`, the exact `prev` text and the `new` text, and removals are a separate list with a reason. The patcher applies a change only when `prev` matches the case byte for byte and warns about every patch that did not apply (an unused patch is a signal, not noise). Preserve the relative meaning when updating (an item that was two years old stays two years old). Give the system under test today's date in its prompt, and add the date to the manifest. Support a rerun of only the failed cases (pass@N) without re-running passes.

## Honesty labels and privacy

- `HISTORY-IMPLIED`: backed by a real trace or user correction; cite it. `SPEC-DERIVED`: inferred from the specification only.
- If history is thin, put a grounding warning at the top of the eval ("only N windows found, none on the core path") instead of padding with invented evidence.
- Mined cases are rewritten onto placeholders before they are staged; a history-grounded case keeps its shape and failure mode, never its real entities.
- An eval synthesized from history is staged for human approval; it never auto-merges into the system it evaluates.

## Fail-improve taxonomy

Classify each mined or fixed failure by its cheapest durable fix:

| Class | Signal | Durable fix |
|---|---|---|
| Deterministic-codifiable | The model keeps handling the same input shape (dates, parsing, slugs, regex-able patterns) | Replace with code plus a permanent test; the model was the training-data generator for that code |
| Prompt-fixable | Correction targets tone, format, or an omission the prompt could state | A case plus a prompt change, gated by the harness |
| Spec gap | Users consistently ask for something never promised | An observation for the human owner, not a case |
| Routing miss | The wrong skill, tool or path fired, or none did | A routing or trigger test case, not a behaviour case |

Direction of travel: every fixed failure becomes a permanent test, the deterministic share rises, the model-fallback share falls. Never drop a mined failure silently.

## The improvement loop

**Weekly flywheel:** read fresh traces; turn every new failure into a case; fix the largest bucket; re-run; update the baseline only through review.

**Hill-climbing against an eval** (prompt or configuration tuning):

1. A runnable eval must exist; otherwise build it first.
2. Write down what may change (prompt sections, tool descriptions, parameters) and what is off-limits (the eval, graders, test split).
3. Set a budget and a stopping condition from the measured cost per run; get the plan approved.
4. Split items into train, validation and test. Iterate on train, select on validation, report test every round as the headline; never tune on test.
5. Loop: read failures, propose one change, apply, run, record. Keep state on disk (each version, its scores, its diff) so the loop survives interruption and can be audited.
6. Stop at the budget or the stopping condition; report the trajectory, not only the best point.
