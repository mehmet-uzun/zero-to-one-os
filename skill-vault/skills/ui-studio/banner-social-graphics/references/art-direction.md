# Art direction and layout rules

Pick 2-3 complementary directions per brief and state, for each, how it serves the graphic's purpose. Apply only brand rules the user supplied or verified; never invent a brand palette, logo treatment or typeface.

## 22 art-direction styles

| # | Style | Best for | Key elements |
|---|---|---|---|
| 1 | Minimalist | SaaS, tech, luxury | White space dominant, one focal element, 1-2 colors, clean sans-serif |
| 2 | Bold typography | Announcements, quotes | Type is the design; oversized, expressive letterforms fill the canvas |
| 3 | Gradient / color wash | Modern brands, apps | Smooth transitions, mesh gradients, chromatic blends |
| 4 | Photo-based | Lifestyle, e-commerce | Full-bleed photography with a text overlay |
| 5 | Illustrated / hand-drawn | Education, craft, health | Custom illustration, bespoke icons, artisan feel |
| 6 | Geometric / abstract | Tech, fintech | Shapes, lines, grids as the main visual |
| 7 | Retro / vintage | Food and drink, craft | Distressed textures, muted palette, serif type, halftone dots |
| 8 | Glassmorphism | SaaS, apps | Frosted panels, background blur, subtle border glow |
| 9 | 3D / sculptural | Product, tech | Rendered objects, depth, shadows; product-centric |
| 10 | Neon / cyberpunk | Gaming, events | Dark background, glowing accents, high contrast |
| 11 | Duotone | Creative, editorial | Two-color photo treatment, strong color overlay |
| 12 | Editorial / magazine | Media, luxury | Grid-heavy layout, pull quotes, journalistic composition |
| 13 | Collage / mixed media | Fashion, culture | Cut-paper textures, photo cut-outs, layered elements |
| 14 | Retro futurism | Launches, tech culture | Space-age nostalgia, chrome, optimistic gradients |
| 15 | Expressive / anti-design | Youth, culture, events | Deliberately chaotic layout, mixed fonts, "wrong" composition |
| 16 | Digi-cute | Consumer apps, communities | Rounded shapes, pastel gradients, pixel art, playful characters |
| 17 | Tactile / sensory | Consumer products | Puffy or squishy textures, hyper-real materials, embossed feel |
| 18 | Data / infographic | B2B, reports | Statistic as hero, charts, numbers front and center |
| 19 | Dark mode / moody | Premium, developer tools | Near-black background, rich jewel tones, high contrast |
| 20 | Flat / solid color | Utilities, onboarding | Single background color, clean icons, no gradients |
| 21 | Nature / organic | Sustainability, wellness | Earthy tones, botanical motifs |
| 22 | Motion-ready / kinetic | Animated placements | Layered elements designed to animate or loop |

Soft carousel cards (knowledge posts) usually take low-saturation palettes, rounded elements and generous white space; see [carousel-cards.md](carousel-cards.md).

## Visual hierarchy: 3-zone rule

- **Top:** logo or main value proposition.
- **Middle:** supporting message and visual.
- **Bottom:** CTA (button, short URL or QR code).
- One focal point and one clear reading path; test it by viewing the export at 50% size.

## CTA

- One CTA per graphic, high contrast against its background.
- Bottom-right terminal area by default (end of the reading path).
- At least 44 px tall so it remains a credible tap target on mobile.
- Action verb first: "Get", "Start", "Download", "Join", "Claim".

## Typography

| Element | Banner minimum | Social at 1080 px wide |
|---|---|---|
| Headline | 32 px | 48 px, bold or black |
| Subheadline | - | 32 px, semibold |
| Body | 16 px | 24 px |
| Caption | - | 18 px |
| CTA | - | 28 px, bold |

- At most 2 typefaces per graphic.
- Ads: at most about 7 words per line and 3 lines.
- Contrast at least 4.5:1 for text (3:1 only for large text); measure with `scripts/graphic_guard.py contrast`. For text over a photo or gradient, sample the lightest and darkest spots behind the text and pass each as `--bg`; add a scrim if the worst one fails.
- Check both dark and light app themes for graphics that sit on platform chrome.

## Text-to-image ratio

- Ads: text under about 20% of the area; some ad platforms reduce delivery for text-heavy images.
- Social covers: about 60/40 image to text.
- Print viewed at distance: 70 pt+ headlines for 3-5 m.

## Choosing the visual source

| Need | Use |
|---|---|
| Real product UI | Real screenshots at 2x in a device or browser frame; image models hallucinate interfaces |
| Brand-exact layout, many sizes | HTML/CSS template per size (this method) |
| Original mood or hero background | Generated, text-free background via `image-generate-edit` at the target ratio |
| Generic business or lifestyle scene, speed matters | Licensed stock photo; record the license |
| Logo, icon set | `logo-icon-identity`; never generate a logo inside a banner |

Generated background prompt rule: "No text, letters, numbers, punctuation, labels or UI anywhere." Headline, copy and CTA stay in HTML so they remain editable, accessible and correctly spelled.

## Optional reference research

If browsing is available and allowed, collect 3-5 composition references per direction with queries like `[purpose] banner design [style]`, `[platform] cover design inspiration`, `creative banner layout [industry]`. Use them for composition only; never copy another brand's artwork.
