# Cinematic scroll pages

For a marketing page where scrolling is the experience (scrollytelling, a layered hero, "make it feel like an experience, not a document"), structure is decided as deliberately as the look: pick one page grammar, invent one signature interaction, check the plan against earlier builds, and design the feeling act by act with one peak. A page that only changes palette and imagery from a previous build is a re-skin.

[scroll-narrative.md](scroll-narrative.md) holds the techniques, depth layers, asset audit and six-position verification; this file holds the planning layer on top. An ordinary page with a few scroll reveals keeps the smaller budget in scroll-narrative.md. Out of scope: generating images or video through paid services, and vendoring a third-party scroll engine (build with CSS scroll-driven animations, the timeline library or a small page-local progress utility).

## Order of work

1. **Brief.** Ask once, in one pass, and record the answers in the user's words in a `BRIEF.md` next to the page:
   1. the vibe in three to five words, plus up to three references from any medium (a film, an album cover, a shop, a magazine), not "sites you like";
   2. the scroll journey section by section, in their words;
   3. the energy curve: where it should feel calm and where intense;
   4. how someone should feel at each stage, and the one moment they should remember;
   5. one thing this page should do that no page they have seen does (the seed of the signature move; "be memorable" is not an answer);
   6. how far from premium-minimal to go (brutalist, maximalist, playful, retro, dense, editorial, premium-minimal);
   7. one unbroken world, or distinct scenes;
   8. which assets they already own (footage, photos, product shots, brand kit).

   When the user explicitly delegates creative direction, write the brief yourself, mark it `Self-authored under explicit creative delegation`, separate evidence from assumption and never invent quotations.
2. **Journey:** four to seven beats, each a shift in what the visitor knows or feels (recognition, tension, turn, substance, range, commitment). Sections serve beats; a section that serves no beat is cut, however good the shot.
3. **Grammar** (section 2), **signature move** (section 3), **fingerprint gate** (section 4), **feeling curve and peak** (section 5), in that order and before any section is planned.
4. **Score:** a table `| Beat | Device | Why this one |`, then the checks in section 6.
5. **Build,** then **verify** (section 8).

## 1. Device vocabulary

Generic names used below; each is one answer to "what does the visitor's hand do here".

| Device | What scroll does |
|---|---|
| scrubbed media | scroll position drives a video or image sequence frame by frame |
| pinned stage | the frame holds while its content advances |
| horizontal pan | vertical scroll drives lateral travel along a rail |
| wipe reveal | a clip-path or mask wipe marks a change of state |
| kinetic type | lines or words assemble as the section progresses |
| depth parallax | layers move at different rates |
| counter | real figures count up and land |
| natural flow | ordinary sections with in-view reveals |
| ground drift | the background colour interpolates between sections |
| pointer devices | tilt, spotlight, magnetic call to action; fine pointers only, never required |

## 2. Page grammars

A grammar is the page's organising logic: what a section is, what the chrome is for, how the visitor knows where they are, what the ending is. Two pages in one grammar feel related however different their palettes. Pick exactly one and do not blend two: a chaptered page with a continuous world underneath is the filmic grammar with extra headings. Each grammar's bans are the point; they stop the build drifting back to the default halfway through. A new grammar counts only when its navigation, sequence, ending and bans describe a different structure; a new label alone earns nothing.

