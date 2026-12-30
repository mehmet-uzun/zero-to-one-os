# Task design for browser work

Write this before the first navigation. A browser task that is a vague paragraph drifts; a task that is a short list of checked steps does not.

## Checklist

1. **Split into single steps.** One clear action per step. A big goal becomes a list of small ones.
2. **Full parameters in every step.** Dates, names, quantities, a price ceiling, the exact label of the button to press. Nothing left for the page to decide.
3. **Mandatory stop point.** Name the page or state where you stop and hand back ("stop when the payment page opens", "stop after the draft is saved").
4. **Extraction is its own step, with a schema.** Ask for structured data after the action, not during it. Include booleans explicitly (`in_stock: true|false`) so "not found" is distinguishable from "false".
5. **Authorized mutations are listed.** Everything not on the list is read-only. Non-local targets need the one-time confirmation described in the main skill.
6. **Sensitive values stay out of the prompt and the log.** Do not write passwords, card numbers or tokens into task text. Remember that anything typed or shown can end up in a screenshot. The user enters such values.
7. **Hand-off steps are explicit.** Sign-in, CAPTCHA, MFA and payment belong to the user. Write them into the plan as "user does X, then say done".
8. **Verification per step.** After each step, name the observation that proves it worked (new URL, heading text, toast, row count).
9. **Evidence plan.** Which states need a screenshot, whether console and network output matter, and which viewport.

## Template

```
Goal: <one sentence>
Target: <origin(s) allowed; local or not>
Steps:
  1. <action with exact values>  -> proof: <observation>
  2. ...
Stop at: <state>
Extract (schema): {"field": "type", ...}
Authorized mutations: <list or "none, read-only">
User hand-offs: <sign-in / CAPTCHA / MFA / payment>
Evidence: <screenshots, console, network, viewport>
```

## Example (generic)

```
Goal: confirm the pricing page of the staging site lists three plans.
Target: https://staging.example.test (local-style .test host)
Steps:
  1. Open /pricing and wait for the heading "Pricing" -> proof: title and URL match
  2. Read the plan cards -> proof: three card headings captured
Stop at: after step 2
Extract (schema): {"plans": [{"name": "string", "price": "string"}], "banner_present": "boolean"}
Authorized mutations: none
Evidence: full-page screenshot at 1366x768, console warnings and errors
```
