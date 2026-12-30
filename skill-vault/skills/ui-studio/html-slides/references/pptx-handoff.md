# Editable PPTX needs

The HTML deck is the source of truth. If someone must edit the text in PowerPoint, use the pptx skill for the file; do not bend the HTML design for it. If an HTML-to-PPTX converter will be used anyway, author for it from the first slide:

1. Fixed page size with the PowerPoint wide geometry (960 x 540 pt).
2. All text inside `p`, `h1` to `h6`, `ul`, `ol`; no bare text in `div`, no `span` as the main carrier, no text in `::before` or `::after`.
3. No background, border or shadow on `p` or `h*` themselves; wrap them in a `div`.
4. No CSS gradients, no `background-image` on divs (use `img`), no web components, no complex decorative SVG.

State plainly that this trades away visual freedom.

## Converting a .pptx to an HTML deck

1. `python3 scripts/extract_pptx.py in.pptx out/` writes `extracted-slides.json` (title, text, images, notes per slide) and `out/assets/`.
2. Keep slide order, notes and assets; rewrite titles as conclusions (see the deck-storyline method).
3. Build with `scripts/md_to_deck.py` or hand-author with `references/layouts.md`.
