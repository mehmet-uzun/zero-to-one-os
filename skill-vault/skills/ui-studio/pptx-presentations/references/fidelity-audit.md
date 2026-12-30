# Geometry audit and HTML-to-PPTX fidelity

A python-pptx export pinned at hand-picked coordinates works for the slide it was tested on and drifts on every other. This reference covers a repeatable audit and the layout discipline that stops the drift. It needs only `python-pptx`.

## Audit steps

1. Dump ground truth: `python scripts/extract_pptx.py deck.pptx -o dump.json` (every shape's text, position and size in inches, per-run font, size, bold, italic, colour). Trust the dump, not the export script's intent.
2. If there is a source HTML deck, list its slides and note per slide: theme, header row, eyebrow, headline, body blocks, footer, and every `em`/`i` span (italic is the silent regression). Map HTML slides to PPTX slides by position.
3. Build the audit table (slide, issue, severity) and name the 2-3 systemic causes.
4. Re-export with the discipline below.
5. Gate: `python scripts/verify_layout.py deck.pptx` must report 0 violations. It exits 1 on any. The rail (slide height minus 0.80 inch) and the footer zone (slide height minus 0.70 inch) follow the file's own canvas; override with `--content-max-y` and `--footer-zone-top`, and pass `--canvas-w` and `--canvas-h` to also fail on an unexpected slide size.

Severity: critical (cropped, invisible, footer overlap, off-canvas; must fix), high (hierarchy broken, hero not centred; should fix), medium (italic lost, font fallback, colour drift; fix this pass), low (sub-pixel spacing; note).

Report: audit table, root causes, fix list, verification line ("0 rail violations across N slides"), absolute output path.

## Rails and cursor flow

Define once per deck (16:9 inches): content max Y 6.70, footer top 6.85, margins 0.5-0.6, canvas 13.333 x 7.5. Nothing in the content area may cross the content rail. Never fix an overflow by raising the rail.

```python
class Cursor:
    def __init__(self, y, cap):
        self.y, self.cap = y, cap
    def take(self, h, gap=0.12):
        top = self.y
        self.y = top + h + gap
        if self.y > self.cap:
            raise OverflowError(f"cursor {self.y} exceeds rail {self.cap}")
        return top
```

Each block takes its height from the cursor in reading order, so overflow becomes a loud build error. If it raises: tighten a box that is taller than its text, trim a gap, or split the slide.

Hero slides (cover, chapter, big quote) are centred by budget: list `(height, gap_after)` per block, `y_start = (canvas_h - sum(h+g)) / 2`, cap at canvas bottom minus footer and 0.2.

Footer and header rows are pinned at their own rails, never advanced by the cursor. Tight boxes: height = lines x line height + about 0.05 inch; oversized boxes still intrude visually when they carry fill or borders. `MSO_AUTO_SIZE.SHAPE_TO_FIT_TEXT` then read `shape.height` for the real height. Always set the font family explicitly; never let python-pptx pick.

Line-height gap at 14 pt body: Latin 0.12; Latin with extended diacritics 0.14; CJK 0.14-0.16; Indic and Thai-family scripts 0.16-0.18; Arabic and Hebrew 0.13. Take the maximum in a mixed-script deck.

Footer-zone heuristic in `verify_layout.py`: a shape is exempt from the rail if its name contains footer, foot, chrome, page or pagination, or its top is at or below the footer-zone threshold; name shapes semantically.

## Font discipline (what geometry cannot see)

1. Map each source style to the same font family; read the CSS `font-family`, do not guess by class name.
2. Declared families must be installed on the rendering machine (`fc-list | grep -i name`).
3. Variable fonts (one `Name[wght].ttf`) often fail to match in PowerPoint and fall back; use static families.
4. Runs have three typeface slots: `a:latin` (Latin, Cyrillic, Greek), `a:ea` (CJK), `a:cs` (Arabic, Hebrew, Indic, Thai). A missing `a:ea` or `a:cs` slot lets PowerPoint pick an OS default. Audit with `unzip -p deck.pptx 'ppt/slides/*.xml' | grep -oE 'typeface="[^"]+"' | sort -u`; only design-system fonts should appear.
5. Italic is a Latin, Cyrillic and Greek feature. CJK, Arabic, Hebrew, Indic, Thai, Lao and Khmer have no italic tradition; forcing italic produces a synthesised slant. Split mixed runs at script boundaries so italic applies only to the right run, and signal emphasis on other scripts with colour or weight. For right-to-left runs set `a:cs` and `<a:rtl val="1"/>` on the paragraph properties.
6. Display faces often lack Cyrillic, Greek or Vietnamese glyphs and fall back mid-paragraph; check coverage (`fc-query -f '%{charset}\n' file`).

Checklist after re-export: mapping, presence, no variable-font traps, typeface grep clean, no italic on no-italic scripts. If the type still looks wrong, ask for a screenshot of the specific glyph.

## Limits

Geometry checks miss correct positions with wrong rendering (fallback, kerning). Fall back to a rendered review for those.
