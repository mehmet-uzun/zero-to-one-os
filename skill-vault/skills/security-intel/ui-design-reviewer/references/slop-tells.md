# Slop tells and the stranger's read

A tell is a device that makes a page read as generated. Most began as a good idea on a good site and became a tell by being produced by default, everywhere, without a reason. The registry below is therefore dated, and it never names a replacement font, colour or component: every published "use this instead" list becomes the next wave of tells. Repairs here are procedures: derive from the subject, re-layout, remove.

Use it in `qa` phase 3 after the qa-checklist tells, and in `critique` as part of the visual arm and the scoring ceilings. DESIGN.md and the brand win: when the brand itself requires a device (its logo sits in a gradient, its accent is violet), keep the asset, say so in the report and do not count it.

## Contents

1. Already covered elsewhere
2. The dated registry (new entries only)
3. Structural tells with thresholds
4. Copy and motion tells
5. Removal is not a fix
6. The stranger's read (screenshot passes)
7. Ceilings on the critique score
8. Fix order for the top moves
9. Rounds and stopping
10. Probe

Status words: **finding** means report it (MEDIUM unless it hides content or blocks a task); **candidate** means it needs a reason in the project before it is accepted, so ask "why is this here" and record the answer in "Considered but rejected" when there is one.

## 1. Already covered elsewhere

Do not list these twice; cite the existing check.

| Tell | Where it is checked |
|---|---|
| Violet or blue gradients, gradient text, default violet accent, feature-tile grid, coloured side stripe, glass panels, monument statistics, icon tile or eyebrow above every heading, everything centred, default face as display voice, wrong surface class | qa-checklist.md section 5 (tells 1-10) |
| Category-guessable palette (cream with serif and terracotta, near-black with one neon glow, hairline broadsheet with italic serif and mono labels), shadow card for everything, glow as shadow, emoji as structure, "Get started" and "Learn more" as the only actions | qa-checklist.md section 5, "Also watch for" |
| One radius on everything | qa-checklist.md section 4 (radius hierarchy) and `ui-craft-rules` surfaces |
| Eyebrow or kicker classes, duplicate CTA intent, gradient text, side stripes, `01 /` section numbers | `page_preflight.py` (`ui-design-system`) and the impeccable rules `kicker-above-heading`, `hero-eyebrow-chip`, `numbered-section-labels`, `gradient-text`, `side-tab` |
| Default font, purple gradient, three equal columns, cliché verbs, lorem ipsum, placeholder names, "oops" | `ui-redesign-pass` `redesign_scan.py` rules |
| Invented testimonials, logos, statistics | qa-checklist.md section 4, content |

## 2. The dated registry (new entries only)

| Tell | Wave | How to see it | Status | Repair register |
|---|---|---|---|---|
| Pill badge above the hero headline ("New", "Beta", "Introducing") | 2025 | screenshot; impeccable `hero-eyebrow-chip` | finding | remove; say it in the supporting sentence |
| One word of the headline set apart in italic serif, colour or underline | 2025 | screenshot of the hero at 1440 and 375 | candidate | retype: one face, one colour |
| Bento grid of rounded tiles as the feature section | 2025 | six or more rounded tiles of mixed sizes in one section | finding on Persuade surfaces | re-layout as a composed section; tiles only when density is the stated direction, filled, with strict sizes |
| Floating rounded pill navigation with backdrop blur | 2025 | nav with `backdrop-filter` and a radius of half its height or more | candidate | a plain bar |
| Fake dashboard hero made of grey bars and donut charts | 2025 | the hero image is not a fragment of the real product | finding | a real interface fragment, or no image |
| Decorative status dot ("Available for work", pulsing "live") with no live data behind it | 2025 | infinite animation on a small dot | finding | remove |
| Fade-and-rise on every section | 2025 | the same entrance on three or more sections | finding | one signature move; motion detail belongs to `ui-motion` |
| High-contrast or soft serif display used as the shortcut to "premium" | 2025-2026 | no type decision recorded in DESIGN.md | candidate | the project's own type decision, whatever class it is |
| Oversized italic serif headline | 2025-2026 | screenshot | candidate | as decided in DESIGN.md |
| Performative section labels ("Field notes", "Quietly trusted by", "On our desks") | 2025-2026 | read the section names | finding | plain section names |
| Monospace micro-labels and captions, mono as a "technical" voice | gallery | `monoLabels` in the probe | candidate | the text face; tabular figures for data |
| Index numbering: 01 / 02 / 03, (001), "Step 02" | gallery | preflight section-number rule, screenshot | candidate | order by position, scale or words; `<ol>` when it is really a list |
| Hairlines everywhere: dividers, ruled grids, three or more 1 px outlined boxes or tiles | gallery | `outlinedBoxes` in the probe | candidate on Persuade, Read and Experience surfaces; never a finding on Operate surfaces, where `ui-craft-rules` keeps separators for dense data | space, tone steps, filled shapes |
| Design-tool chrome as ornament: crosshairs, crop marks, selection handles, dashed guides, rulers | gallery | screenshot | finding | remove |
| Agency micro-meta: local time, coordinates, weather, version stamps, "©2026 / Scroll", middle-dot strings | gallery | screenshot | finding | remove |
| Tiny tracked uppercase captions scattered around the viewport (three or more) | gallery | `tinyTrackedCaps` in the probe | finding | sentence case at a readable size, next to what it describes |

