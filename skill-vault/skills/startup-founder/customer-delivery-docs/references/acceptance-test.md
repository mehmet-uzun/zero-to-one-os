# Acceptance test protocol

## Table

| No | Requirement (contract or proposal clause) | Method | Conditions and data | Pass criterion | Result | Evidence |
|---|---|---|---|---|---|---|

- One row per agreed requirement. A requirement that cannot be tested gets inspection, demonstration or document review as its method, not an invented measurement.
- `Result` and `Evidence` are filled during the run only. Label them so in the plan.
- Fix order, duration, location, participants and the exact versions under test.
- Entry conditions: what must be ready before day one (access, data, network, power, people) and who provides it. A test that cannot start for a customer-side reason has an agreed consequence.

## AI models

Agree these before anyone sees a result:

1. Test set: origin, who holds it, that it was not used in training, count per class and per condition (light, angle, site).
2. Labels: who labels, how disagreements are settled.
3. Metric and formula, per class or averaged, and the decision threshold of the model.
4. Unit of counting: per image, object, event or day.
5. Excluded conditions, written as conditions and not as "bad images".
6. What happens to cases the labelers cannot agree on.

### Is the sample large enough?

For a proportion p measured on n independent cases the 95 percent interval is roughly p plus or minus 1.96 x sqrt(p(1-p)/n). At p = 0.90: n = 100 gives about 0.06, n = 400 about 0.03, n = 1000 about 0.02. Near 0 or 1, or below about 100 cases, use a Wilson interval instead. Frames from one video are not independent; count events or scenes.

A result just above the target on a small set may be luck, and one just below may be bad luck. Show the interval to the project owner, and agree in advance whether the point value or the lower bound must pass.

## Failure and closing

- Severity: blocks use, limits use, cosmetic. Only agreed severities block acceptance.
- Fix period, retest scope (failed rows plus what the fix can affect), number of rounds.
- Conditional acceptance: the open list with owners and dates is part of the signed record.
- Partial acceptance: which parts can be taken into use, and what that starts (warranty, payment).
- Sign-off block: names, roles, date, versions, list of attachments.
