# Anti-defaults

Generated design clusters around a small set of looks and habits. None of them is wrong for every brief; they are wrong when they appear because nobody decided. The brief's own words can earn any item below except where marked as a hard ban. When an axis is free, do not spend that freedom on a default; when you catch yourself reaching for one, rewrite the element instead of softening it.

## The five clusters

1. **Warm paper and clay.** A cream background (near `#F4F1EA`), a high-contrast display serif, a terracotta or warm clay accent. The premium-consumer variant swaps in brass, ochre or oxblood accents with espresso near-black text.
2. **Dark and acid.** A near-black background with a single bright acid-green, vermilion or neon accent, often with glowing edges or a radial halo behind the hero.
3. **Broadsheet.** Hairline rules, zero border radius, dense newspaper columns, a tiny tracked monospace label system, an italic display serif reaching for editorial credibility.
4. **The SaaS card kit.** Content chopped into identical rounded cards, one radius on everything regardless of hierarchy, the same soft grey shadow under each, gradient washes as decoration, an indigo or violet accent nobody chose.
5. **Template chrome.** A tracked all-caps eyebrow above every heading, metadata joined with middle dots, labels built as "WORD, fragment", tinted near-black standing in for black, monospace for small data labels with no data reason, an arrow appended to every link and button.

The second-order trap: avoiding one cluster by jumping to its obvious opposite (fintech, so "terminal dark mode") is also a default now. The commit sheet's reflex check exists for this.

## Refuse list

**Page scaffolds**

- Same-size cards of icon plus heading plus two lines as the page structure. Cards are the lazy container; a card inside a card is always wrong.
- The hero-metric template: big number, small label, supporting stats, gradient accent. Three big numbers under the hero are the template counting, not the product.
- A kicker or eyebrow above a heading. Hard ban as a default: the heading carries its own weight. If the brief explicitly wants one, cap it per the preflight counts and state the trade-off once.
- Section numbers (01 / 02 / 03) unless the content is a real sequence the reader needs.
- Cookie-cutter rhythm: hero, three features, testimonials, pricing, CTA, every section the same height.
- The default hero: headline left, screenshot right, two buttons ("Get started", "Learn more"). Name the outcome the click buys.
- A modal for a task that needs neither interruption nor protected focus.

**Surface habits**

- Loaded symbols never serve as decoration. A subject's world does not license emblems tied to militarism, supremacy or hate movements (the rays of the Rising Sun flag, the Confederate battle flag, Nazi-era insignia and their stylised variants) as motif, badge or ornament; reach for that world's neutral forms instead. Content that documents such a symbol as fact stays as it is.
- Gradient text. Emphasis comes from weight or size.
- Glass and blur as decoration rather than a specific depth effect.
- A coloured `border-left` or `border-right` above 1 px on cards, list items, callouts or alerts. Use a full border, a background tint, a leading icon or nothing.
- Hard offset block shadows outside a world that is genuinely neobrutalist. Depth has an offset and a soft blur; a zero-offset coloured halo is decoration.
- Purple-to-blue gradients, or an indigo/violet accent that was not chosen for the brand.
- Sparklines, progress rings, fake avatars and rounded rectangles standing in for content.
- Monospace as a costume for "technical" rather than for code, data or measurement.
- A system face as the display voice of a page that owns its look, or the closest installed font standing in for the approved lettering. The most common defaults (for example Inter, Roboto, Arial, or `system-ui` as the display face) signal that the decision was skipped; several remain fine as body or UI text on Operate and Read surfaces when the proposal says so.
- Unicode glyphs or emoji standing in for an icon system. Icons come from one real library or authored SVG, in one stroke weight.
- Illustrations built from CSS shapes or generated SVG doodles standing in for an asset. Produce or license the asset, or ship none.
- Div-built fake screenshots, fake browser bars, fake terminal windows. Use a real screenshot in a `<figure>`, a real component preview, or nothing.
- More than one marquee per page; an infinitely scrolling logo strip.
- Decorative status dots on every row, link or badge. A dot only for real semantic state.
- Scroll cues ("scroll to explore", animated mouse icons) and version stamps in marketing heroes.
- Light or dark picked by category. Pick it from the use scene.
- Ink and paper picked by reflex: pure `#000000` and `#FFFFFF` where depth matters, or the generic near-black (`#0B0B0B`, `#111`) every generated page uses. Derive off-black and off-white from the palette's own hue and record them as tokens.

