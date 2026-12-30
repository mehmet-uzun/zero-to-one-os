# Manual track

Run after the automated track. Record for each check: the steps (keys, assistive technology and browser, zoom, viewport), the observed result, and PASS, FAIL or NOT TESTED.

## 1. The nine WCAG 2.2 additions

| Criterion | Level | What passes | How to test |
|---|---|---|---|
| 2.4.11 Focus Not Obscured (Minimum) | AA | a focused component is never entirely hidden by author content (sticky header, footer, cookie bar, chat widget) | Tab through the page at desktop and phone widths with sticky elements visible; scroll positions near sticky bars matter most |
| 2.4.12 Focus Not Obscured (Enhanced) | AAA | no part of the focused component is hidden | same walk, stricter |
| 2.4.13 Focus Appearance | AAA | indicator area at least a 2 CSS px perimeter of the component, 3:1 change between focused and unfocused pixels | element screenshots focused vs unfocused; measure indicator colour against adjacent colours with `contrast_checker.py --kind focus` |
| 2.5.7 Dragging Movements | AA | every drag action also works with single-pointer clicks or taps | find sortable lists, sliders, map pans, kanban cards; look for move buttons, menus or click-to-place |
| 2.5.8 Target Size (Minimum) | AA | targets at least 24x24 CSS px, or an exception applies | measure bounding boxes; check exceptions below |
| 3.2.6 Consistent Help | A | help mechanisms (contact, chat, help link) appear in the same relative order on every page that has them | compare page templates |
| 3.3.7 Redundant Entry | A | information entered earlier in the same process is filled in or selectable | walk multi-step forms (billing then shipping) |
| 3.3.8 Accessible Authentication (Minimum) | AA | no cognitive function test (remembering, transcribing, puzzles) without an alternative; paste and password managers work | try paste in password and code fields, check `autocomplete` values, look for alternatives to puzzle challenges |
| 3.3.9 Accessible Authentication (Enhanced) | AAA | no cognitive test at all, not even object recognition | same walk, stricter |

Only 2.5.8 has a dedicated automated rule (axe-core `target-size`, 4.5+, when `wcag22aa` is requested). The other eight need this manual table.

