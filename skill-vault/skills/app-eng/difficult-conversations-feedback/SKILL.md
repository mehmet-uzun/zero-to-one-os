---
name: difficult-conversations-feedback
description: "Prepare for and run a difficult work conversation; give or receive feedback with SBI: performance talk, team conflict, upward feedback, raise request, defensive pushback, 1:1. Zor konuşma, geri bildirim verme ve alma, çatışma, zam talebi, birebir görüşme."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Difficult conversations and feedback

Help the user prepare, hold and follow up a difficult work conversation with the Preparation-Delivery-Follow-up model and Situation-Behavior-Impact (SBI) feedback, so that both sides feel heard, specific actions are agreed and nobody is blindsided later.

## When to use

- Giving feedback, positive or constructive, to a direct report, a peer or a manager (upward feedback).
- A performance conversation: missed deadlines, quality problems, lateness, low engagement.
- Conflict: with a colleague, or mediating between two team members.
- Sensitive topics: asking for a raise or promotion, workload boundaries, a personal matter affecting work, delivering difficult news.
- Expecting or handling defensive reactions: denial, deflection, counter-attack, shutting down, tears.
- Receiving hard feedback and deciding how to respond.
- Planning a 1:1 that has to cover something uncomfortable, and the follow-up afterwards.

## When not to use

- Rehearsing with Claude playing the other side, or reviewing the tone of a written message before sending: `communication-coach`.
- Formal written documents: PIP, written warning, investigation intake or findings memo: `hr-operations-partner`.
- Designing the performance review system, calibration, pay bands or a raise budget: `people-strategy-planning`.
- Announcing a reorg, layoff or policy change to many people: `internal-comms`.
- Situations covered by the escalation criteria in step 1: involve a manager, HR or counsel before (or instead of) the conversation.

## Requirements

- No tools beyond reading files (Read, Glob, Grep); no network or paid service. Work interactively in the main session.

## Steps

1. **Classify and check escalation.** Identify the conversation type (performance, conflict, upward, sensitive request, difficult news, receiving), the user's role (giver, receiver, mediator) and the relationship (report, peer, manager). Escalate instead of, or before, a one-to-one conversation when:
   - safety is at risk;
   - legal issues are involved (harassment, discrimination, retaliation, fraud);
   - repeated conversations have not worked;
   - a power imbalance prevents resolution;
   - documentation is needed (formal performance or disciplinary process).
   For the formal paper trail, hand over to `hr-operations-partner`.

2. **Check emotions and timing.** Apply the rule before acting:

   | If you feel | Before acting |
   |---|---|
   | Angry | Wait 24 hours; write but don't send |
   | Hurt | Talk to a neutral person first |
   | Anxious | Practice the conversation |
   | Defensive | Identify your own contribution |

   Do not schedule the conversation while the user is too upset to stay curious. Techniques: [references/duygu-duzenleme.md](references/duygu-duzenleme.md) (load only when needed).

3. **Prepare.** With the user, fill the quick prep (or the full prep for high stakes) from [references/hazirlik-formu.md](references/hazirlik-formu.md):
   - **The issue:** specific facts only (the video-camera test); a pattern or a one-off?
   - **Separate impact from intent:** what happened (behavior), what I felt (my response), what I assume (their intent, often wrong). Talk about behavior and impact, not assumed motives.
   - **Their perspective:** how they might see it, their constraints and pressures, what they care about that can be acknowledged.
   - **My contribution:** what the user did or did not do.
   - **Goal:** primary outcome, minimum acceptable result, what the user is willing to compromise on. Goal types: behavior change, mutual understanding, expectation setting, joint problem solving. State the stakes as if-then: "If this continues, then [consequence for the work]."

4. **Build the message.** Write one or two SBI statements and the opening.

   | Component | What to say | Example |
   |---|---|---|
   | Situation | When and where | "In Tuesday's client review..." |
   | Behavior | Observable action, no interpretation | "...you answered two of the client's questions with 'that's not my area'..." |
   | Impact | Effect on the team, work or person | "...and the client asked our lead for a follow-up call to get the answers." |

   Opening = purpose + intent + invitation: "I'd like to talk about [topic]. My goal is to [understand / solve together]. I'd like to hear your side." Replace blame with facts:

   | Blaming | Factual |
   |---|---|
   | "You're always late." | "The meeting started at 9:00 and you joined at 9:15 on each of the last three days." |
   | "You don't care about quality." | "This report had 12 errors caught in review." |
   | "You're not committed." | "Your updates were brief in the last three meetings. Is something affecting your workload?" |

   More openings, SBI examples across functions and mistakes: [references/cevap-kaliplari.md](references/cevap-kaliplari.md).