**Typography tells**

- Accenting one word in a headline with italic, bold or a different colour, especially by injecting a second family.
- All-caps labels everywhere; unnecessary labels above content.
- Headings within one step of body size. Pick a scale and let levels differ by more than weight.
- Display type past 6rem on a page that is not a poster.

**Content honesty**

- Invented metrics, testimonials, logos, customer counts, scarcity counters or countdowns. Use real data, a labelled placeholder ("metric to confirm"), or a different structure.
- Fake precision (`92%`, `4.1x`) the product does not claim.
- Only the happy path designed. Empty, loading, error and long-content states are part of the component (`ui-craft-rules`).

## Ten-tell diagnostic

Before polishing or repairing an existing artifact, score it and write a short report first. Diagnosing and fixing in one breath fails, because the prior outweighs the instruction and the same mistake comes back in a new colour.

| # | Tell | Repair register |
|---|---|---|
| 1 | Tech gradient: glossy blue/violet gradient on everything | recolour |
| 2 | Generic accent: indigo or violet nobody chose | recolour |
| 3 | Feature-tile grid: icon, heading, sentence, times three, equal weight | re-layout |
| 4 | Accent rail: coloured left strip on cards | remove decoration, use real hierarchy |
| 5 | Unearned blur: glass with no depth system behind it | remove decoration |
| 6 | Monument stat: oversized numbers filling space meant for product story | remove decoration |
| 7 | Icon topper: rounded-square icon centred above every heading | remove decoration |
| 8 | Centre stack: everything centred because no composition was committed | re-layout |
| 9 | Default type: a default face used because it was there | re-typeset |
| 10 | Wrong surface: composition does not match the surface archetype | re-layout (root cause of most others) |

- Score out of 10 (10 is maximum slop), list which tells fired, and treat the list as a map of where to spend effort, not as a to-do list.
- Compositional tells (3, 8, 10) need re-layout and a fresh look at the surface choice; do not recolour them away. Tells 1, 2, 9 are genuinely palette and type problems. Tells 4 to 7 need the decoration removed and replaced with scale, weight and spacing.
- Re-score after repairing. Do not declare done while any compositional tell still fires.

## Mechanical preflight counts

These are counted, not judged. `scripts/page_preflight.py` automates the ones that can be read from markup; count the rest on the rendered page.

| Check | Rule | Automated |
|---|---|---|
| Eyebrow ceiling | Eyebrows (small tracked uppercase labels above headings) at most ceil(sections / 3), hero counts as one; any eyebrow at all is a warning because it is a default | partly (class names) |
| Duplicate CTA intent | One label per intent across nav, hero and footer: "Get in touch", "Contact us", "Let's talk", "Start a project" are one intent; so are "Get started", "Sign up free", "Try free" | yes |
| Zigzag cap | At most two consecutive image-plus-text split sections; the third is a fail | no |
| Layout family repetition | A layout family (three image cards, split text-image, full-width quote) appears at most once; a page of 8 sections uses at least 4 families | no |
| Hero stack | At most four text elements in the hero: optional eyebrow or brand strip, headline (two lines max at desktop), subtext (20 words max), CTAs (one primary, one secondary); hero fits the first viewport | no |
| CTA wrap | No CTA label wraps at desktop; shorten to three words or widen | no |
| Navigation | One line at 1024 px, height 80 px or less (64 to 72 default) | no |
| Marquee | At most one per page | no |
| Bento | Exactly as many cells as content items; at least two cells with real visual variation | no |
| Theme lock | One theme for the whole page; no section flips to the inverted theme unless it is the one deliberate device | no |
| Colour lock | One accent, used identically across all sections | partly (raw colour literals) |
| Shape lock | One radius system, or a written rule ("buttons pill, cards 16 px, inputs 8 px") followed everywhere | no |
| Section numbering | No `01 /`, `001 ·` style labels unless the content is a sequence | yes (warning) |
| Gradient text, side-stripe borders, `transition: all` | Refuse list items with a code signature | yes |

If a count fails, fix the page before delivering; if the brief demands the pattern, record the exception in Known Gaps with the brief's words.
