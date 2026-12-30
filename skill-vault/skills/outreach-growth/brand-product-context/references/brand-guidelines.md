# Brand guidelines module (optional)

Use this to document a brand system for contractors, or to audit an asset against an existing one. Before any visual decision the foundation must exist; take it from the context file and, if present, the discovery brandbook.

First ask: are we **applying** existing guidelines or **creating** new ones? What is the output format (digital, print, presentation, social)? Which assets exist (logo files, color codes, fonts)? What specific inconsistency are we fixing?

## Seven dimensions

### 1. Foundation

| Element | Definition |
|---|---|
| Mission | Why the company exists beyond making money |
| Vision | The future state it works toward |
| Values | 3-5 principles that drive decisions |
| Positioning | What it is, for whom, against which alternative (from the context file) |
| Personality | Adjectives that guide tone |

A visual identity without a foundation is decoration.

### 2. Color system

- Primary palette (2-3): one dominant neutral, one strong brand color, one supporting color.
- Accent palette (2-4): emphasis, CTAs, states; used sparingly.
- Document: CTA color versus informational link color, approved background combinations, colors that never appear together, dark mode equivalents.
- Give each color hex, RGB, and for print CMYK (and a spot color reference if the brand uses one).
- Accessibility (WCAG AA): normal text below 18pt needs 4.5:1 contrast, large text 3:1, UI components 3:1 against adjacent colors.

### 3. Typography

| Role | Font | Size range | Weight | Line height |
|---|---|---|---|---|
| Display | | 40pt+ | Bold | 1.1 |
| H1 | | 28-40pt | SemiBold | 1.15 |
| H2 | | 22-28pt | SemiBold | 1.2 |
| H3 | | 18-22pt | Medium | 1.25 |
| Body | | 15-18pt | Regular | 1.5-1.6 |
| Caption | | 12-14pt | Regular | 1.4 |
| Label / UI | | 11-13pt | Medium | 1.2 |

At most two typeface families, available in all needed weights, readable at small screen sizes, licensed for every intended use (web, print, app). Minimum body size 16px on web.

### 4. Logo system

Variations: primary, inverted, monochrome, mark only, horizontal and stacked. Rules: minimum size (px and mm), clear space formula, approved backgrounds, prohibited changes (stretching, recoloring, shadows, gradients, outlines, rotation), co-branding sizing and spacing.

### 5. Imagery

| Dimension | Guideline |
|---|---|
| People | Authentic and action-oriented, not posed stock |
| Lighting | Clean and directional |
| Color treatment | Aligned to the palette; tint or desaturate if needed |
| Subjects | Consistent with values and positioning |

Illustration: flat or 3D, line or filled, abstract or representational; palette limit; stroke weight and corner radius. Keep a short do and don't list per brand.

### 6. Voice and tone matrix

Voice stays constant; tone adapts. Define 4-6 voice attributes as "what it means / what it is not" (for example: Direct: say what you mean, no filler / not blunt or dismissive). Then a tone matrix by context: error messages, marketing headlines, legal, support, social, executive communication. Words to use and avoid. For a sample-based voice fingerprint use `writing-voice-profile`.

### 7. Application

- Web: palette backgrounds, accent for CTAs, heading font for H1-H3.
- Email: inline styles, web-safe fallbacks, logo as a linked image.
- Social: platform safe zones, brand colors dominant, minimal text on images.
- Print: CMYK values only, 3mm bleed, critical content 5mm from trim, proof against the color reference before a bulk run.
- Presentations: embed or substitute custom fonts in shared files.

## Quick audit checklist

Run before giving any subjective design feedback:

- [ ] Colors match the approved palette (no off-brand variations)
- [ ] Correct typeface and weight
- [ ] Logo has clear space and is an approved variation
- [ ] Body text meets minimum size and contrast
- [ ] Imagery matches the style rules
- [ ] Tone matches the voice attributes
- [ ] No prohibited uses (logo effects, wrong accent color)
- [ ] Co-branding follows partner logo rules

Be specific in findings: name the exact color code, font weight and measurement, not "feels off".

## Mini-guide output

Saved as `.agents/brand-guide-mini.md` when requested. Quality bar: a contractor who has never worked with the brand can produce on-brand work from this file alone.

```markdown
# Acme Brand Mini-Guide (vN, YYYY-MM-DD)

## Foundation
Mission / positioning sentence / 3-5 values / personality adjectives

## Colors
| Name | Hex | RGB | CMYK | Use | Do not |

## Typography
| Role | Font | Fallback | Size | Weight | Line height |

## Logo
Variations, minimum size, clear space, prohibited uses

## Imagery
Style, subjects, do / don't (3 each)

## Voice and tone
Voice attributes (means / is not), tone by context, words to use / avoid

## Checklist before delivery
(the quick audit checklist)
```
