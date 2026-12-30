# Scanned PDFs and OCR

A page with no extractable text but with images has no text layer. Never report empty text as "no content". Detect first:

```bash
python3 scripts/pdf_read.py doc.pdf --meta     # likely_scanned_pages lists image-only pages
```

## Choose an extractor

| Need | Tool | Footprint |
|---|---|---|
| Text-based PDF, plain text or markdown, basic tables, embedded images | pymupdf: `scripts/extract_pymupdf.py` | about 25 MB |
| Scanned pages, equations, complex layout, reading order, many languages | marker-pdf: `scripts/extract_marker.py` | 3 to 5 GB (PyTorch and models, downloaded on first use) |
| Scanned pages, light setup | Tesseract via pytesseract | system package plus language data |
| A handful of pages | render to PNG and read the image directly | none |

If the document has a public URL and the user permits sending it out, a hosted converter is an alternative; local tools keep the file on the machine and come first.

## pymupdf

```bash
python3 -m pip install pymupdf pymupdf4llm
python3 scripts/extract_pymupdf.py doc.pdf                 # text
python3 scripts/extract_pymupdf.py doc.pdf --markdown
python3 scripts/extract_pymupdf.py doc.pdf --tables
python3 scripts/extract_pymupdf.py doc.pdf --images out/
python3 scripts/extract_pymupdf.py doc.pdf --pages 0-4     # 0-indexed here
```

## marker-pdf

```bash
python3 scripts/extract_marker.py --check                  # disk space check
python3 -m pip install marker-pdf
python3 scripts/extract_marker.py scanned.pdf              # markdown
python3 scripts/extract_marker.py scanned.pdf --json --output_dir out/
```
marker also offers an LLM-boosted mode; it sends page content to an external model and is deliberately not exposed in the helper script.

## Tesseract

```bash
brew install tesseract tesseract-lang      # or: apt-get install tesseract-ocr tesseract-ocr-<lang>
python3 -m pip install pytesseract pillow
python3 scripts/pdf_page_image.py scanned.pdf --dpi 300 --out-dir imgs/
```
```python
import pytesseract
from PIL import Image, ImageEnhance, ImageFilter
img = Image.open("imgs/page-1.png").convert("L")
img = ImageEnhance.Contrast(img).enhance(2.0).filter(ImageFilter.MedianFilter())
text = pytesseract.image_to_string(img, lang="eng")      # "eng+tur" for several languages
```
Render at 300 DPI. Preprocess (grayscale, contrast, denoise) before OCR. Use `image_to_data` for per-word confidence and flag low-confidence pages for a human check.

## Making a scan searchable

OCR text in a separate file is not a searchable PDF. For a text layer inside the PDF use `ocrmypdf in.pdf out.pdf` (needs Tesseract and Ghostscript) when installed; otherwise deliver the PDF plus the extracted text and say so.

## Verification

- Spot-check three known strings from the page images against the OCR output.
- Report the page count processed and any pages with low confidence or empty output.
- OCR is never 100 percent: treat numbers, dates and names as needing a visual check.