Evidence behind the gallery rows: in a study of award "site of the day" pages against weak pages, monospace labels appeared on 44 % of top pages against 24 % of weak ones, index numbering on 38 % against 21 %, and measured thin rules on 61 % against 52 %. They are common on strong pages, so they count as candidates: dated, copied first, carrying no information. Tiny tracked capitals are the exception the data condemns as well: 16 % of top pages against 57 % of weak ones, hence a finding.

## 3. Structural tells with thresholds

| Tell | Threshold | Status | Repair |
|---|---|---|---|
| Display headline written as a full sentence | more than two lines at any width (check 375 and 1440; `headlines[].lines` in the probe) | finding | a title of about five words; the rest goes below |
| Stock section order: hero, logos, features, testimonial, pricing, CTA | the order follows the template | candidate | order of the argument the page makes |
| Every section the same layout family | write one word per section (split, list, full-bleed, grid, statement, index); the same word twice in a row or three times on the page | finding | different composition per section |
| Everything centred | more than 72 % of text blocks centred (`centredShare`) | finding | left-anchored, one centred moment |
| Too many near-equal font sizes | more than 9 distinct sizes in use (`fontSizes`); a composed page uses about five, far apart | finding | five sizes; body to headline jump of three times or more |
| Text or a CSS box where a picture belongs | a grey box, a drawn placeholder or a paragraph standing in for an image | finding | a real picture (`licensed-image-sourcing` for openly licensed ones) or a design that needs none |

## 4. Copy and motion tells

- **Copy visible in the UI.** Besides the verbs `redesign_scan.py` already flags: unlock, effortless, all-in-one; the correction pattern ("not just X, it's Y"); tricolon headlines; a heavy run of dashes. Flag what the eye sees on the page; prose-level rewriting belongs to `ai-writing-pattern-editor`, interface wording to `ux-microcopy-plain-language`.
- **Motion.** Identical fade-up on every block, a dozen staggered hero entrances, hover lift on every card, bounce easing, infinite loops that mean nothing, and reveals that fail and leave a blank band. The last one is measured by the scroll audit (`never-revealed`, references/scroll-audit.md); the rest go to `ui-motion` as recommendations.

## 5. Removal is not a fix

A page with every tell removed and nothing in their place is an empty page with good manners, and that is a tell too (the avoidance aesthetic: anyone could guess it from the category plus the list of things to avoid). The tells were filling a gap where an idea should have been. When removing something leaves a gap, close the gap, enlarge what remains, or let a picture or a colour field take the space; never refill it with another ornament. In blind comparisons a richer page full of template devices beat a cleaner page that was thin every time: passes 10 and 11 below exist so that a cleanup does not lose substance.

## 6. The stranger's read (screenshot passes)

Run on the captures, never on the code (the code shows intent; the picture shows what is there). One pass at a time, desktop sheets first, then the phone. The squint test lives in qa-checklist.md section 4; these are the passes it does not cover.

