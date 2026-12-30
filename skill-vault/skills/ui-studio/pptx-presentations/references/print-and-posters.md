# Print, posters and accessibility checks

## Untrusted decks and templates

Opening an outside deck in PowerPoint is execution by a complex application. First run `python scripts/office/inspect_package.py file.pptx`; a `high` finding (macros, ActiveX, OLE, embedded executables, DOCTYPE/entity, zip bombs) means quarantine or discard, do not open to remediate. A clean report is not an antivirus verdict. Never use an inspected third-party deck as a template without reviewing its external relationships.

## Effective DPI

`effective DPI = source pixels / final placed inches`, computed for width and height at the final output size; report the lower. Metadata DPI proves nothing. Choose the threshold from the printer's or organizer's rule and label it a heuristic otherwise (commonly 150-300 for print). PowerPoint can compress inserted pictures: check the export settings and inspect the exported PDF, because the source calculation does not prove export resolution.

```python
from PIL import Image
w, h = Image.open("fig.png").size
dpi = min(w / placed_width_in, h / placed_height_in)
```

## Contrast (WCAG 2.2 maths as a design target)

- Normal text 4.5:1; large text (18 pt, or 14 pt bold) and graphical parts 3:1.
- Relative luminance of sRGB: linearise each channel (`c/12.92` if `c <= 0.03928`, else `((c+0.055)/1.055)**2.4`), `L = 0.2126 R + 0.7152 G + 0.0722 B`; ratio = `(L1+0.05)/(L2+0.05)` with L1 the lighter.
- Passing ratios do not certify a printed poster: transparency, gradients, images behind text, paper and lighting need proofing.
- Never rely on colour alone: label series, add markers, patterns or line styles; keep distinctions in grayscale.

## Alt text, order, fonts

- Every meaningful picture gets short alt text (`descr` on the picture's `p:cNvPr`); decorative ones are marked as such.
- Title in the slide's title placeholder; keep reading order logical.
- Fonts must be installed on the review and export machines and licensed for the use. Inspect substitutions, missing glyphs and wrapping, then the exported PDF's font records.
- If the printer requires CMYK, a native PowerPoint PDF is not CMYK-compliant; ask for the printer's profile and proof.
- QR codes: also print the visible URL; never put essential content only behind the code.
- Optional author approval: when a poster's text or figures must not change after sign-off, record a SHA-256 of the approved spec and refuse to build if it differs.

## PDF export route and size

- On macOS PowerPoint, the export option labelled "Best for electronic distribution and accessibility (uses Microsoft online service)" uploads the document to Microsoft for conversion; it is not a local export. For confidential content use a local exporter, inspect the PDF, report lost tags or hyperlinks, and record the exporter and settings in the handoff note.
- Measure the exported PDF page against the PowerPoint canvas and, separately, against the printer's required final artboard. For a scaled canvas, confirm whether the printer scales the PDF or needs an independently scaled full-size PDF, then inspect that derived PDF again.
- If a manifest or generator writes document core properties: title, subject and author names (joined) are at most 255 characters each, with no silent truncation; convert offset-aware approval timestamps to UTC.

## Manual gate before release

Run PowerPoint's Accessibility Checker; review the deck on the real application, not only a headless render; check every edge for cut-off, then export and proof.
