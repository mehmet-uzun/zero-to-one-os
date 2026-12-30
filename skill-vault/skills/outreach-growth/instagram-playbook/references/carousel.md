# Carousel route

Carousels are the highest-dwell grid format: a swipe is an interaction and a scroll is not. They can also be shown again from a later slide to someone who did not engage the first time (third-party observation), so slide two must stand alone too. The format rewards one idea broken into steps and punishes a caption cut into pieces.

## Carousel, Reel or neither
- Carousel: the idea has sequence and needs re-reading (steps, a framework with parts, a before and after, a list worth a screenshot).
- Reel: the idea has motion, a face, or a payoff that must be seen happening.
- One claim only: neither; it is a Reel hook. Say so and hand it to the reel route.

## Structure: 6-10 slides
The cap is 20 and 20 is a book nobody finishes; under 5 the swipe never starts.

| Slide | Job | Rule |
|---|---|---|
| 1 Cover | The hook | Six words or fewer, legible at grid thumbnail size, one line of promise under it |
| 2 Stake | Why it matters | One sentence; also a second cover, so it cannot be setup |
| 3 to N | One idea each | Headline of 3-7 words, at most 25 words under it; a paragraph means two slides |
| N+1 Recap | The screenshot slide | The whole thing as a list, readable with no context; sends are the strongest signal a post earns |
| Last | One action | Save, comment a keyword, or follow |

## Slide copy rules
- The cover is most of the result: six words, big. Nothing later saves a cover nobody swipes.
- Grid crop: build at 1080x1350 (4:5) and keep cover text clear of the outer 120 px on every side; the profile grid crop has changed before and this margin survives it.
- Number the slides (3/8); completion rises when the end is visible.
- The handle small in a bottom corner of every slide; screenshots travel without the account.
- Alt text on every slide, at minimum on the cover.

## Building the files
JPEG or PNG at 1080x1350, up to 20 items. Visuals go through the design stage: the design hub (`frontend-ui/design-direction-hub`) picks the direction, `banner-social-graphics` builds editable text cards (HTML to image), `image-generate-edit` or `licensed-image-sourcing` supply imagery with license or generator recorded. One accent colour, type no smaller than 32 px (read on a phone at about a third of real size), and the project's brand system when one exists; never an invented palette.

## Output and order
1. Slide copy as a numbered list in `<item>/slides.md`, readable in ten seconds and approved before anything is rendered; framework choice from `social-post-writing/references/formats-and-carousels.md`.
2. The caption (job B in the caption route): the cover used its six words, so the caption does real work.
3. One AI-pattern pass on slides and caption.
4. Files after the copy is approved; each slide becomes an `assets[]` entry with `type: carousel-slide`, `order`, `alt_text`, source and license or generator.

```
CAROUSEL  8 slides
1 COVER  THE $6,400 CLAUSE / One line now in every contract.
2 STAKE  We delivered, they signed off, then asked for the deposit back.
...
7 RECAP  All four lines, in order.
8 CTA    Save this for your next contract.
Caption: job B, hook in line 1, one ask, 3 tags.
```
