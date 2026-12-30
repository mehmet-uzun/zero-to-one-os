# Finishing pass (mode `fix`, UI already works)

A separate polish round on a working interface. It keeps the product's identity (theme, colour roles, main layout, familiar actions) and fixes concrete usability problems. It is not a redesign; new explicit user requirements outrank everything here.

## 1. Entry and stop

- Run it once the core flow works. If core function is blocked, record the blocker first; polish must not hide it.
- A pass already completed on the same interface version is not repeated. Later large changes need a review of the affected screens only.
- If nothing worth improving remains, record that judgment (and the evidence) instead of forcing a diff. A large diff, a new accent colour or a higher subjective score is not proof of improvement.

## 2. Look before touching

1. Run the product and inspect the main flow with realistic content on desktop and phone widths.
2. Save before captures with the exact inputs, business state and device sizes used later for the after set.
3. Write what to keep, what to fix and why (in the report, not in the interface).

## 3. Priorities

| Area | What to check |
|---|---|
| Task and layout | main action, content and result easy to find; related input, feedback and result close together; drop repeated headings and empty space that push the work down; avoid mechanical stacks of cards, pills and decorative icons |
| Consistency | heights, spacing, borders, radii, type sizes, icons across buttons, inputs, lists, tables, dialogs; one name and one feedback pattern per action; primary, secondary and destructive distinct; reuse product components with focus, selected, disabled, loading, success and error states; no mix of browser defaults and custom controls |
| Type and colour | clear heading, body, label and support levels; line height, weight and wrapping for long content and non-Latin scripts; keep this product's colour relationships, fix contrast, saturation and status colours; do not standardise on a fixed template palette |
| Interaction and responsive | the real result of each touched action (clear state, safe repeated clicks, save and reload, import and export data); dead buttons and broken links; on phones content order, reachability, long headings, keyboard and overflow; on desktop content width and density |

## 4. Prune copy that does not help the task

Judge each passage by whether it helps the user decide, enter data, understand a result or recover. Remove repeated intros, restatements of the obvious, implementation commentary, design self-description, decorative micro-headings and grey small print that only explains the obvious. Do not move the clutter into another disclosure.

Keep: format examples, units, input limits, next steps in empty states, specific errors, result meanings. Privacy, consent, irreversible consequences and real limits stay readable before the affected decision. Never clean a capture by deleting needed labels, shrinking type or contrast, or hiding failures; fix the page, then capture it.

## 5. Accept

- Compare before and after at the same device sizes with the same inputs and state; cover the main flow and the risky states (empty, error, long content, save and recovery, exports).
- Check: main action and result easier to find, components more consistent, copy shorter without losing meaning, both widths readable and operable, existing function and character intact.
- Keep changes with a concrete benefit; revert parts that make the task harder or the UI visibly worse. Scale checks to the change and stop broadening once the relevant ones pass.
- Do not edit pixels or fabricate data. Report plans as plans, not results; state any browser check not performed.
