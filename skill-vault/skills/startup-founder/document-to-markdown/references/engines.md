# Engine ladder and install guide

## Choose the engine

| Need | Engine | Notes |
|---|---|---|
| Trusted local PDF, DOCX, PPTX, XLSX, HTML, CSV, EPUB, ZIP | markitdown (`convert_local`) | Default. Local, light, text layer only |
| Bytes already in memory | markitdown `convert_stream` with `StreamInfo` hints | Non-seekable streams are copied into memory |
| Scanned PDF, image, garbled or repeated output | docling standard, then forced OCR | Layout-aware; OCR built in; heavy install |
| Handwriting, formulas, dense multi-column layouts | docling `--pipeline vlm` | GPU or Apple MPS; slow; ask before using |
| Raw text and images of a born-digital PDF, no structure | docling `--pipeline native --from pdf` or `convert.py --engine native` | No reading order, headings or tables |
| Bounding boxes, confidence, page PNGs | liteparse | See coordinates.md |
| Local layout-aware reading with page windows, stable locators, page or block images | MinerU | See mineru.md; license, telemetry and server caveats |
| Legacy .doc .xls .ppt, ODF, RTF | docling, or LibreOffice `soffice --headless --convert-to docx` then markitdown | Needs one of them installed |
| EPUB when markitdown fails | pandoc `pandoc in.epub -o out.md` | |
| PDF merge, split, forms | pdf skill | Not conversion |

## Docling quick reference
```bash
docling report.pdf --to md --output out/            # standard pipeline, OCR on
docling scan.pdf --force-ocr --output out/           # re-OCR even extractable text
docling report.pdf --pipeline vlm --output out/      # complex layout, formulas, handwriting
docling report.pdf --no-ocr --no-tables --output out/   # speed
docling report.pdf --page-range 1-4 --output out/    # page numbers start at 1
docling report.pdf --pdf-password "$PDF_PASSWORD" --output out/   # password from the environment, never inline
docling scan.pdf --ocr-engine rapidocr|easyocr|tesserocr|ocrmac --ocr-lang eng,deu
docling-tools models download --output-dir /models   # then --artifacts-path /models for air-gapped runs
```
Symptoms and fixes: near-empty output, enable OCR or VLM; `�` blocks, change OCR engine or VLM; one line repeated many times, VLM; 500+ pages, add `--no-tables` and set `--device`. Always report conversion status and PDF page count. Docling blocks outbound HTTP unless `--enable-remote-services` is set; leave it off.

## Minimal docling install (slim extras)
| Goal | Install |
|---|---|
| PDF to Markdown/JSON, no ML, with CLI | `docling-slim[format-pdf,cli]` |
| Office files | `docling-slim[format-office]` |
| Scanned PDF, light OCR | `docling-slim[format-pdf,feat-ocr-rapidocr]` |
| Local layout, table and OCR models (pulls torch) | `docling-slim[models-local]` |
| Chunking for RAG | `docling-slim[feat-chunking]` |
Extras compose with commas. Pin the version you verified. If an extra name does not resolve, check the project's `pyproject.toml`.

## Weight and speed (pick the lightest that works)
| | text-layer extractor (pymupdf class) | layout and OCR model stack (marker, docling class) |
|---|---|---|
| Install | tens of MB | several GB (PyTorch plus models) |
| Scanned PDF | no | yes |
| Tables | basic | high accuracy |
| Equations, forms, reading order | no | yes |
| Speed | instant | seconds per page on CPU, much faster on GPU |
If disk is short, offer: free space, use a lighter engine for text-native files, or `ocrmypdf` to add a text layer first.

## Strategy ladder (parser-agnostic)
Run a capability check first (which engines and system tools exist), pick a strategy by what the file allows: fast (text layer only) when text is extractable, hi-res (layout model) when structure matters, OCR-only for image pages. Fall back down the ladder when a dependency is missing, and say which rung was used. Prefer typed elements (title, table, narrative text) and heading-based chunks that carry page numbers.

## RAG chunking
- No model needed: `scripts/plan_chunks.py` (sections, 50-page blocks or 30000 characters).
- Heading-aware token chunks with page numbers: docling `HybridChunker` (needs `feat-chunking`; pass a tokenizer object matching the embedding model; `chunk.meta.origin.page_no` gives the page; embed `chunker.contextualize(chunk)`).
- Framework loaders exist (LangChain, LlamaIndex, Haystack); check their current import paths before use.
