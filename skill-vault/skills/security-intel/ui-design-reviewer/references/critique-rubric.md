# Critique rubric

Critique is not redesign: recommend, do not rebuild. Evidence over taste; score what ships, not what was intended.

## 1. Context lock (before opening the screen)

Required, from the handoff or the user:
- **User:** a specific role and competence, not "users".
- **Job:** what they do on this screen, in one sentence.
- **Success:** what they can do after this screen that they could not before.
- **Place in flow:** what comes before and after.

Also useful: constraints (brand, stack, deadline, accessibility floor) and reference designs. Missing any of the four required answers: return `NEEDS_CONTEXT` with the questions; critique without them is opinion. No artifact yet (or only a stub with no real decisions): skip evidence and scoring, verdict NEW. Write `OUT/00-scope.md`.

## 2. Evidence arms (collect, do not score)

Collect each arm in turn and write the facts to `OUT/01-evidence.md`. Every fact cites a file:line, a screenshot region or a measured value. Facts from source only, with no rendered page, are marked `INFERRED`. Note what could not be inspected.

| Arm | Required facts |
|---|---|
| Structural | interactive element count on the surface; deepest nesting of the main component tree; the same affordance repeated for the same purpose (count, locations); unused props or imports in the surface's files |
| Visual | spacing values observed (px list); type sizes observed; distinct colour count; lowest primary-text contrast; states present or missing: empty, loading, error, success, focus, disabled |
| Copy and honesty | every user-facing string with location; inflated claims without backing; dark patterns (forced continuity, hidden cost, fake scarcity, confirmshaming); jargon with a plain replacement; label-to-behaviour mismatches with both locations |
| Weight and friction | initial JS bytes; request count for the main view; time to interactive (measured, or estimated with the method named); animations running on an idle screen; notifications, badges and dialogs on first load |
| Accessibility (interactive surfaces only) | contrast pass or fail per text style; focus order of primary controls; keyboard reachability per primary action; landmark count; skip link present |

Only after the evidence file is complete, start scoring from that file alone. The arm that collects does not score.

## 3. Ten principles, 0-3 each

These are the ten classic "good design is ..." principles. Score in this order; each score cites at least one evidence anchor from `01-evidence.md` and one sentence on why it is not the score above or below.

| # | Principle | 3 | 2 | 1 | 0 | Fed by |
|---|---|---|---|---|---|---|
| 1 | Innovative | a pattern not common among peers, shipped with restraint | a clear improvement on an existing pattern | imitation with minor variation | a competitor's flow copied wholesale | judgment over all arms |
| 2 | Useful | main task in the fewest steps, no decoy actions | task completes, nearby surface adds steps | task needs needless detours | main task not supported on this screen | structural, accessibility |
| 3 | Aesthetic | spacing, type and colour obey one visible system | 1-2 minor inconsistencies | 3-5 inconsistencies or one jarring violation | no visible system or active noise | visual |
| 4 | Understandable | a first-time user names every primary control correctly | one control needs a tooltip | 2-3 controls unclear, jargon present | primary action not identifiable without help | structural, copy, accessibility |
| 5 | Unobtrusive | chrome recedes, content is the figure | chrome visible but quiet | decoration competes with content | chrome dominates content | structural, visual |
| 6 | Honest | every claim, badge and label maps to real behaviour | at most one minor inflation | 2+ inflations or one dark pattern | a deceptive flow | copy |
| 7 | Long-lasting | no dated trend markers | one dated marker | 2-3 dated markers | reads as one specific year's trend | judgment over all arms |
| 8 | Thorough | all six states present and considered | one state missing or rough | 2-3 states missing | 4+ states missing or browser defaults | visual |
| 9 | Resource-light | initial JS under 100 KB, no idle animation, dark mode and reduced motion honoured | under 500 KB, motion gated | 0.5-2 MB, motion always on | over 2 MB, autoplay video, or dark mode ignored | weight and friction |
| 10 | As little design as possible | removing any element breaks the task | at most 2 removable elements | 3-5 removable elements | dominated by decoration or duplicate affordances | structural |

Scoring rules:
- When torn between two scores, take the lower one.
- Score the worst representative instance on the surface, not the average; a band holds only if it holds everywhere it is sustained.
- Integers only, equal weights, no bonuses; total out of 30.
- A total above 24 is suspicious (the equivalent of a mean above 8 on a 10-point scale): re-check each 3 against its anchor before accepting it.

