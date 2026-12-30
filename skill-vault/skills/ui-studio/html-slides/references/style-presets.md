# Style presets

Pick a direction from the content's mood, then change the token VALUES in `assets/deck-template.html` (`--paper`, `--ink`, `--night`, `--accent`, `--serif`, `--sans`). Keep exactly one accent color. Abstract geometry beats illustration; never invent logos or screenshots.

## Mood to preset

| Mood | Presets |
|---|---|
| Impressed, confident | Bold Signal, Electric Studio, Dark Botanical |
| Energized | Creative Voltage, Neon Cyber, Split Pastel |
| Calm, focused | Notebook Tabs, Paper and Ink, Swiss Modern |
| Inspired, moved | Dark Botanical, Vintage Editorial, Pastel Geometry |

## Catalog

| Preset | Vibe and best for | Fonts | Palette | Signature |
|---|---|---|---|---|
| Bold Signal | Confident, keynote; pitches, launches | Archivo Black + Space Grotesk | charcoal, hot orange card, white | oversized section numbers, high-contrast card on dark |
| Electric Studio | Clean, agency; client reviews | Manrope | black, white, cobalt | two-panel split, sharp alignment |
| Creative Voltage | Energetic, retro-modern; creative studios | Syne + Space Mono | electric blue, neon yellow, navy | halftone texture, badges |
| Dark Botanical | Elegant, premium; luxury, narrative | Cormorant + IBM Plex Sans | near-black, ivory, blush, gold | blurred abstract circles, fine rules |
| Notebook Tabs | Editorial, tactile; reports, reviews | Bodoni Moda + DM Sans | cream paper on charcoal, pastel tabs | paper sheet, colored side tabs |
| Pastel Geometry | Friendly; product overviews, onboarding | Plus Jakarta Sans | pale blue, cream, pink, mint, lavender | vertical pills, rounded cards |
| Split Pastel | Playful; agency intros, workshops | Outfit | peach and lavender split, mint | split backdrop, rounded tags |
| Vintage Editorial | Witty, personal; opinion talks | Fraunces + Work Sans | cream, charcoal, dusty warm | geometric accents, bordered callouts |
| Neon Cyber | Futuristic; AI, infra, dev tools | Clash Display + Satoshi | midnight navy, cyan, magenta | glow, grids, data-radar |
| Terminal Green | Developer; APIs, CLIs | JetBrains Mono | dark gray, terminal green | scan lines, command-line framing |
| Swiss Modern | Minimal, data-forward; strategy, analytics | Archivo + Nunito | white, black, signal red | visible grid, asymmetry |
| Paper and Ink | Literary; essays, manifesto decks | Cormorant Garamond + Source Serif | warm cream, charcoal, crimson | pull quotes, drop caps, rules |

Fonts load from a web font service only when network is acceptable; the template falls back to system stacks, so the deck stays offline-safe.

## Measurable invariants (use as acceptance checks)

Swiss international: square corners everywhere (`border-radius: 0`), 1px hairline borders, no shadows, gradients or blur, a 16-column grid (`grid-template-columns: repeat(16, 1fr)`), one saturated accent (blue `#002fa7`, lemon `#ffd500`, neon green `#c5e803` or safety orange `#ff6b35`; on yellow or green accents text must be black), extreme size contrast (display type huge, body 14 to 16 px at design size, labels 11 px uppercase tracked), and bar or column heights proportional to the real data.

Editorial paper and ink: warm paper (`#f1efea` family) with near-black ink, a tinted second paper for panels, `font-variant-numeric: tabular-nums` on numbers, and an overview grid on a key (the template uses `G`).

## Motion feel

| Feeling | Direction |
|---|---|
| Dramatic | slow fades, large scale-ins |
| Techy | glow, grid motion |
| Playful | springy easing, rounded shapes |
| Corporate | subtle 200 to 300 ms transitions |
| Calm | very restrained, whitespace first |

Respect `prefers-reduced-motion` (the template does). When animating layered scenes, hide inactive layers with `opacity: 0; visibility: hidden; pointer-events: none` together; `opacity` alone leaves an invisible layer that swallows clicks. Derive media-linked visuals from the media element's `currentTime`, not from a separate timer.

## Anti-patterns

- Purple gradients, generic startup templates, system-font decks with no intent.
- Emoji as icons; icons beside every heading; decoration that says nothing.
- Hand-drawn SVG faces or scenes; honest placeholders beat bad artwork.
- Uniform dark-gray plus neon glow.
- Real brand assets must come from the user; do not fake them.
- One detail at 120 percent, the rest at 80: selective precision.
