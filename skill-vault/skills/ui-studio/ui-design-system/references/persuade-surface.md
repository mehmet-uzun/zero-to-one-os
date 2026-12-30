# Persuade surfaces: landing, marketing, launch and waitlist pages

The visitor decides and acts. The page lives on its first impression and one action.

## Intake, one question per turn

Ask only what the brief and project files do not already answer, one question per message, in dependency order, each with a one-line "why I'm asking":

1. **Product and one-line pitch.** What it does and for whom. Push back once on vague answers ("an app for productivity" produces boilerplate; "async stand-ups for remote engineering teams who hate video calls" produces a page). If the answer stays vague, proceed and state in the handoff that the positioning will not differentiate.
2. **Audience register.** Procurement panel, design-conscious consumer, recruiter scanning, developer evaluating.
3. **Brand overrides.** Existing colours, fonts, logo, photography. Validate supplied colours for contrast before using them; derive missing neighbours from the primary instead of inventing a second hue.
4. **Tone.** Pick an extreme (editorial, utilitarian, playful, austere, luxurious, technical). "Clean and modern" is not a tone.

If the user says "go ahead" or skips questions, infer from the brief and state the inferences in one line at the top of your reply so they can redirect.

## Content when input is missing

- Write plausible copy from the brief, but mark every invented string or claim in the source with `<!-- inferred: <reason> -->` and list them in the handoff.
- Never invent metrics, customer counts, testimonials, logos or press quotes. Use a labelled placeholder ("metric to confirm") or choose a structure that does not need the number.
- Default content shape per section: headline of eight words or fewer, a sub-paragraph of 25 words or fewer, one asset or one CTA. Anything more must be earned by the section's job.
- Long lists (more than five items) need a different component (grouped columns, tabs, scroll-snap row), not a longer list with a rule under every row.
- Real imagery beats div-built previews. If no asset exists, leave a clearly labelled slot (`<!-- TODO: hero product photo, 1600x1200 -->`) and say which images are needed.
- Wording and labels: `ux-microcopy-plain-language`.

## Hero discipline

- The hero fits the first viewport at 1440x900 and 390x844: headline two lines at most at desktop, subtext 20 words or fewer, CTA visible without scrolling. If it does not fit, reduce the type scale or cut copy; a four-line headline is a size error.
- Plan headline size and asset size together; long headlines do not start at the largest display step.
- Top padding stays modest (about 6rem at desktop); a hero that floats halfway down the viewport reads as a bug.
- At most four text elements; logo walls, trust strips, pricing teasers and feature bullets move to the section directly below.
- Use `min-height: 100dvh` rather than `100vh` for full-height heroes so mobile browser chrome does not cause jumps.

## Honesty gate

No fake countdowns, artificial scarcity counters, fake social proof, emoji used as icons, lorem ipsum, or invented "trusted by" rows. One primary CTA per intent, the same label everywhere on the page.

## Load without flashing

- Content is readable with scripts disabled: entrance effects enhance an already-visible default; they never gate visibility.
- Every element animated on load gets its initial state before first paint, applied through a class the script sets on the root (`.js .reveal { opacity: 0 }`), so there is no flash of the final state followed by a jump, and no blank page without JavaScript.
- Motion values, easing and reduced-motion handling: `ui-motion`.

## Template token safety

When a page is produced by filling placeholders in a template (product name, colours, logo):

- **Text tokens:** HTML-escape `<`, `>`, `&`, `"`, `'` before inserting into text nodes or attributes.
- **Colour tokens:** accept only an explicit grammar (`#hex`, `rgb()/rgba()`, `hsl()/hsla()`, `oklch()`, `color-mix()` over local custom properties). Reject any value containing `;`, `{`, `}`, `<`, `>`, `/*`, `@` or `url(`.
- **Logo or inline SVG:** escaped text initials by default. Inline SVG only after allowlist sanitising: remove `<script>`, every `on*` handler, `<foreignObject>`, and external references (`href`, `xlink:href`, `url()`); if it cannot be sanitised, fall back to escaped initials.
- **Font names:** URL-encode for stylesheet URLs; insert CSS family names as given without extra quoting.

## P0 gate before emitting

Do not deliver until every item holds:

- One primary action per intent; no item from the honesty gate.
- No horizontal scroll at 375 px; form fields and the submit button fully visible at 375x667 and 390x844.
- Forms: email input with `type="email"` and `required`, optional fields not required, validation through `checkValidity()` (no `novalidate` without a replacement), a success message in a `role="status"` region.
- Every colour comes from `DESIGN.md` tokens; every escape rule above held.
- `python3 "$SKILL_DIR/scripts/page_preflight.py" <page.html>` exits 0.

Then the P1 pass: hover and active states on the primary action, visible focus on every control, keyboard path through the form, body and button text at 4.5:1 or better, decorative tickers `aria-hidden="true"` and stopped under reduced motion, `lang` set on `<html>`.