## 4. Generic-pattern score (separate)

Count the tells from qa-checklist.md section 5 that fire (0-10, lower is better) and list them. Diagnose first, then recommend repairs in the register the tell calls for: composition tells (feature-tile grid, centred stack, wrong surface) need re-layout; palette and type tells need recolour or re-typeset; decoration tells need removal. While a composition tell still fires, a REFINE verdict cannot claim the surface is finished.

## 5. Verdict (mechanical)

- **NEW:** no design exists, or only a stub or wireframe with no real decisions to preserve.
- **REFINE:** total 20 or more and no principle at 0.
- **REDESIGN:** total below 20, or a 0 on a load-bearing principle (useful, understandable, honest).

State the verdict in one sentence, then 3-5 highest-leverage moves, each tied to a principle and an evidence anchor. Once the scorecard is written, the verdict follows from it; never re-score to reach a preferred verdict. Reject in your own reasoning: REFINE because the codebase is large (sunk cost), REDESIGN because one screen is ugly (scope it), NEW to dodge an honest REDESIGN.

Then the action lists:
- **Must-fix** (blocks ship), **Should-fix** (before broader rollout), **Nice-to-fix**: one issue and one suggested change per line.
- **Keep:** 3-5 concrete strengths that the next iteration must not break, cited by element.
- **Quick wins:** 3-5 changes of minutes each with outsized effect.

## 6. Plan review (no rendered surface)

When the input is a plan or spec, rate each dimension 0-10, say why it is not a 10 and what a 10 looks like for this plan:

| Dimension | A 10 has |
|---|---|
| Information architecture | primary, secondary, tertiary content per screen; navigation flow |
| State coverage | loading, empty, error, success and partial states per feature, described as what the user sees |
| Journey | each step with what the user does and feels and what the plan specifies to support it |
| Generic-pattern risk | specific decisions instead of "cards with icons", "hero section", "clean modern UI" |
| Design system alignment | tokens and components named from DESIGN.md; every new component justified |
| Responsive and accessibility | intentional layout per viewport, keyboard patterns, landmarks, target sizes, contrast |

Overall score is the lowest dimension score. Then list unresolved decisions as a table: decision needed, what happens if deferred (for example "empty state undefined: ships as 'No items found.'"). You propose; the user decides each item.

## 7. Handoff prompt

Write `OUT/04-handoff.md` with one self-contained prompt for the planning step. Replace every placeholder with audit content and quote the verdict sentence and the top moves verbatim; the next session will not see this audit.

NEW:
```
Plan a new design for <screen>. User: <who>. Job: <one sentence>. Constraints: <brand, stack, deadline, accessibility floor>.
Non-goals: <three explicit exclusions>.
Optimise in order for: useful (<what it means here>), understandable (<...>), as little design as possible (<...>).
Deliverables: information architecture, low-fidelity primary flow, token decisions (type scale, spacing scale, colour cap), state checklist (empty, loading, error, success, focus, disabled), honesty check of every user-facing string.
Guard against: decoration without function, novel interactions without precedent, copy that overpromises, screens the non-goals exclude.
```

REFINE:
```
Plan a refinement of <screen> (critique total <X>/30). Verdict: "<sentence>".
Keep (scored 3, do not touch): <principle, evidence anchor, regression check> ...
Fix in order: 1. <principle>: <move>. Evidence: <anchor>. 2. ... (3-5 items)
Out of scope: <list>.
Deliverables: per fix the target files, the exact change and its verification step; token changes in one place; a regression check per Keep item.
Guard against: new abstractions where a direct change suffices, restyling what scored 3, drifting into structural redesign.
```

REDESIGN:
```
Plan a redesign of <screen>. Critique total <X>/30, critical gaps in <principles>. Verdict: "<sentence>". Why not refine: <one sentence>.
Preserve (never empty; at minimum the brand tokens): <element, location> ...
Discard (never empty): <pattern, evidence, principle it failed> ...
Top moves: 1. ... (3-5 items)
Deliverables: new information architecture, new primary flow compared side by side with the current one, state checklist, migration path for current users, cutover criteria.
Guard against: old structure under new styling, both designs behind a flag indefinitely, redesigning toward a trend.
```

## 8. Critique language

Each finding: observation first, then the principle it breaks, then the change. "I notice ...", "I think ... because ...", "Try ...". Distinguish broken from preference; only broken items gate. No net-new features disguised as critique.
