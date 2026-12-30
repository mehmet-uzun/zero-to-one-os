# Filling a template deck

## Placeholder kinds

| Kind | How to recognise | Action |
|---|---|---|
| Instruction box | bright fill, guidance text such as "Insert X here" | delete the whole shape, build real content with production formatting |
| Layout placeholder | part of the layout or master, neutral theme colours, "Click to add text" | keep the shape, replace only its text |

If unsure, add an empty slide from the same layout: layout placeholders persist, instruction boxes do not. Do not keep an instruction box's colours (light text on a bright fill) for real content: body text is dark on light unless the template says otherwise.

## Workflow

1. Back up the template before any edit (`name_backup.pptx`); direct XML edits can corrupt the file.
2. Read it: `markitdown template.pptx`, then a labelled grid `python scripts/thumbnail.py template.pptx template-thumbs`. Write a short inventory (slide index, layout, purpose, image slots). Slides are 0-indexed in the scripts.
3. Match layout to content: two columns only for exactly two items, three for three, image layouts only with real images, quote layouts only for attributed quotes. Never choose a layout with more placeholders than you have content.
4. Structural work first, content last: duplicate (`add_slide.py`, or `pptx_edit.py --duplicate-slide` for slides without charts), reorder and delete slides, run `clean.py`, then fill text.
5. Fill text, two routes:
   - Tokens: `python scripts/pptx_from_template.py tpl.pptx out.pptx --values values.json` replaces `{{token}}` everywhere (slides, tables, notes).
   - Shape by shape: `python scripts/inventory.py working.pptx inventory.json` (text shapes in visual order with position, paragraph formatting, overflow and overlap estimates), edit a copy into `replacements.json` adding `"paragraphs"` per shape, then `python scripts/replace.py working.pptx replacements.json out.pptx`. Every inventory shape not given `"paragraphs"` is cleared; unknown shapes abort the run; the run fails if overflow gets worse. Include original paragraph properties, not just text. With `"bullet": true` give `level` and omit bullet symbols.
6. Template slots are not source items: with 4 slots and 3 items delete the 4th slot's whole group (image and text), then look for orphaned visuals.
7. One `<a:p>` per list item; copy a sibling `<a:pPr>`; bold titles, headers and inline labels (`Status:`); let bullets inherit from the layout.
8. Parse XML with `defusedxml.minidom`; round-tripping through `xml.etree` rewrites namespace prefixes and corrupts the deck.

## Quality gates

- Real table objects, never pipe or tab separated text; real shapes for arrows, never text arrows.
- Same-level boxes use identical font sizes; at most 6-7 bullets of 2 lines per box; no orphan words.
- Contrast is sufficient on every background; nothing outside the slide edges; chart or table fills its area.
- Superscript note numbers have matching Notes entries; sources in a footnote line.
- No `[bracket]` or "lorem" leftovers: `markitdown out.pptx | grep -iE "\bx{3,}\b|lorem|ipsum|\bTODO|\[insert"`.
- Missing logo or data: flag it in the delivery note, do not invent it.
- Same figure identical on every slide where it appears.
- Verify, fix, re-verify at most 3 rounds; then deliver with an explicit list of what could not be resolved.
- Headless rendering is not PowerPoint: say "validated with LibreOffice; review in PowerPoint before distribution".

## Production decks (spec first)

For a deck built from a brief: keep a layout spec (inches, z-order, styles, reading order, source references), the build script, a source manifest and the audit reports together with the .pptx. Reference decks are read-only: extract design signals, never copy or mutate their slides. Never use a full-slide image as meaningful slide content; titles, labels, metrics, tables and diagrams stay native objects. Do not invent brand, licence or accessibility facts; state the gap. A documented exception to a rule records slide id, object id, owner, reason and review date.
