# Filling existing forms

Decide first: does the PDF have AcroForm fields?

```bash
python3 scripts/pdf_read.py form.pdf --fields   # field_count 0 means non-fillable
```

Complete the steps in order. Do not write fill code before this check.

## A. Fillable form (AcroForm)

1. List fields: `pdf_read.py form.pdf --fields` gives name, type (`text`, `button`, `choice`), current value and, for buttons and choices, the allowed states in `options`.
2. Render pages to PNG (`pdf_page_image.py form.pdf --dpi 100 --out-dir imgs/`) and look at them to learn what each field means. Field names like `Text12` are not self-explanatory.
3. Write `values.json` (UTF-8): `{"FieldName": "value"}`. Checkboxes take `true` or `false`; radio values need the slashed export name (`"/red"`); dropdown values are the plain option string.
4. Validate data against the schema before filling: required fields present, option values valid, dates in the form's format. The fill script warns about unknown field names; treat every warning as an error.
5. Fill: `pdf_fill_form.py form.pdf --fields-json values.json -o filled.pdf` (add `--flatten` only when the result must not be edited, and check it visually).
6. Verify: `pdf_read.py filled.pdf --fields` and compare each value exactly (including non-ASCII), then render the pages and look.

Chain for repeatable work: analyze the schema, validate the data, fill, verify the output.

## B. Non-fillable form (no fields)

Text goes on as annotations at coordinates. Prefer structure-derived coordinates; fall back to visual estimation only for scans.

1. Extract structure: `pdf_form_structure.py form.pdf -o form_structure.json`. It lists words with positions, horizontal lines, square checkboxes and row boundaries in PDF points, origin top-left, y downward. Meaningful labels present: approach A. Few or no labels (scan, `(cid:N)` text): approach B.
2. Approach A (structure): group adjacent words into labels, group labels by similar `top` into rows. The entry area starts at label `x1` + about 5 pt and ends at the next label's `x0` or the row boundary. Checkbox boxes come straight from the `checkboxes` list. Circular or unusual controls are not detected: handle those visually (hybrid).
3. Approach B (visual): render pages (`pdf_page_image.py --dpi 150`), estimate each entry area, then zoom: crop a region around each field with Pillow (or ImageMagick `magick in.png -crop WxH+X+Y +repage out.png`), read exact pixel edges, convert back: `full = crop_offset + crop_value`. Use `image_width` and `image_height` in `fields.json` for pixel coordinates; keep one coordinate system per page. Mixed: `pdf_x = image_x * pdf_width / image_width`.
4. Write `fields.json`:
```json
{"pages": [{"page_number": 1, "pdf_width": 595, "pdf_height": 842}],
 "form_fields": [{"page_number": 1, "description": "Last name",
   "label_bounding_box": [43, 63, 87, 73], "entry_bounding_box": [92, 63, 260, 79],
   "entry_text": {"text": "Smith", "font_size": 10}}]}
```
Boxes are `[x0, top, x1, bottom]`. A checkbox gets `{"text": "X"}` in its own square.
5. Validate: `pdf_check_boxes.py fields.json` (exit 4 means intersecting boxes or boxes too small for the font). Fix and re-run until clean.
6. Fill: `pdf_annotate_fill.py form.pdf fields.json -o filled.pdf`.
7. Verify: render the output pages and look at every field. Text off by a few points: re-check coordinate system (structure values are top-origin points; image values need `image_width`), then re-run.

## Limits

- Annotation text is not a form field value; the recipient cannot edit it. For an editable result build a real AcroForm (see `form-building.md`).
- Signature fields and cryptographic signing are out of scope.
- Do not invent values for fields the user did not supply; leave them empty and say so.
