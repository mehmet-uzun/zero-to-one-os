# Motion audit

Default to flagging; approval is earned. A transition that runs but feels sluggish, lands from the wrong origin, fires too often or drops frames is a regression, not a pass. Never apply rules blindly: weight them by the project's context first.

## 1. Recon

- `CLAUDE.md`, `DESIGN.md` (Motion section) and `package.json`: project type (marketing site, productivity tool, mobile web app), motion libraries installed.
- Existing motion: `grep -rnE "motion\.|animate|transition|@keyframes|gsap|ScrollTrigger|startViewTransition|ViewTransition" src/` and note the durations, easings and patterns already in use.

### Motion-gap scan

Conditional UI changes with no transition at all often hurt more than poorly tuned animation:

```bash
# conditional renders: {condition && <Component />}
grep -rnE "&&\s*\(?\s*<" --include="*.tsx" --include="*.jsx" .
# ternary swaps: {condition ? <A /> : <B />}
grep -rnE "\?\s*\(?\s*<" --include="*.tsx" --include="*.jsx" .
# dynamic inline styles that may jump: style={{ height: open ? 200 : 0 }}
grep -rnE "style=\{\{[^}]*\?" --include="*.tsx" --include="*.jsx" .
```

For each hit: is it wrapped in a presence component, or does it change through a CSS transition? If neither, and the element is not static content, it is a motion gap. Typical gaps: dialogs appearing instantly, mode switches swapping controls, loading-to-content snapping, expandable sections jumping, toasts and error states popping in.

### State the inference and wait

```
Project type: <e.g. SaaS dashboard, desktop-first>
Existing motion: <e.g. declarative library, 300-500 ms springs, press scale on buttons>
Likely intent: <e.g. calm, fast operational tool>
Motion gaps: <n> (<where>)
Lens weighting: primary <lens> (why), secondary <lens> (why), selective <lens> (when)
```

For a full audit, wait for the user to confirm or adjust the weighting before continuing.

## 2. Checklist

**Philosophy**
- How often is this triggered? Frequent means less or none; keyboard-initiated means none.
- What is the purpose (orientation, feedback, continuity, state)? Decoration on frequent paths fails.
- Does it still feel right on the tenth trigger? Test repeatedly.
- Easing and duration appropriate for the weighted lens?

**Enter and exit**
- Enters combine opacity with a small translate (blur selectively); exits are shorter and subtler.
- Delayed sequences use `animation-fill-mode: backwards`; nothing flashes before its delay.
- Every presence change has an exit, not just an enter.

**Easing and timing**
- No default `ease` on deliberate motion, no `ease-in` on UI; custom curves or springs.
- Consistent values across related animations; durations by element size.
- Popovers and dropdowns grow from their trigger.

**State transitions**
- Icon swaps animate (opacity, scale, blur); loading-to-content transitions are smooth; hover transitions of 150-200 ms where hover is not high-frequency; press feedback present; nothing starts from `scale(0)`.

**Interaction patterns**
- Tooltips: first delayed, subsequent instant.
- Rapid re-trigger retargets smoothly (transitions or springs, not keyframes).
- Clip-path for reveals instead of width or height.
- Drag updates set `transform` directly; swipe dismissal uses velocity.

**Performance**
- Only compositor-friendly properties; targeted `will-change`; no purposeless continuous animation; no scroll listeners; infinite loops pause in hidden tabs.

**Accessibility**
- `prefers-reduced-motion` respected; no casual vestibular triggers; loops can be paused; functional motion has a non-motion alternative; hover motion gated to fine pointers.

## 3. Generated-motion patterns

What makes these patterns a tell is frequency and uniformity, not a single intentional use.

| Pattern | Flag when | Fix lens |
|---|---|---|
| Pulsing indicators: glowing dots, breathing CTAs, throbbing rings (`pulse`, `glow`, `breathe` keyframes, `animate-pulse` on dots, infinite opacity or shadow loops on status icons) | any instance, unless one brand element has a written rationale | Restraint |
| Blur on every entrance | 3 or more distinct components in one view share the same `blur()` enter, or blur on text entrances hurts first-paint reading | Polish, selective |
| Hover-scale on everything | 3 or more distinct components share the same `scale(1.0x)` hover with no discriminating context | Restraint for utility, Polish for product |
| Stagger on every list | 2 or more lists in one view stagger in (search results, settings, table rows) | Restraint for utility lists, Play for one delight moment |
| Bouncy springs on utility actions | any `bounce > 0` or overshoot curve on dropdowns, menus, toggles, dialogs, settings panels | Restraint |
| Uniform fade-in | 4 or more distinct components share identical opacity and translate enters, or `whileInView` on every block | Polish with hierarchy |
| Motion on static content | entrance animation on headings, paragraphs, navigation links whose only purpose is the entrance | Restraint |