5. **Plan the delivery.**
   1. Open neutrally, with facts and intent, in a private setting with enough time.
   2. Share the perspective: behavior not character, impact not intent, "I" statements not "you always".
   3. Invite dialogue: "How do you see it?", "What's been challenging?", "Does this match your understanding?", "What would help you succeed here?"
   4. Listen actively: clarifying questions, acknowledge their view, look for shared interests.
   5. Seek resolution: specific actions, owners, dates, a check-in.
   Anticipate the two most likely reactions and prepare a response for each (denial, deflection, counter-attack, shutting down, emotion, agreement without change) from [references/cevap-kaliplari.md](references/cevap-kaliplari.md).

6. **Type-specific moves.**
   - **Performance:** lead with specific examples, connect them to the stated expectation, focus on future improvement, offer support.
   - **Conflict between two people:** hear both separately first, find the shared goal, facilitate together on facts and trade-offs, agree on how disagreements will be decided, follow up.
   - **Sensitive topic:** private, neutral setting; allow processing time; direct but compassionate; respect confidentiality.
   - **Upward or pushback on scope and timeline:** bring data, offer trade-offs (scope, date, resources, accepted risk), ask what matters most, confirm in writing.
   - **Raise request:** accomplishments with numbers, named market sources, a specific ask, acceptable alternatives, and "what would I need to show, by when?" if the answer is not now.

7. **Close.** Summarize the agreement (who does what by when, next check-in). If there is no resolution, close without one and set a time to reconvene rather than forcing agreement.

8. **Follow up.** Within 24 hours send a short summary, then keep the check-in, recognize progress and address regression promptly. Template:
   ```markdown
   Hi [Name],

   Thanks for the conversation yesterday. I appreciated your openness.

   **What we agreed:**
   - [Action 1]: [owner], by [date]
   - [Action 2]: [owner], by [date]

   **Check-in:** let's reconnect on [date] to see how it's going.

   I'm here if you need support in the meantime.
   [Your name]
   ```

9. **When the user is receiving feedback.** During: listen fully without preparing a defense, ask for a specific example, paraphrase to confirm, acknowledge the impact even if the intent was different, thank them. After: reflect honestly on what is true, choose specific actions, tell them what you are changing, ask for ongoing feedback.

## Verification

Before the conversation (checklist the user can tick):
- [ ] The issue is specific and backed by concrete examples with dates.
- [ ] Each SBI has a specific situation, an observable behavior and a stated team or work impact; no "always" or "never".
- [ ] Goal, minimum acceptable result and compromise space are written down.
- [ ] Their perspective and the user's own contribution are considered.
- [ ] Escalation criteria were checked and the emotion rule respected.

During: opened with neutrality and intent; facts not blame; asked for their perspective; focused on solutions; agreed actions captured.

After: summary sent; check-in scheduled; progress recognized.

The conversation succeeded when both sides feel heard, specific actions are agreed, the relationship is preserved or better, the issue does not recur (or has a clear escalation path), and nobody is surprised later.

## Pitfalls

- **Scripting every word:** sounds robotic. Prepare themes and the opening only.
- **Building a case:** this is not a trial; aim for understanding, not winning.
- **Waiting too long:** issues compound; raise them promptly.
- **Opening with "You always...":** triggers defensiveness immediately.
- **Burying the lead:** over-softening hides the message; get to the point.
- **Leading questions:** "Don't you think..." is not a question.
- **No follow-up:** without a check-in nothing changes.
- **Holding a grudge:** once resolved, the relationship continues.
- **Over-documenting:** not every conversation needs a written record; formal performance or disciplinary matters do, and they go through `hr-operations-partner`.

## References

- [references/hazirlik-formu.md](references/hazirlik-formu.md): quick and full preparation worksheets, prompts by conversation type (performance, conflict, upward, compensation), perspective and stakes checks, preparation mistakes.
- [references/cevap-kaliplari.md](references/cevap-kaliplari.md): openings by tone and situation, phrases for key moments, responses to defensive reactions, reframing table, closings, scenario scripts and playbooks, SBI examples across functions, SBI mistakes and extensions, words to avoid.
- [references/duygu-duzenleme.md](references/duygu-duzenleme.md): optional; triggers and threatened needs, regulation before, during and after, the stop point, special situations, resilience practices.
