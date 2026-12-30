# Documents, sheets, file storage

## Inspect first
```bash
gws docs --help ; gws schema docs.documents.batchUpdate
gws drive files list --params '{"pageSize": 20, "q": "trashed=false", "fields": "files(id,name,mimeType,modifiedTime)"}'
gog drive search "name contains 'proposal'" --account work --json
gog docs export DOC_ID --format txt --out ./doc.txt ; gog docs cat DOC_ID
gog sheets get SHEET_ID "Tab!A1:D10" --json
```
- Listing returns trashed files unless filtered; the `fields` parameter is mandatory for several methods, so always pass it.
- `documents.create` ignores content fields: create, then write. `batchUpdate` is atomic: one invalid request fails the whole batch and applies nothing.
- Simple append: `gws docs +write --document DOC_ID --text 'text'` (end of body). Rich formatting needs `batchUpdate`.
- Upload: `gws drive +upload ./report.pdf --parent FOLDER_ID --name 'Report.pdf'` (MIME detected).
- Export or download to a temporary path for inspection; do not overwrite user files.

## Writes to sheets
```bash
gog sheets update SHEET_ID "Tab!A1:B2" --values-json '[["A","B"],["1","2"]]' --input USER_ENTERED
gog sheets append SHEET_ID "Tab!A:C" --values-json '[["x","y","z"]]' --insert INSERT_ROWS
gog sheets clear SHEET_ID "Tab!A2:Z"        # clear first when new content is shorter than the old
```
Read back the range and compare shape and a representative cell; for documents compare title and text; for slides compare slide count.

## Sharing and deletion
- Permission changes and external sharing need explicit approval; concurrent permission operations on one file apply only the last one.
- Prefer trash (reversible) over permanent delete; revisions of native documents cannot be deleted individually.

## Large results
Use `--page-all` (one JSON object per line), `--page-limit`, `--page-delay`; process with `scripts/ndjson_tool.py --select name,mimeType --format table`.
