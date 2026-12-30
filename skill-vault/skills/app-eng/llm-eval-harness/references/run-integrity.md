# Run integrity: gates before the run, classes inside it, words after it

A run that breaks one of these is not a result. They exist because a broken gauge looks exactly like a bad system: an unreachable judge, a leaked answer key or a disabled treatment all produce a confident number.

## 1. Gates before the first item

Run every gate before any question is sent; a failed gate stops the run with a distinct exit code (not a score).

| Gate | Check | If it fails |
|---|---|---|
| Judge preflight | one cheap call to each pinned judge model before the batch | exit before running; print the model name and the provider's own error. An unreachable judge otherwise swallows the transport error, marks every item not-attempted, and the run reports 0% that looks like "answered everything wrong" |
| Pin changes | the judge model, prompt hash and fixture hash match the manifest | a substituted judge is a warning written into the run's own output (and the report), because the score is no longer comparable with earlier or published ones |
| Answer-key isolation | the agent under test cannot read the directory that holds the answer key, reference answers or per-case scorers (check with an OS-level read boundary or by running from a checkout that omits it) | refuse the run; "development only" runs are labelled and never produce a comparable score. A shell wrapper that cannot prove the boundary should refuse, with an explicit override flag that prints a warning into the output |
| Treatment live | the new prompt, model or profile was actually exercised (see the main steps) | CANNOT-MEASURE |
| Lever really on | a profile or default that disables the mechanism under test (for example one that turns off compaction or caching) makes an A/B measure nothing | assert the setting in both arms before reading scores |
| Knobs that shrink the test | when you lower a context window or result cap to exercise a code path cheaply, confirm the path fires in both arms (count how often truncation or compaction happened) | if the counts differ the arms did not see comparable work, and nothing else compares |

## 2. Result classes inside the run

Separate these four, per item and in the totals. They are different failures with different owners.

| Class | Example | Counts in pass rate? |
|---|---|---|
| generation failure | provider error, timeout, crash of the system under test | no: error / CANNOT-MEASURE |
| output exhausted | finish reason `length` before an answer | no: incomplete, not low quality. Retry once with a larger output budget; do not shrink the budget silently, and count the output budget inside the context-fit estimate |
| judge failure | unparsable verdict, judge outage, judge context overflow | no: retry or route to a human; never coerce to fail |
| quality failure | a complete, scored answer that is wrong | yes |

Rules:

- A context rejection that will repeat (the request cannot fit) is not retried; retry only what can change.
- Degraded or skipped items stay visible in the report next to the average. Excluding them from the trusted mean is correct; hiding them is not. `check_gate.py` already treats errors above `max_error_rate` as CANNOT-MEASURE; report the error count and its classes beside the pass rate.
- Unscored answers are recorded as `null` (pending), never as wrong. A partial run reports its coverage; a headline over the easiest subset is not a headline (exit non-zero unless a partial result was requested knowingly).
- When a per-case rule decides the outcome deterministically (for example "did the system choose END"), compute it in code and exclude errored samples from the rate: an API failure must not masquerade as a behavior.
- Pin the judge identity into the run at start. Never edit saved evaluators or an existing run to switch judges; start a new run.

## 3. Words after the run

Use one of four outcomes when comparing two runs: `improved`, `regressed`, `unchanged`, `insufficient evidence`. A comparison is valid only when both runs used the same pinned fixture, variants list and judge identity; otherwise it is CANNOT-MEASURE. Report overall and per-bucket deltas, sample coverage and the error classes, and name the run and item ids that support the verdict. A single sample never establishes a run-wide failure cause.

When the delta replicates in one run but reverses at larger n (a common pattern with truncation, formatting and prompt-shape changes), retract the earlier claim in writing and keep the larger result; a significant-looking win at n=30 that flips sign at n=100 was noise. Prefer paired tests on the same items.
