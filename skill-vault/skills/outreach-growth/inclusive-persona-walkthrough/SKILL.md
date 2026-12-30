---
name: inclusive-persona-walkthrough
description: "Build 4-6 inclusive personas across the ability spectrum and walk key tasks as each, with barrier matrix and hypothesis-labelled findings. TR: kapsayıcı persona, persona yürüyüşü, erişilebilirlik senaryosu, farklı yetenek ve durumlarla test"
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Inclusive persona walkthrough

Map who the interface must serve across permanent, temporary and situational conditions, then walk each key task as each persona (input method, what they see, what they think, outcome). It catches contextual barriers that rule-based audits miss, such as "the continue button cannot be found at 200% zoom". Everything it produces is a hypothesis from simulation, not user evidence.

## When to use

- Defining who a design serves before building, so the ability spectrum is designed in rather than retrofitted.
- After a fix round, to check that fixes work for specific people and nothing new broke, before sign-off.
- A critique says "unclear whether persona X can complete task Y": walk it to find out.
- Stakeholders say "our users are everyone" and the target people need to become concrete.

## When not to use

- Rule-by-rule WCAG conformance, contrast measurement, ARIA audit: `wcag-a11y-auditor`.
- Heuristic review and task-level cognitive walkthrough for a generic user: `usability-heuristic-evaluator`.
- Personas or JTBD synthesized from real interviews, tickets and surveys: `user-research`. Use its evidence in place of the simulated personas whenever it exists.
- Recruiting and moderating real participants: `user-research`; the outline in [references/personas-and-scenarios.md](references/personas-and-scenarios.md) is only a starting plan.
- Rewriting interface text: `ux-microcopy-plain-language`.

## Steps

1. **Gather context.** The build (running UI, prototype or screenshots), 3 to 7 key tasks with success conditions, and any real research on users. Test what was built, not the spec.
2. **Map the spectrum** relevant to this product: permanent (vision, hearing, motor, cognitive, speech), temporary (broken arm, concussion, medication) and situational (bright sun, noise, one hand busy, driving, distress, unfamiliar language, slow connection). Checklist in [references/personas-and-scenarios.md](references/personas-and-scenarios.md).
3. **Pick 4 to 6 personas:** 2 to 3 primary users, 1 to 2 edge-case users whose needs expose weaknesses, 1 stress-case user under difficult circumstances. Describe behaviour, ability, technology and environment, not demographics. Use role-based labels (for example "keyboard-only power user"), not invented first names that read as real people.
4. **Write a scenario per task and persona:** a natural trigger, the task, the persona with assistive technology and settings (zoom level, screen reader, keyboard only, switch, device, connection), and the success condition. Include an assisted path and a stress path where relevant.
5. **Walk each scenario step by step**, in character, on the persona's own setup (for example a phone viewport at 200% zoom). Per step record: input method; what the interface presents at their settings (for a screen reader, what would be announced); what they likely think or feel; result (succeeds / succeeds with difficulty / fails / unclear); who else is affected. Walk error paths and recovery cost, and note friction even when the task succeeds (8 taps and 3 scrolls is a finding).
6. **Cross-persona analysis.** Build the barrier matrix (task by persona). Separate universal barriers (2 or more personas, likely a design problem), persona-specific barriers (a targeted fix or alternative path), friction hotspots and emotional patterns. Look for intersections: a sighted user in sunlight and a low-vision user share needs; a parent holding a child and a person with limited hand mobility share motor constraints.
7. **Report** with the template in [references/personas-and-scenarios.md](references/personas-and-scenarios.md): every finding names the persona, the step, why it matters from their view, a fix and severity (Critical: cannot complete; Major: completes with significant difficulty; Minor: rougher than it should be).
8. **Feed forward.** Fix list to the implementer; then re-walk only the failed steps. Hand the open questions to real-user testing.

## Verification

- Every persona has a context, ability or condition, technology, goal and environment, and at least one is an edge case and one a stress case.
- Every key task has a result per persona; fails and unclear results have a step and a reason.
- Each interaction claim is labelled observed (exercised in a browser or device) or inferred (read from code or a static capture); keyboard, screen reader and touch findings are never claimed from screenshots alone.
- The report states that it is a simulation (hypothesis) and lists what only real users can confirm.
- Critical and Major findings have a fix or an escalation; deferred Minor findings are recorded with the affected persona.

## Pitfalls

- Treating simulation output as evidence of real user behaviour. Label it hypothesis and plan real testing for high-stakes flows.
- Cardboard personas: demographics only, no ability, device or environment. Ask "who is missing" and "which persona makes us uncomfortable".
- Personas without any disability or situational limit, or edge cases added last instead of first.
- Evaluating the sighted visual experience for a screen reader persona; evaluate the announced order and names.
- Reusing example persona names or stories from other projects; derive personas from this product's users and research.
- Passing on a high WCAG score while a persona is blocked: an open persona-blocking finding outranks a clean automated scan.

## References

- [references/personas-and-scenarios.md](references/personas-and-scenarios.md): spectrum checklist, persona template, scenario and step formats, barrier matrix, report template, real-participant outline.
