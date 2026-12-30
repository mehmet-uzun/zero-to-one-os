# Prioritization

## Per-item scores

Each item carries three 1-5 scores plus an effort estimate (a template for filling gaps; scanner defaults are a lookup table, override them when you know the code):

- Ease: 1 = complex, 5 = trivial.
- Impact: effect on the codebase if fixed. 1 = minimal, 5 = critical.
- Risk of inaction: 1 = negligible, 5 = severe.

Summary table format for the report:

| ID | Item | Ease | Impact | Risk | Effort | Handle with |
|---|---|---|---|---|---|---|

## Frameworks

| Framework | Formula | Use when |
|---|---|---|
| Cost of delay | (impact + urgency + risk) / effort points | default; sprint level |
| WSJF | (value + time criticality + risk reduction) / job size; bands: > 10 now, 5-10 next quarter, 2-5 planned, < 2 backlog (20-point scales) | portfolio planning |
| RICE | reach x impact x confidence / effort | many teams or users share the code |
| Risk-impact matrix | likelihood x severity; critical = high both; accept = low both and document the decision | regulated or risk-averse settings |

Urgency in the scripts comes from the hotspot rank. The impact factor (impact / 3) in the script stops trivial quick wins from outranking high-impact items.

## Hotspot score

`changes in last 90 days x (1 + share of fix commits) x max cyclomatic / coverage fraction`

- Without coverage data, drop the divisor and say so in the report.
- Without git history (shallow clone, no repository), skip hotspots; do not substitute guesses.
- Debt in code nobody touches is low priority however ugly it looks.

## Debt markers

Deliberate shortcuts are written as `debt: <what was simplified>. ceiling: <limit>. upgrade: <trigger to revisit>` in a comment. Harvest them with one grep:

`grep -rnE '(#|//|--) ?debt:' . --exclude-dir=node_modules --exclude-dir=.git`

One row per marker: `file:line, what, ceiling, upgrade`. A marker with no upgrade trigger is tagged `no-trigger` because it rots silently. End with the count of markers and how many lack a trigger. The scanner does this and stores it under `markers`.

## Sprint allocation

- Reserve about 20% of sprint capacity for debt; raise it temporarily (30-60%) when velocity has collapsed, drop to 10-15% when delivery is on track.
- Take items top-down from the ranked list; quick wins first inside the same score band.
- Add a "debt tax" to feature estimates that touch a hotspot.
- A debt budget helps: allowed monthly increase, mandatory reduction per quarter.

## Remediation plan template (per item or theme)

- Overview: what the debt is.
- Explanation: why it hurts and how the fix works.
- Requirements: prerequisites (tests, access, approvals).
- Implementation steps: ordered, each independently shippable.
- Testing: how to verify behavior is preserved and the debt is gone (rescan shows the count dropped).

## Refactoring strategies for large items

- Strangler: build the new path around the old and migrate a piece at a time (large systems, critical paths).
- Branch by abstraction: introduce an interface, put both implementations behind it, switch by configuration, delete the old one.
- Feature toggle: gradual rollout of the refactored path; remove the toggle after the switch.
- Parallel run: run old and new on the same input and compare outputs before switching (critical business logic).

## Prevention

- PR template section "debt impact": none, adds (link marker), pays down (link item).
- Gates in CI: complexity limit for changed functions, no new high-severity dependency finding, coverage floor for new code.
- Review rule: shortcuts must carry a `debt:` marker with a trigger.
