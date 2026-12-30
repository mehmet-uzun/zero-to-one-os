---
name: push-orchestration
description: "Push and in-app message orchestration: permission moment, trigger map, segments, frequency caps, quiet hours, in-app vs push vs email choice, measurement rows. Plans and templates only; a person turns flows live. Draft method."
metadata:
  source: "z2o-vault:appbuilder"
  runtime: "antigravity"
---

# Push orchestration

Design how push and in-app messages reach users without fatigue: when permission is asked, which behavior triggers which message, which segment gets it, how often at most, and how each flow is measured. The output is a plan and message templates inside the lifecycle file; a person configures and activates the flows in the messaging tool from an approved package.

## When to use

Maturity: draft; not yet validated by an acceptance run.

- F6.7 (support): lifecycle infrastructure; add the push permission moment, frequency caps, segment table and quiet hours to `F6/lifecycle.md`.
- F8.5 (support): lifecycle flows; add the trigger map and message templates to `F8/lifecycle-akislari.md`.

## When not to use

- Email sequence copy and deliverability: the `lifecycle_messaging` slot (email side) and the deliverability checklist in F6.
- Retention mechanic design itself (streaks, seasons, loops): the `retention-mechanics` method in F4.
- Sending or scheduling any message: never from this method; a G1 package and a person.

## Inputs

- `F4/retention-mekanikleri.md` (trigger events), `F5/event-semasi.md` (event names), `F2/anayasa.md` (voice and forbidden claims), `state.json` (`product.type`, `product.surfaces`, `markets`).
- Playbook: `{plugin_root}/docs/playbook/12-f6-lansman-hazirligi.md` section 12.5 (push permission), `{plugin_root}/docs/playbook/14-f8-buyume.md` section 14.4 (lifecycle rules and branch triggers).

## Steps

1. Channel per message type. Push for time-sensitive, behavior-triggered nudges; in-app for messages that only matter while the app is open (including the pre-permission explainer); email only for users with email consent and for content that must persist. Branch T has no push: email, error notices and changelog only.
2. Permission moment: after the aha screen, never on first launch; an in-app explainer screen before the system dialog. Target the platform median permission rate as the floor and calibrate in F9; record the moment as an event name from the event schema.
3. Trigger map table: `trigger event | condition | segment | channel | message template id | delay | cap group | success event`. Every trigger is a behavior event, not a clock time. Typical C rows: streak at risk, unfinished session, seven days inactive (winback), weekly goal progress. Typical B rows: activation not reached, trial ending, teammate not invited. Typical T rows: connection added without a successful tool call, repeated tool errors, usage limit near (plan information in your own channel, never inside a directory).
4. Segments: define each segment by event and property conditions with an estimated size; exclude users without consent, users in a support escalation and users who opted out of the category.
5. Frequency caps and quiet hours: one global cap per user per day and per week, a cap per cap group, local-time quiet hours, and a rule for which message wins when two fire together (higher priority, then the older trigger). Personalization grows engagement; frequency does not.
6. Templates: each template id has text per locale within the platform limit, a deep link target, an AI label note if generated, and passes the voice and claim checks before it enters any package.
7. Measurement rows: permission rate, direct open rate, opt-out rate, success event rate per trigger; they feed the F9 Monday table. Tool cost per MAU goes to the tooling bucket.
8. Hand-off: the plan and templates go into a G1 package; the person activates flows from the approved templates (F8.Y3) and the main session verifies read-only.

## Verification

- The trigger map table has every column filled and every trigger event exists in `F5/event-semasi.md`.
- Caps and quiet hours are written as numbers; no template exceeds its limit.
- No message is marked active by the agent; activation appears only as a recorded human step.

## Pitfalls

- Asking for push permission on first launch.
- Clock-based daily pushes instead of behavior triggers.
- Counting users who denied permission as reachable; some tools still bill them per MAU, so budget for them.
- Upgrade promotion inside an agent directory surface (forbidden by directory policies).
