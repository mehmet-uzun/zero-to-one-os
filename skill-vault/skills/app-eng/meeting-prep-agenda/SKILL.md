---
name: meeting-prep-agenda
description: "Before scheduling a meeting: decide if it is needed or can go async, price attendee time, build a timeboxed agenda with a required outcome per item. Toplantı gerekli mi, toplantı maliyeti, gündem."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Meeting prep: cost gate, then timeboxed agenda

Decide whether a meeting should exist, then prepare it. Output is text the user sends; nothing is scheduled, invited or sent.

## When to use
- "Should this be a meeting?", "can this be async?", "what does this meeting cost?"
- Before sending any invite with 3 or more attendees.
- Building a timeboxed agenda for a meeting that has a decision to make.
- A recurring meeting that may have outlived its decision.

## When not to use
- After the meeting, with a transcript or notes: use `meeting-minutes`.
- Analysing your own speaking habits: use `meeting-behavior-analyst`.
- Team ceremonies (standup, sprint review) with a fixed cadence.
- The decision can be taken without a meeting at all: write a 1-3-1 decision brief (one problem, three options, one recommendation) instead.

## Requirements
`python3` (standard library only). No network, no paid service. Calendar actions, if any, go through the user's own calendar connector and only after approval.

## Steps
1. **Clarify.** If the decision to be made is unstated, ask exactly one question about it. The gate cannot run honestly without it.
2. **Gate.** Price and check the meeting (exit code is the verdict):
   ```bash
   python3 scripts/meeting_cost_calculator.py --attendees 6 --minutes 60 --avg-rate 90 \
     --currency EUR --include-refocus --has-decision --has-agenda --has-owner
   ```
   - `ASYNC` (exit 2): no decision to make. Stop; draft a short written update or message instead and name the money saved.
   - `NOT-READY` (exit 3): a decision exists but the agenda and/or owner is missing; the gap is named. Get it, re-run the gate.
   - `MEET` (exit 0): prints total cost and cost per minute. `--include-refocus` adds a 23-minute refocus overhead per attendee (optional; state it when used). The rate is a parameter in any currency; ask the user if unknown instead of guessing.
3. **Agenda (MEET only).** One `--topic "title:desired outcome:minutes:owner"` per item:
   ```bash
   python3 scripts/agenda_builder.py --length 45 \
     --topic "Pricing model:Decide usage vs seat based:15:maria" \
     --topic "Launch risks:Discuss open blockers:15:sam"
   ```
   - An empty outcome is refused by name (exit 2): get the outcome, do not invent one.
   - Outcomes starting with decide, choose or approve sort first; discuss and inform follow.
   - Timeboxes plus the mandatory 5-minute closing "actions recap" must fit `--length`; overflow is refused with the exact excess (exit 3). Trim or split the named topic, move inform items to the pre-read, and re-run until exit 0.
4. **Hand over.** Give the agenda with its pre-read line (circulate a day ahead) and the cost line. Offer a draft invite text; do not send it.
5. Optional: `assets/meeting_gate_worksheet.md` is a fillable version of the gate for the user to fill in by hand.

## Verification
- The gate verdict and exit code were actually observed, not assumed.
- Agenda run ended with exit 0; every topic has an outcome and an owner; total = topics + 5 min recap and does not exceed the length.
- If the verdict was ASYNC, no agenda was built anyway.

## Pitfalls
- Skipping the gate because the user already wants the meeting. If they say "just book it", state the cost once, then comply; their calendar, their call.
- Inventing an owner, rate or outcome to get past a refusal. Hand the gap back to the user.
- Counting status updates as decisions. "Align", "sync" and "share an update" are not decisions.
- Padding the agenda to fill the slot. Finishing early is fine.
- Hard-coding a currency symbol: always pass `--currency`.
