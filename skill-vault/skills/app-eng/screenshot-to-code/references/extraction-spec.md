# Extraction spec

Fill this before writing code. Copy it to the project (for example `design/ref/<page>-spec.md`) and keep it next to the reference images. Values are CSS px after dividing by the device scale.

## Header

```
Reference:   ref/home-hero.png (2880 x 1620 image px), scale 2 -> 1440 x 810 CSS px
Shows:       full page | section: hero | component: pricing card
Target:      <stack, styling method, token file>
Fonts:       identified: <family> | candidates: <family A, family B> | unidentified
Owner content: copy and images supplied by <owner> | placeholder until supplied
```

## Per section

```
Section:     Hero (1 of 6)
Purpose:     first impression; primary action is "Start a trial"
Priority:    1 headline, 2 product image, 3 primary CTA, 4 supporting line
Text (verbatim, line breaks as shown):
  H1:  "Plan the week / in ten minutes"        (2 lines, break after "week")
  Sub: "Shared lists that stay in sync on every device."
  CTA: "Start a trial" (primary), "See pricing" (text link)
Type:
  H1   about 72 px, weight bold-ish (700?), tight tracking, line height about 1.0, serif display
  Sub  about 20 px, regular, line height about 1.5, sans
  CTA  about 16 px, medium
Spacing (CSS px):
  container max about 1200, side gutter 48
  H1 -> sub 24, sub -> CTA row 40, CTA gap 24
  section top 120, bottom 136
Grid/alignment: 7/5 split, text left-aligned, image bleeds right edge
Components:
  Primary button: height 48, radius 999 (pill), filled accent, no border, label white
  Text link: underline offset 4, accent color
Colors (ref_palette.py, region of this section):
  #f4efe6 70 % background, #1c1c1c 20 % text, #d9480f 10 % accent
Media: product image in a 4:3 frame, radius 24, soft shadow tinted warm
States shown: none (hover inferred from button style)
Unclear: weight of H1 (700 or 800), whether the image frame has a 1 px border
```

## Measuring distances

1. Open the image in any viewer that shows pixel coordinates, or crop candidate regions with `ref_palette.py --region` to confirm where a color block starts and ends.
2. Measure from edge to edge of visible ink (text cap height, button edge), not from text bounding boxes you cannot see.
3. Divide by the scale. Round to the nearest 2 px, then compare with the project's spacing scale.
4. Record ratios when absolute values are uncertain (for example "bottom padding about 1.1 x top").

## Typography clues

- Line count and break points are the strongest constraint: match them at the reference width first, then tune size.
- Relative size is more reliable than absolute: note "H1 is about 3.5 x body".
- Serif or sans, contrast between strokes, x-height (tall or short), and letter width narrow the family. If unsure, list two candidates and pick the one that reproduces the line breaks.

## Drift checklist (run before claiming a match)

- [ ] Section order identical.
- [ ] Headline and subheadline break at the same words at the reference width.
- [ ] Spacing between groups at least as generous as the reference; nothing compressed to a default scale.
- [ ] No container, card, border or background added around content that sits open in the reference.
- [ ] No badges, pills, eyebrow labels or decorative metadata the reference does not show.
- [ ] CTA count, labels and hierarchy (filled, outline, link) identical.
- [ ] Colors from measurement, not from a framework palette.
- [ ] Image frames keep the reference aspect ratios.
- [ ] Inferred breakpoints and states marked `<!-- inferred: ... -->`.

## When the reference is generated

Generating the reference is optional and paid. If used:

- One image per section, large enough to read every label; complex sections get an extra close-up.
- A section that comes out unclear is regenerated as a fresh standalone image in the same design language (palette, type mood, radius, button style), not cropped out of a larger board.
- Generated text is a draft: the owner confirms copy before it ships.
- Generated images are design references; product images and photos used on the site need their own source and rights.
