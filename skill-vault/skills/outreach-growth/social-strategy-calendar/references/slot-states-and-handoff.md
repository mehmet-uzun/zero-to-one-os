# Slot states, promo rotation and hand-off

## States (calendar_gen.py advance)
draft -> in_review -> approved -> handed_off | published. Allowed back-steps: in_review -> draft, approved -> in_review.
- Never claim "scheduled" or "queued". A platform without a connector ends at `handed_off`: the approved copy, assets and timing go to the user's own scheduler.
- `published` needs a reference read back from the platform (post id or URL). On a platform without a connector it is recorded only after `handed_off`.
- Nothing is published from `draft` or `in_review`. Done for each step: the slot has a disposition and an owner.

## Promo rotation
- Count days since the last promo of each promoted item (`audit-promo`); more than 21 days is overdue (parameter).
- No promo on consecutive calendar days; spread across the week; balance across platforms.
- Keep promo at or under about 20 percent of slots (parameter, folklore level) and balance value posts against promo posts.
- Never-promoted items rank first.

## Hand-off checklist
Objective, audience, verified claims, platform, date, voice, links (in first comment or reply), accessibility text, disclosures, approver.