1. **Filmic one-shot.** Fits one linear argument with one emotional arc (consumer products, launches). Feels like pushing a film along, no seams. Forbids visible sequence (chapter numbers, an index, a progress readout), hard cuts between grounds, tool-like chrome, more than one entry point. Nav: a fixed minimal bar with wordmark and one call to action; hero: full-bleed scrubbed media with a corner-anchored headline; close: a pinned stage. It bans nothing structural, which is why every build drifts here: choosing it carries a burden of proof, and the report says why the other seven did not fit.
2. **Chaptered editorial.** Fits long-form substance (a method, a manifesto, a founder story). Feels like turning pages: full-stop intertitles, then dense asymmetric spreads, hard cuts. Forbids continuous ground drift, a full-bleed scrubbed hero, pinned cross-fading type, a magnetic call to action, centred hero copy, media bleeding under type. Nav: a margin folio (chapter number and title) instead of a bar; hero: a title page in type only; close: a colophon with the call to action as running text.
3. **Live surface.** Fits software where the demo is the argument. Feels like operating the product: panels populate, a log fills, a selection moves. Forbids all marketing chrome (wordmark bar, scrims, full-bleed photography, kinetic headline stacks); copy lives in the surface's own idiom (labels, empty states, status lines). Nav: real app chrome; hero: the surface already in a state; close: an actual input with a cursor in it. Honesty rule: the surface is real markup computing its state from real or clearly labelled sample data; a painted image or dummy divs posing as a running product make the grammar unavailable.
4. **Continuous world.** Fits a journey with real geography (a supply chain, a physical process, a place). One fixed canvas for the whole scroll, waypoints instead of sections. Forbids section blocks, pinned acts, a second stage, stepped drift; nothing scrolls over the canvas, copy arrives inside it. Nav: a clickable map (waypoint list, depth readout); hero: an establishing position inside the world; close: arrival at a place, with the call to action as an object there. Built from pinned acts, it becomes a page of seams. The most fragile grammar: choose it only when the brief is literally travel through a place.
5. **Typographic poster.** Fits a brand whose asset is a sentence, or a page with no good assets. Type is the imagery and scale contrast does the work (a word at 40 vw, then a 16 px paragraph, then silence). Forbids photographic ground, scrubbed media, scrims, cards, decorative motion. Wordmark set at composition scale; hero: one word or line at extreme scale over a real `<h1>`; close: the smallest type on the page, the call to action a plain underlined link. The display-size cap lifts, but tracking, measure and kerning tighten: at 40 vw one bad kern is the whole page.
6. **Gallery or catalogue.** Fits a range (variants, a portfolio, a menu, a materials library). Feels like walking a room; labels state fact, not pitch, and every object uses the same label schema. Forbids the argument-shaped pinned type act, a single hero claim, scrim copy over media. Nav: an index of objects that jumps; hero: object one, already labelled; close: the last object or an inquiry plate set exactly like a label. Labels are read half-cropped on a rail for most of their life, so the schema must survive being half visible.
7. **Split stage.** Fits a two-sided argument (before and after, manual and automated). Two columns held in tension for the whole page, resolved by scroll. Forbids full-bleed anything before the resolve, centred copy, a symmetric close, a decorative column. The divider is the chrome and carries both labels and the argument's progress; hero: a 50/50 split with both headlines readable; close: the collapse, the divider travelling to one edge so the winning column takes the width with the call to action.
8. **Rhythmic cutlist.** Fits energy brands (sport, events, music, drinks). Twelve to twenty short sections, each landing whole and gone. Forbids any section over about 1.4 viewport heights, pinning, dwell, overlapping cue windows, slow easing. Nav: loud and full-width, possibly the call to action at wordmark weight; close: abrupt, the last cut is the call to action. Cue windows are short and front-loaded so each section is legible within the first third of its span. The peak problem: when a grammar bans the device the peak wants, move the peak out of the section stack (here into the fixed chrome, driven by page scroll) rather than breaking the grammar.

## 3. The signature move

Every page gets one bespoke interaction that exists on that page alone, coded in page-local CSS or script reading the scroll progress; never a parameter change to an existing device. It is what the visitor remembers after closing the tab.

- **Counts:** a scroll-as-playhead trace rail fixed at the bottom edge that stamps a marker as each section passes and doubles as navigation; a wordmark the pointer can pull apart that settles back into exact lockup; a technical line drawing whose stroke draws with scroll, then its dimension lines and callouts; a running receipt that accumulates a line of real figures per claim and arrives totalled at the close; one control that regrades every image, ground and accent on the page at once.
- **Does not count:** a recoloured or resized spotlight, a different tilt angle, another easing on kinetic lines, more cards on the rail, one more scrubbed section, an existing device under a new class name.
- **Test:** describe it to someone who has seen the earlier builds. If they cannot tell it apart from an existing device, it is not a signature move.

## 4. The fingerprint gate

Keep one append-only registry per person or team (for example `design/scroll-fingerprints.md`); it starts empty, so the first build has nothing to clear.

| # | Dimension | Records |
|---|---|---|
| 1 | Grammar | which of section 2, or a named new one |
| 2 | Nav treatment | what the chrome is and what it is for |
| 3 | Hero device | what the first screen does |
| 4 | Section-sequence shape | device order, section count, total viewport heights |
| 5 | Close pattern | how the last screen behaves and what the call to action sits in |
| 6 | Signature move | the bespoke interaction, in a phrase |

