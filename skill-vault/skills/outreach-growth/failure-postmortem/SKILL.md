---
name: failure-postmortem
description: "Blameless, evidence-based review after a real-world project, launch, decision, goal or process fails: 5 Whys, root vs contributing cause, missed signals, owned changes. Not agent sessions or live incidents. TR: postmortem, ne yanlış gitti."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Failure Postmortem

Run a blameless, evidence-based analysis of a real-world failure (missed target, flopped launch, bad hire, abandoned project, failed decision) and end with owned, dated, verifiable changes.

## When to use

- A project, launch, quarter, decision, goal or process did not deliver and the user wants to know why.
- The user asks "what went wrong", for a blameless review, a 5 Whys, or a root cause of a business or personal failure.
- Several abandoned projects exist and the user wants the recurring pattern (see multi-event mode).

## When not to use

- Reviewing an AI agent session or transcript: use the agent-session-retro skill.
- A live incident or outage still in progress: stabilize first with an incident or runbook method, write the postmortem afterwards.
- Debugging a code defect: use a debugging method.
- Capturing a small lesson from a finished task: use the lesson-capture skill (feed it from step 8 below).

## Principles

A postmortem fails in two ways. The blame session scapegoats a person and the real causes go unexamined. The whitewash ends in "we learned a lot" and a dozen vague action items. The goal is to find the conditions that made the outcome predictable, not who erred. "The salesperson did not qualify the deal" is blame; "qualification criteria were never updated after the market shifted and nobody owned them" is understanding.

Write only what evidence supports. Anything reconstructed from conversation or documents rather than read from a record is prefixed `inference:`.

## Steps

1. **Gather evidence.** Ask for or read the artifacts: plan, targets, dashboards, messages, commit history, meeting notes, numbers. Note what is missing. Keep three fields separate for every key moment: who detected, who proposed, who decided. Do not merge them.
2. **Define the event precisely.** Expected outcome, actual outcome, when the gap was first visible, quantified impact. "Missed Q3" is too vague; "closed 420 against a target of 680, a 260 gap from three slipped deals and one loss" is usable.
3. **Build a timeline.** Dated lines of what happened or was visible. Mark each line as evidence or `inference:`.
4. **Run the 5 Whys properly.** Each answer must be a condition in your own system (criteria, ownership, process, resourcing, decision), not an external fact you cannot change. If a chain ends in "that is just how it works", you stopped too early. Test: could a specific, concrete change prevent recurrence? If not, keep digging. Good and bad chains are in [references/five-whys-examples.md](references/five-whys-examples.md).
5. **Separate root cause from contributing factors.** Root cause: the fundamental condition that made the outcome probable; fixing it ends this class of problem. Contributing factor: made it worse, but fixing it alone yields a differently shaped identical failure. State one root cause sentence, then list factors with how each contributed.
6. **Find the missed signals.** At what point was the outcome predictable, what was visible, who saw it, what happened when raised, why it was not acted on. Typical patterns: raised and dismissed, nobody felt safe raising it, no clear owner, data existed but nobody watched it, optimism overrode negative signals.
7. **Split in control vs out of control.** Out of control: build resilience (what would make the next such event cheaper). In control: name what changes. "Out of our control" is also the classic way to dodge accountability, so test it.
8. **Name the pattern, then build the change register.**
   - Title each root cause by the pattern, not the event, and write a recognition signal plus one sentence: "Next time I see X, I will do Y." If an earlier analysis has the same root cause, add this event as an example to it instead of writing a new entry.
   - Evidence quality pass: a "success" claim backed only by a summary and no artifact is itself a finding. Mark acceptance criteria that could not be falsified so the next plan fixes them.
   - Register rows: action, owner, due date, how it will be verified. Give each an ID (AI-01...). Vague rows ("improve communication") are rejected.
9. **Set a verification date.** A separate date on which someone checks that the changes happened and worked. Without it the postmortem is theater.
10. **Feed the lesson queue.** Hand each action and each pattern sentence to the lesson-capture skill as a lesson candidate. Do not write rules directly.

## Output format

```
EVENT: <name, date>
EXPECTED / ACTUAL / IMPACT: <quantified>

TIMELINE
<date>: <what happened or was visible> [evidence | inference:]

5 WHYS
1. Why <symptom>? Because <...>
...
5. Why <...>? Because <ROOT CAUSE>

ROOT CAUSE: <one sentence>
PATTERN: <pattern title> | Signal: <observable> | Next time I see X, I will Y.

CONTRIBUTING FACTORS
- <factor>: <how it contributed>

SIGNALS MISSED
- <signal, date>: <why not acted on>

IN CONTROL: <list>      OUT OF CONTROL: <list, with resilience step>

DETECTED BY / PROPOSED BY / DECIDED BY: <separate fields>

CHANGE REGISTER
| ID | Action | Owner | Due | Verification |

VERIFICATION DATE: <date>
```

## Multi-event mode (optional)

For several dead or abandoned projects, classify each by evidence, then report the recurring personal pattern, not a list of eulogies. Classes, signals and what each means for reviving the project are in [references/death-classes.md](references/death-classes.md). Needs `git` only; read-only, never write inside the scanned repos. Ask where projects live instead of sweeping a home directory. When a new project is proposed, check for a similar abandoned one first and mention it once.

## Verification

- Event has numbers for expected, actual and impact.
- Every why-answer is a condition inside your control, and the root cause passes the "specific change prevents recurrence" test.
- Every register row has owner, date and a verification method; a verification date exists.
- No sentence assigns fault to a person; unsupported claims carry `inference:`.
- Pattern sentences were handed to lesson-capture.

## Pitfalls

- Stopping the 5 Whys at an external cause.
- Treating the loudest contributing factor as the root cause.
- Writing "lessons" that cannot change behavior (no signal, no "next time" sentence).
- Duplicating a pattern already recorded under another title.
- Over-correcting for something truly out of your control.
- Skipping the verification date.
