# Walkthrough format and report template

## Cognitive walkthrough, per task

```
TASK: <task from the brief>
USER: <primary user for this task>

Step 1: <user action>
  Try the right effect?        yes/no/unsure, why
  Correct action noticeable?   yes/no/unsure, why
  Action matches expectation?  yes/no/unsure, why
  Progress feedback seen?      yes/no/unsure, why
  Evidence: observed | inferred
  Finding: <only if any answer is no or unsure; heuristic, severity>

Step 2: ...
```

Count steps, taps and screens per task; a task that technically works but needs many steps is a friction finding.

## Report template

```markdown
# Usability evaluation: <name>
Build reviewed: <what, version, how accessed>
Method: Nielsen heuristics + cognitive walkthrough. Expert evaluation, not user validation.

## Summary
2-3 sentences: overall usability, who gets stuck, the biggest gap.

## Heuristic table
| # | Heuristic | Verdict (pass/warn/fail/N/A) | Key finding |

## Walkthrough results
Per task: steps, pass or fail per step, step and tap count.

## Findings by severity
### Critical / Major / Minor
- [H#] <finding> | where | evidence: observed or inferred | why it matters | fix

## What works well

## Not verified
Interaction not exercised, flows behind login, devices not tried, anything only real users can confirm.

## Recommendation
Proceed / Revise / Rethink, with the reason.
```

## Handoff note to the implementer

Lead with the worst problem and a severity read, name the exact fix: "Delete has no undo or confirmation (H3, Critical): add an undo toast or a confirm step. Filter state resets on reload (H6, Major): persist it in the URL."

Design-level problems (navigation model, information architecture) are not code fixes: say so and send them to the design owner.

## Follow-up with real participants

When the stakes justify it: 3 to 5 task scenarios with a realistic trigger and a success condition that does not tell the user how; 5 to 8 participants including at least a screen reader user, a person over 60, a non-native speaker of the interface language and a low-confidence user; think-aloud moderated for new flows, unmoderated for simple tasks. Never help during a task. Classify per task: completed easily, with difficulty, failed, completed wrong. Critical: blocks 2 or more participants.
