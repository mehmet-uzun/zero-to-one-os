# Mode: launch

Plan and prepare a new campaign or cross-channel test so that it can spend only after a gate.

## Gate (no spend plan until all are known)
- Primary conversion and how it is verified.
- Target CPA or ROAS, or customer economics (margin, payback).
- Daily and monthly cap, in a stated currency.
- Destination URL, geography, approved offer and claims (with the claim source).
- The person who can approve spend.
Diagnose tracking before optimizing toward it. If the user insists on splitting a small budget over several channels, explain the underpowered-test tradeoff and set a review date.

## Status vocabulary
`draft` needs a decision or evidence; `ready_for_review` specified enough to approve; `approved_to_publish` exact scope approved, capability still to verify; `published` read back from a verified platform surface. A brief or generated asset is never "published".

## Preflight brief (mark `ready_for_review`)
| Field | Content |
|---|---|
| Objective and measurement | conversion, source of truth, attribution window, baseline, target, review date |
| Channel and structure | platform, structure, audience or query intent, exclusions |
| Budget | currency, daily cap, implied monthly maximum, allocation, pacing guardrail |
| Message chain | audience motivation, approved claim source, concept, CTA, matching landing URL |
| Experiment | single primary variable, success metric, guardrail, minimum window, stop condition |
| Readiness | tracking, policy and rights, creative, access, dependencies: complete or blocked |

## Universal pre-launch checklist
Conversion tracking tested with a real conversion; landing page loads fast (under 3 seconds) and works on mobile; campaign parameters survive to the analytics source; budget and targeting match the brief; policy and rights cleared; naming convention applied.

## Execute only on verified surfaces
Create everything paused or disabled. Read it back. Enable only after a separate explicit approval for that exact object. Where the connected surface cannot create an object, give an operator-ready brief for the platform interface. Never invent tool names, access or a published campaign.