**Escalate on sight:** `transition: all`; `scale(0)` or pure fades with no initial transform on elements that move; `ease-in` on UI; animation on a keyboard shortcut or command-palette toggle; UI duration over 300 ms without a reason; `transform-origin: center` on a trigger-anchored popover; keyframes on toasts or toggles; animated layout properties; main-thread shorthand props during busy page loads; a parent CSS variable driving a child transform every frame; missing reduced motion; ungated `:hover` motion; symmetric timing on press-and-release or hold interactions; everything appearing at once where a short stagger belongs.

## 4. Severity

| Severity | Examples |
|---|---|
| Critical | missing reduced-motion handling; layout properties animated; no exit (elements just disappear); motion gaps in primary UI; animation on keyboard or 100+/day actions |
| Important | exits as prominent as enters; default easing on deliberate motion; `scale(0)` starts; wrong `transform-origin`; missing blur only where the lens calls for it |
| Context-dependent | durations over 300 ms (Restraint flags them, Polish and Play may approve) |
| Opportunity | optical refinements, OKLCH gradients, springs instead of easing, press feedback, tooltip delay pattern |

## 5. Remedial hierarchy

Propose fixes in this order; prefer earlier moves:

1. **Delete** the animation (high-frequency, no purpose, keyboard-triggered).
2. **Reduce** it: shorter, smaller transform, fewer properties.
3. **Fix the easing:** `ease-in` to the out-family or a strong custom curve.
4. **Fix origin and physicality:** correct `transform-origin`, replace `scale(0)` with `scale(0.95)` plus opacity.
5. **Make it interruptible:** keyframes to transitions, or a spring for gestures.
6. **Move it to the GPU:** layout properties to `transform`/`opacity`, shorthand to a full transform string, WAAPI for programmatic CSS.
7. **Asymmetric timing:** slow the deliberate phase, snap the response.
8. **Polish:** blur to bridge cross-fades, stagger for groups, `@starting-style` for entry, springs for "alive" elements.
9. **Accessibility and cohesion:** reduced motion, hover gating, one motion language that matches the component's personality.

When unsure whether motion feels right, recommend a slow-motion review and a second look the next day rather than guessing; often the strongest move is to delete it.

## 6. Report format

Part 1, one findings table, one row per root cause, ordered by severity:

| Severity | Location | Before | After | Why |
|---|---|---|---|---|
| Critical | `src/Toast.tsx:42` | `@keyframes slideIn` on every toast | state-driven `transition: transform var(--dur-slow) var(--ease-out)` | keyframes restart on rapid adds; transitions retarget |
| Important | `src/Menu.css:12` | `transform-origin: center` | trigger anchor origin variable | menus grow from their trigger |
| Important | `src/Card.tsx:8` | `initial={{ scale: 0 }}` | `initial={{ scale: 0.95, opacity: 0 }}` | nothing appears from nothing |

Part 2, remaining notes grouped by impact (feel-breaking regressions, missed simplifications, performance, interruptibility and timing, origin and cohesion, accessibility), then per-lens notes: what works well, issues, opportunities, and one sentence "Through the <lens> lens: ...".

Close with **Block** or **Approve**:

- **Block:** any feel-breaking regression, animation on keyboard or high-frequency actions, `scale(0)` or `ease-in` on UI, a layout-property animation with an easy GPU fix, or missing reduced motion.
- **Approve:** none of the above, nothing obvious left to delete, durations and easing within bounds, interruptibility handled, reduced motion respected.

## HTML report

Optional, for stakeholders who need to see the recommended motion. Ask before writing into the project; the default is the inline report above.

- One self-contained `.html` file (all CSS inline, no external scripts or fonts), for example `motion-audits/<project>-<YYYY-MM-DD>.html` at the project root. Do not touch `.gitignore`; the user decides whether to commit it.
- Sections: header with counts per severity (each count paired with a text label, never colour alone), an overall assessment paragraph, a lens summary table (lens, weight, verdict, one-line read), an optional duration chart (instant 0-100 ms, responsive 100-300 ms, deliberate 300-500 ms, sluggish 500 ms+), one section per lens ordered by weight, combined recommendation tables by severity, footer.
- Each Critical and Important finding gets a demo card built from `assets/demo-shell.html`: copy the shell's `<style>` block once; for finding `{n}` (1-indexed across the whole report, so names never collide) add `@keyframes m{n}` and `.demo-{n}__mt` inside `@media (prefers-reduced-motion: no-preference)`, rename the radio ids `st1-a/l/d` to `st{n}-a/l/d` (and the labels' `for`), set the title and the `duration · easing` subline. Use the 3 s loop with keyframes at 0 %, about 60 % (motion complete) and 100 % (hold); the 100 % state must equal the element's static rendering, because the shell's reduced-motion guard shows that state. Motion targets use the stage tokens (`--st-bg`, `--st-fg`, `--st-line`, `--st-dim`), never page tokens. Opportunities get text only.
- The report itself has no entrance, scroll or mount animation; only demo cards move. It follows its own audit: no side-stripe borders, no gradient text, no pulsing UI, severity colours fixed and paired with labels.
- Finish with a three-line summary: counts per severity, the report path, and a note that the inline version is available.
