# Coordinate mode (liteparse)

Use when the task needs per-item boxes, font data, OCR confidence, page images for a multimodal check, or highlights tied to a source region. liteparse parses locally (no cloud account) and `lit parse --format markdown` gives heuristic Markdown (headings, tables, links); it does not recover chart data or guarantee math transcription.

```bash
uv pip install "liteparse==2.15.0"        # installs the `lit` CLI
lit parse paper.pdf                        # layout-preserved text
lit parse paper.pdf --format json -o paper.json
lit parse paper.pdf --no-ocr               # born-digital PDFs: biggest speedup
lit parse long.pdf --target-pages "1-5,10"
lit parse scan.pdf --ocr-language fra      # Tesseract codes
lit screenshot paper.pdf --target-pages "1,3" --dpi 150 -o shots/
lit batch-parse ./papers ./parsed --format json --recursive
```
Office files need LibreOffice; images convert with built-in libraries (no ImageMagick). Both become PDF internally. Air-gapped OCR: put every needed `.traineddata` file in a directory first, then set `TESSDATA_PREFIX` or `--tessdata-path`; the setting alone does not stop downloads of missing language data. Passwords: pass from the environment, never inline in a logged command.

## JSON shape
`pages[].text_items[]` with `text, x, y, width, height, font_name, font_size, confidence`. Origin is top-left, x grows right, y grows down, units are PDF points. `confidence` is 0.0 to 1.0 for OCR items and `null` for native text. Convert a corner box `[x1,y1,x2,y2]` with `x,y,w,h = x1,y1,x2-x1,y2-y1`.

## Patterns
1. Ground a citation: store `(page_num, x, y, width, height)` next to each chunk.
2. Multimodal check: JSON text plus `screenshot()` PNGs for the same pages (figures, complex tables, handwriting).
3. Quality gate: drop OCR items below a confidence threshold, and flag pages where most items are low.
4. Phrase to box: `search_items(page.text_items, "Materials and Methods")` merges adjacent items into one box.
5. Do not run liteparse and markitdown on the same file unless the consumers differ.
6. Completeness check: `max_pages` and `target_pages` skip content on purpose. Compare `result.total_pages`, the selected page numbers and `result.page_errors` before calling an ingest complete. CLI JSON uses `pages[].page`, Python uses `page.page_num`. Confidence is not proof of correctness (native text defaults to 1.0 in the CLI).

## Troubleshooting
| Issue | Fix |
|---|---|
| Office file fails | install LibreOffice, `soffice` on PATH |
| Image fails | check the format and file integrity (no ImageMagick needed) |
| OCR poor | raise `--dpi`, set `--ocr-language`, or use a user-run local OCR HTTP server |
| OCR slow | `--no-ocr`, fewer pages, more workers |
| ParseError on bytes | bytes must be a valid PDF; Office needs a path |