1. **One second, then five.** Glance and look away: there should be exactly one answer (a word, an image, an object). If the answer is "a website", there is no focal point. Then five seconds as a stranger: what is this, who is it for, what do I do next. A title that only makes sense after scrolling is not a title.
2. **Cover the logo.** Could this first screen belong to a competitor or another industry? If swapping the name and the noun in the headline gives an equally valid page, the page has no idea. Then scroll: does the idea reach pricing, FAQ and footer, or does the page turn into stock blocks after the first screen?
3. **Edges.** Follow the left edge of every text block down the main column and count distinct x positions (`leftEdges`; a grid column counts once). Two or three reused on purpose is composed; six means things were placed one at a time.
4. **Space and frame.** The gap between sections is clearly larger than any gap inside a section; every empty region is a deliberate rest (a hole usually sits beside a short column or under a removed decoration). Left and right page margins are equal; no section keeps its text in one half and leaves the other half empty (about 1 section in 100 does this on award pages); no blank stretch taller than half a screen.
5. **Type numbers.** Body to headline jump of three times or more; at most five sizes; no orphan word on a headline's last line; no paragraph wider than about 75 characters; nothing centred over more than three lines.
6. **Colour proportion.** Name which colour holds most of the surface, which supports, and where the accent is. An accent in ten places means nothing; one on the single action and one detail means "here".
7. **Images.** Count the real pictures (photographs, archival images, footage; drawings do not count). On a Persuade or Experience page, fewer than four reads unfinished next to one with real photographs. Every image does a job (shows the thing, sets the place, proves the claim); crops share ratios; the photography shares one light and grade; nothing is a grey box, a stretched photo or a fake screen made of bars.
8. **Sameness.** The layout word per section from section 3.
9. **Phone.** The phone screen is a composition of its own, with its own crop and line breaks; the first screen is still one clear thing.
10. **Fullness.** Each desktop screen is a composed poster; a narrow column of small text with dead ground either side fails; no statement is held on screen for three screens. A page that could pass for an unfinished wireframe (grey shapes, grey text, one small column) is underbuilt; a single motif blown up to fill a screen with nothing to read is a hole, however bold.
11. **Substance.** Every section the brief asked for delivers its information completely and at a readable size (the full menu, each room, every speaker, the price and what it includes). The primary action is a real button on the first screen.
12. **Collisions.** Nothing lies on top of a headline, a statement or a button at any scroll position (the scroll audit measures `text-covered`); nothing runs off the phone screen; a row that scrolls sideways on the phone reads as cut off unless the cut is plainly deliberate (a partial card at the edge).
13. **The live thing.** Name what the visitor can do here, or what differs each visit. Then put the nearest competitor's name on the page: does the idea still work?

Name problems the way a designer would to a colleague: "the supporting paragraph starts 40 px left of the headline's edge", "the testimonial section is the third split layout in a row", "the phone hero crops the product out of frame". "Could be more polished" is not a finding.

## 7. Ceilings on the critique score

These override the arithmetic of the ten-principle rubric (critique-rubric.md section 3) on Persuade, Read and Experience surfaces; on Operate surfaces apply only the rows marked "all". Each row caps one principle; record every ceiling applied in the scorecard.

| Observed in a capture | Ceiling |
|---|---|
| Any registry entry from sections 2-4 that fired as a finding | counts as one dated trend marker for principle 7 (Long-lasting) |
| Cover-the-logo fails (pass 2) | Innovative at most 1 |
| The idea passes for the nearest competitor, or there is no live thing (pass 13) | Innovative at most 2 |
| Fewer than four real pictures (pass 7) | Aesthetic at most 2 |
| Two or more desktop screens mostly empty ground, running text small and grey, unequal page margins, a section huddled on one side, or a blank stretch taller than half a screen | Aesthetic at most 1 |
| Any placeholder: grey box, lorem, "Image here" (all) | Thorough at most 1 |
| A requested section missing or reduced to a few words (all) | Useful at most 1 |
| No real button for the primary action on the first screen | Useful at most 2 |
| The five-second pass fails: no clear title on the first screen | Understandable at most 1 |
| A display headline of three or more lines at any width, or a section of running text with no heading naming it | Understandable at most 2 |
| Anything covering a headline at any scroll position (all) | Understandable at most 1, and the finding is HIGH |
| A blank band where a reveal did not fire, or content clipped off screen (all) | Thorough at most 1, and the finding is HIGH |