Target-size exceptions (any one exempts a target under 24x24): spacing (a 24 px circle centred on the target does not intersect another target or another undersized target's circle), an equivalent control of sufficient size elsewhere on the page, inline in a sentence or block of text, size set by the user agent and not modified by the author, or the presentation is essential (a map pin whose position is the information). Record which exception you relied on; `contrast_checker.py batch` marks such targets "needs check". For touch interfaces 44x44 px is the practical target; on iOS 44x44 pt and on Android 48x48 dp are the platform minimums.

4.1.1 Parsing is obsolete in WCAG 2.2. Duplicate ids and broken nesting still fail when they break a name, label or relationship (1.3.1, 4.1.2).

## 2. Perceivable

- Every meaningful image has alt text describing its meaning; decorative images `alt=""`; functional images describe the action ("Search", not "magnifying glass"); complex images have a longer description; icon fonts and SVG icons with meaning have a name.
- Information and relationships: headings, lists, tables with header cells, form labels and groups are in the markup, not only in styling. Reading order in the DOM matches the visual order (CSS reordering, absolute positioning, grid areas).
- Instructions do not depend only on shape, colour, size or position ("the red button" also names it).
- Colour is not the only way to convey state; links in body text are distinguishable without colour (underline, or 3:1 against surrounding text plus a non-colour cue on hover and focus).
- Contrast: text 4.5:1; large text (24 px, or 18.66 px bold) 3:1; UI component boundaries, icons and focus indicators 3:1 against adjacent colours; placeholder text treated as text. Measure in every theme and on images and gradients at the brightest area under light text (darkest under dark text).
- Resize and reflow: 200 % zoom with no loss; at 320 CSS px wide (400 % zoom on a 1280 px window) no two-dimensional scrolling except for content that needs it (maps, data tables).
- Text spacing: apply line height 1.5, paragraph spacing 2x, letter spacing 0.12em, word spacing 0.16em with a bookmarklet or injected CSS; nothing clips or overlaps.
- Content on hover or focus (tooltips, popovers) can be dismissed without moving focus (Escape), can be hovered without disappearing, and stays until dismissed or no longer relevant.
- Orientation is not locked unless essential; input purpose uses `autocomplete` tokens on personal-data fields.
- Media: captions for prerecorded video, transcripts for audio, audio description where visuals carry information; no autoplaying sound without a pause control within three seconds.

## 3. Operable

- Keyboard: every function works with Tab, Shift+Tab, Enter, Space, Escape and arrow keys as the widget pattern expects; no trap; no single-character shortcuts that cannot be turned off or remapped.
- Focus order follows meaning; positive `tabindex` is a finding; focus is visible on every element (2.4.7) and not obscured (2.4.11).
- Skip link or landmarks let users bypass repeated blocks; the skip link is the first focusable element and moves focus to the main content.
- Page titles name the page; in a single-page app the title updates on route change and focus moves to the new view's heading or main region.
- Link purpose is clear from the link text (or text plus its context).
- Timing: time limits can be extended or turned off and users are warned before a timeout; moving, blinking or auto-updating content can be paused.
- Nothing flashes more than three times per second.
- Pointer: actions fire on up-event, not down; multi-point or path gestures have single-pointer alternatives; motion actuation (shake, tilt) has an alternative and can be disabled.
- Label in name: the visible label text appears in the accessible name, so voice control users can say what they see.

## 4. Understandable

- Page language set; language of foreign-language passages set.
- Focus or input alone never causes a context change (submitting, navigating, opening windows) without warning.
- Navigation and identification are consistent across pages; the same function has the same label.
- Errors are identified in text, linked to the field, announced, and come with a suggestion; legal, financial and data-deleting submissions are reversible, checked or confirmed.
- Labels or instructions exist for every input; required fields are marked in text, not colour only.
- A submit button disabled until the form is valid hides what must be fixed: flag it, and check that a failed submit moves focus to the first invalid field.

## 5. Robust

- Every custom control exposes name, role, state and value; state changes (expanded, selected, checked, pressed) update the attribute.
- Status messages (results counts, saved, errors not tied to a field) reach assistive technology through a live region that existed before the update, without moving focus.

## 6. Screen reader reading-order analysis

For each key screen, write the announcement sequence a screen reader user would get when reading top to bottom, then compare it with the visual order. Per issue record:

| Element | Expected announcement | Actual markup and announcement |
|---|---|---|
| close icon in dialog | "Close, button" | `<div class="x">` with an SVG: announced as nothing, not focusable |

Test matrix, in priority order: VoiceOver with Safari (macOS, iOS), NVDA with Chrome or Firefox (Windows), TalkBack with Chrome (Android); JAWS where enterprise users matter. Use at least two screen reader and browser pairs when they are available; one pair hides engine-specific bugs. When no screen reader is available, use the browser's accessibility tree (an accessibility snapshot from the automation tool) and label the result `needs device test`.

Also check: off-screen and closed content is hidden from assistive technology; `role="presentation"` is not used on meaningful content; dialogs announce their name and role on open; data tables associate headers with cells.

## 7. Cognitive checks

- Instructions are short and placed where they are needed.
- Error messages say what happened and how to fix it in plain words.
- No unnecessary time pressure on forms.
- Navigation and terminology are consistent; important actions can be undone or are confirmed.
- Full cognitive track (load, memory, wayfinding, focus, recovery, COGA mapping): [cognitive.md](cognitive.md).

## 8. Native platforms

- iOS: every element has an accessibility label; traits match behaviour (button, header, selected); Dynamic Type at the largest sizes keeps layouts usable without clipping; Reduce Transparency, Reduce Motion, Increase Contrast and Bold Text are honoured; targets 44x44 pt.
- Android: `contentDescription` or text on every meaningful element; headings marked; font scaling at 200 % works; TalkBack focus order is logical; targets 48x48 dp.
- Contrast over translucent materials: measure against the busiest underlying region, and again with transparency reduced.
- Grayscale mode: no information lost.
