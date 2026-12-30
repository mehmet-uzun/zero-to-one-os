# Cognitive accessibility review

Run this track on every key screen or flow in scope, after the keyboard and screen reader checks. Barriers here do not throw errors: the person gives up. Most items map to COGA guidance rather than a single pass-or-fail criterion, so report them with the nearest WCAG criterion and label the confidence `assumed` or `needs user test` unless a measurement backs them.

## 1. Load per screen

| Load | Question | Evidence to record |
|---|---|---|
| Intrinsic (inherent to the task) | How many concepts must be held at once; how many decisions per screen; can the task shrink without losing function? | decision count, concept list |
| Extraneous (added by the design) | Is information scattered; must instructions be remembered; do similar things behave differently in different places? | inconsistencies with location |
| Germane (learning the system) | Can a mental model form from the structure; does the same pattern teach the next screen; does exploration get punished? | pattern reuse, irreversible actions |

Report extraneous load as findings; intrinsic load only when it can be split or deferred (progressive disclosure, chunking).

## 2. Checks

| Area | Check | Nearest criterion |
|---|---|---|
| Memory | Information needed in step 5 that was entered in step 2 is displayed, not recalled; summary of earlier inputs on long flows; no re-entry | 3.3.7 Redundant Entry |
| Defaults and chunking | Sensible pre-selection, the safe choice is the easy one; forms in groups of about 3 to 5 related fields; long content in scannable sections | 1.3.1, 2.4.6 |
| Wayfinding | The user can tell where they are (page title, breadcrumb, highlighted navigation), where they can go (visible navigation, clear calls to action) and where they have been (visited states, progress, history) | 2.4.2, 2.4.4, 2.4.8, 3.2.3 |
| Multi-step flows | Progress shown (step 3 of 5), back without data loss, saved progress or resume later | 3.2.3, 3.3.4 |
| Focus and attention | One primary action per screen; hierarchy guides the eye; no interruptions from auto-updating content, pop-ups or notifications that break concentration; after an interruption the interface helps resume | 2.2.2, 3.2.1, 3.2.2 |
| Time pressure | No unnecessary timeouts; a necessary timeout warns before expiry and can be extended | 2.2.1 Timing Adjustable |
| Error recovery | Every action reversible or confirmed (destructive ones always); input preserved after a failed submit; formatting forgiven (phone numbers, dates in several forms); next step after an error is obvious | 3.3.1, 3.3.3, 3.3.4 |
| Language | Plain words, short sentences, active voice, no jargon without an explanation; link text makes sense out of context; headings describe their section | 3.1.5 (AAA), 2.4.4, 2.4.6 |
| Help | Contextual help sits next to complex interactions and in a consistent place | 3.2.6 Consistent Help |
| Authentication | No memory or transcription test without an alternative; paste and password managers allowed | 3.3.8 |

## 3. Adaptation signals (keep layouts usable when the person changes the environment)

- `prefers-reduced-motion`, `prefers-contrast`, `prefers-color-scheme` and `prefers-reduced-transparency` are honoured without an opt-in and are never overridden without a user action; nobody is asked to justify a preference.
- Text uses relative units and survives 200 % zoom and text-spacing overrides (1.4.4, 1.4.12) without clipping.
- Dark mode is a separate design pass (no pure black on pure white inversions, semantic colours re-checked for contrast), not an inversion.
- Where density controls exist, the choice persists and every density keeps target size, contrast and readability.
- Autoplaying media has an immediate pause or stop and respects reduced motion.

## 4. Record (one block per screen or flow, goes into the report)

```
Screen: <name>
Decisions required: <n, how complex>
Memory demands: <what must be remembered vs displayed>
Wayfinding cues: <how the user knows where they are>
Recovery paths: <how mistakes are corrected>
Simplification opportunities: <what can be removed or deferred>
```

## 5. Reporting rules

- One finding per root cause; cite the nearest WCAG criterion, or `COGA` when none fits, and say so.
- Findings that need user research or copy decisions are `needs-human`.
- Do not claim a PASS for a cognitive item you only inferred from markup; use NOT TESTED or `assumed`.