**Gate:** the planned page differs from every existing row on at least 4 of the 6 dimensions, checked against each row individually, not on average. Dimension 6 is free (unique by definition), so in practice three of the remaining five must differ; a build that changes only grammar and world fails. If the plan fails, change the plan, never the log. After shipping, append one row (plus the world), and note what it shares with earlier rows: the shared columns are what the next build must avoid. Rows are never edited or removed.

```markdown
| Build | Grammar | Nav treatment | Hero device | Section-sequence shape | Close pattern | Signature move | World |
|---|---|---|---|---|---|---|---|
```

## 5. Feeling curve and the peak

**Write the curve before the sections.** One line per section: the emotion, then the on-screen cause. A device name may appear only in the cause, second, because the feeling picks the device. Useful states: curiosity, recognition, unease, doubt, tension, awe, delight, relief, intimacy, confidence, resolve, calm. Every emotion is defined by what came before it (relief needs tension in front, awe needs quiet). Two adjacent sections with the same feeling mean one is filler; cut it now, before assets exist. When the curve and the journey beats disagree, the curve wins.

```
1  Recognition   their own kitchen counter at 7am, shot at eye height
2  Fatigue       the clutter held still while the copy names it
3  Delight       a wipe, and the frame is one cold can, condensation running
4  Trust         macro texture at a scale the eye cannot get in a shop
5  Appetite      the flavours travelling sideways, each landing whole
6  Resolve       everything stops: one can, one line, one place to buy it
```

**One designed peak (peak-end).** People remember one peak and the ending; the middle compresses into an impression. Name the peak in the brief as the sentence a visitor would tell a friend, with a before and an after. The peak gets, at the expense of other sections: the asset budget, the silence before it (a quieter section or an authored empty viewport), and the most scroll room (the largest span on the page by a visible margin). A page with three peaks has none; demote the competitors. The peak is defined by contrast with its own page: on a page of fast cuts, the one held frame is the loudest thing.

**The ending resolves and holds.** The divider collapses, the world lands at a place, the type falls to its quietest setting, the surface hands over an input. A close that fades to an empty stage or simply turns into a footer overwrites what the peak did.

**Tell-someone test.** Complete "it's the site where ___" with something that happened to the visitor, from their side ("you drag the letters of the logo apart and they snap back perfectly"), not a device name ("it has a scrub video"). The signature move usually lives inside this sentence; if the two point at different moments, merge them or cut the one that is not the peak. If the sentence is true of an earlier build in the registry, the page is not new yet.

**Being in it, not watching it.** One or two of these per page, never all: pointer parallax that moves the world rather than a card; detail that arrives only when the visitor holds still; scroll velocity shaping intensity (grain, blur, saturation); one second-person line at the emotional turn; a trace of where they have been. All gated to `(hover: hover) and (pointer: fine)` and off under reduced motion: a technique that exists only on desktop cannot carry the page's meaning.

**Pacing is emotional time.**

| Pacing | Reads as |
|---|---|
| short sections, hard cuts | adrenaline, pulse |
| a long pin with overlapping cues | held breath, pressure |
| an empty viewport before a reveal | silence before the drop |
| a slow settle mid-section, cue peaking on the settle | the shot landing |
| a fast cue with a long plateau | confidence, arrival |
| a slow ramp in | hesitation (use once; it is close to feeling broken) |

A continuous world holds one pace (a camera that changes speed between legs looks broken); there the peak is the single long leg. Compress the administrative parts (specs, logistics, FAQ) into natural flow. Author silence and record it in the brief, so verification can tell it from dead scroll. Eight to fourteen viewport heights is a pacing reference for longer cinematic pages, not a quota: editorial, gallery and working-surface grammars stay short when the journey is complete, and empty pinning to reach a length is a defect.

## 6. Score checks before building

- The grammar's bans hold, however well a banned device would have worked.
- Four or more distinct device families, never the same family twice in a row; fewer means the page has one idea.
- At most two scrubbed-media sections (the heaviest thing on the page).
- No two adjacent sections carry the same feeling.
- One peak with the largest span by a visible margin, and the section before it is quieter.
- Every section earns its scroll span; the section count and total length do not repeat an earlier build's band (dimension 4).

## 7. Layered hero contract