Deliberately not adopted: a ceiling for a page that barely moves. A still page is honest on many products and principle 9 (Resource-light) rewards it; only identical motion on every block counts, as a dated marker.

## 8. Fix order for the top moves

Order the critique's 3-5 top moves this way; later items cannot rescue earlier ones.

1. **The idea.** If cover-the-logo fails, change the hero concept before touching any detail.
2. **Hierarchy.** One dominant element per screen: make the big thing bigger and the small things fewer before anything else.
3. **Composition.** Shared edges, section spacing, variety of layout between sections, holes.
4. **Typography.** Scale contrast, line breaks, measure, leading.
5. **Imagery.** Replace weak pictures, unify crops and grade.
6. **Colour.** Proportion and accent discipline.
7. **Detail.** States, focus, small alignments, phone refinements.
8. **Motion.** Last.

An in-place upgrade of a working site uses the risk-ordered sequence of `ui-redesign-pass` instead.

## 9. Rounds and stopping

When the user asked for iteration (critique, then fix, then critique again), run at most three rounds: critique, fix the top three problems, re-capture, critique. Stop early when a round finds no problem a stranger would notice. Write each round in one fixed shape so rounds compare:

```
ROUND n
Seen in one second: ...
Idea (one sentence): ...
Live thing: ...
Layout words by section: hero=... / ...=...
Scorecard total: __/30; ceilings applied: ...
Top three problems (most visible first), each with its capture and the fix:
1. ...
```

If round three still sits below the REFINE threshold, say so plainly with the remaining problems listed; do not round up.

## 10. Probe

Run with `eval` on the rendered page at each width (scans capped at 600 nodes). It returns the numbers the thresholds above use; report them in the Evidence column.

```js
JSON.stringify((() => {
  const cs = e => getComputedStyle(e);
  const vis = e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
  const els = [...document.querySelectorAll('body *')].slice(0, 600).filter(vis);
  const own = e => [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim().length > 1);
  const texts = els.filter(own);
  const blocks = texts.filter(e => /^(P|H[1-6]|LI|BLOCKQUOTE|FIGCAPTION|DT|DD)$/.test(e.tagName) || ['block', 'flex', 'grid', 'list-item'].includes(cs(e).display));
  const centred = blocks.filter(e => cs(e).textAlign === 'center').length;
  const sizes = [...new Set(texts.map(e => cs(e).fontSize))].sort((a, b) => parseFloat(a) - parseFloat(b));
  const edges = [...new Set(blocks.map(e => Math.round(e.getBoundingClientRect().left / 4) * 4))].sort((a, b) => a - b);
  const tiny = texts.filter(e => { const s = cs(e); return s.textTransform === 'uppercase' && parseFloat(s.fontSize) <= 13 && parseFloat(s.letterSpacing) > 0; }).length;
  const mono = texts.filter(e => /mono|courier|consolas|menlo/i.test(cs(e).fontFamily) && !e.closest('pre,code,kbd,samp')).length;
  const boxes = els.filter(e => { const s = cs(e), r = e.getBoundingClientRect(); return r.width > 120 && r.height > 60 && s.borderTopStyle !== 'none' && parseFloat(s.borderTopWidth) === 1 && parseFloat(s.borderLeftWidth) === 1; }).length;
  const heads = [...document.querySelectorAll('h1,h2')].filter(vis).slice(0, 20).map(h => { const s = cs(h); const lh = parseFloat(s.lineHeight) || parseFloat(s.fontSize) * 1.2; return {text: h.textContent.trim().slice(0, 40), size: s.fontSize, lines: Math.round(h.getBoundingClientRect().height / lh)}; });
  return {viewport: innerWidth, textBlocks: blocks.length, centredShare: blocks.length ? +(centred / blocks.length).toFixed(2) : 0, fontSizes: sizes, leftEdges: edges, tinyTrackedCaps: tiny, monoLabels: mono, outlinedBoxes: boxes, headlines: heads};
})())
```

Grid columns and cards add left edges legitimately: count the main column's edges by reading the list against the screenshot. A probe number is a candidate until it is seen on the capture.

Distilled from the taste-skill v2 tells registry and critique passes (MIT); rewritten and deduplicated against this method's checklists.