A dimensional hero is part of the baseline for this kind of page (depth table in [scroll-narrative.md](scroll-narrative.md#depth-layers)). Before requesting or cutting assets, write the contract:

| Plane | Asset | Independent movement | Contact and occlusion rule |
|---|---|---|---|
| far environment | clean background plate | smallest displacement | no duplicate of an extracted subject, no hole where it was |
| midground | landscape, architecture or a product surface | moderate | establishes scale and distance |
| focal subject | real product or genuine alpha cutout | deliberate travel or rotation | stays on its support (a foot on the rock, a wheel on the road) |
| near foreground | framing cutout or physical detail | strongest, still restrained | frames the subject, never covers key copy |
| atmosphere | light, mist, dust, only if the scene has it | slow and independent | separates planes without washing out the frame |
| type and controls | semantic HTML | stable or carefully staged | the full headline and the primary action stay readable |

- Several elements moving as one are one plane; depth needs visibly different rates, occlusion and near-far relationships. Write the opening, midpoint and exit in plain language before building.
- Inspect alpha for real: a checkerboard or white backdrop baked into an image is not transparency. Check cutout edges over light and dark backgrounds and through the motion.
- Load every hero layer before switching from the poster image, so a slow or failed layer never shows a partial scene or a ghost subject.
- Pointer response is additive on fine pointers only; touch, keyboard and reduced-motion visitors get a complete composition. Never request pointer lock or capture the cursor for parallax.
- For natural-flow (unpinned) progress, map motion across an intentional visible interval; dividing by `elementHeight - viewportHeight` when the two are equal causes a jump.
- A real-time 3D hero renders exact desktop and phone posters and is tested with WebGL unavailable; an unrelated stock image or a blank canvas is not a fallback (WebGL checklist in scroll-narrative.md).
- Art-direct the phone separately: crop, subject position, contact pivot, type size, layer order, travel and duration. Type may sit above the subject on a phone even when it passes behind it on desktop. Check a typical phone and a compact 360 x 640 viewport, and the intermediate states, not only the opening.

## 8. Refuse list

Scroll-page defaults that make a page read as machine-made. The brief's own words can earn any of them; reaching for one when the choice was free means nobody decided.

- A scroll cue: "scroll", an arrow, an animated mouse icon. The visitor is looking at the hero; they know.
- Section counters (`01 / 06`) unless the sequence itself is information the reader needs.
- An eyebrow above every section heading; at most one per three sections.
- Centred copy in every section; vary the anchor (lead, trail, centre, split).
- Decoration strips across the hero bottom (`BRAND. MOTION. SPATIAL.`), locale, time or weather strips unless the brand is about a place, tags overlaid on photos, version stamps.
- A hero that overflows the first viewport: headline at most two lines, subtext at most 20 words, the call to action visible without scrolling, at most four text elements in the hero.
- Text baked into an image; real, selectable markup always.
- Invented statistics in a counter: no real number, no counter.
- Audio on scrubbed media, or autoplaying audio at all; strip the track.
- A stylised clay or low-poly diorama as the default world when the brand is not genuinely illustrated.
- Div-built fake screenshots, dashboards or terminals (see the live-surface honesty rule).
- Editing a shared scroll engine or utility for one page's bespoke behaviour; bespoke code stays page-local.

Already owned elsewhere and not repeated here: no full-frame dark overlay, local scrims only ([scroll-narrative.md](scroll-narrative.md)); `transform` and `opacity` only, no `transition: all`, no `ease-in`, no `scale(0)`, hover gating ([tokens-and-recipes.md](tokens-and-recipes.md)); zero-offset glows, emoji as icons, shadows and contrast (`ui-craft-rules`); generic page patterns (the generic-pattern list in `ui-design-reviewer`).

## 9. Verify and report

- Capture every section at six scroll positions on desktop, phone and reduced motion ([scroll-narrative.md](scroll-narrative.md#verification-at-six-positions)); the automated pass is the `ui-design-reviewer` scroll audit. Read the contact sheet yourself: an automated pass proves frames advance, not that the composition is good. Tab through for focus order, including through any horizontal rail.
- **Feel check, cold:** scroll once at reading pace without rereading the brief, write one word per section for what you felt, then diff against the intended curve. Where they disagree, the page is wrong, not the brief. Then check: the peak is the largest visual change and holds the most scroll room; the section before it is quieter; the last screen can stand still with content on it. Two adjacent sections with the same word is the filler finding caught late.
- Headless browsers do not reproduce a phone's video decoder, autoplay policy, low-power mode or touch scrolling: report those as not verified on device until checked on hardware.
- **Report:** the grammar and why the other seven lost, the signature move, the fingerprint result against each registry row, the journey, the feeling curve and the peak, the feel-check diff and what changed, the score table, what was verified with captures and what was not, and whether the brief was self-authored. Then append the registry row.
