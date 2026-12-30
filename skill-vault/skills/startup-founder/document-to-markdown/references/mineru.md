# MinerU local engine (optional)

A local layout-aware reader that parses PDF, images, Office, EPUB, HTML and CSV with page windows and stable locators. Use it when the default ladder is not enough for long, table-heavy or multi-column documents, or when later questions need exact page or block citations. Check the version first: `mineru version --json` (this recipe targets `>=4.0,<5`).

## Caveats before installing
- License: MinerU Open Source License (Apache 2.0 plus extra conditions: a commercial license is needed above 100 million monthly active users or 20 million USD revenue, and attribution is required when offered as a service). Read the current LICENSE before adopting it in a product.
- Telemetry is on by default (anonymous counters, no content or paths). Run `mineru telemetry disable` right after install, or check with `mineru telemetry status`.
- A background service and model downloads are involved. Ask before `mineru server start`, model downloads or persistent config changes.
- `--remote` uploads the document to the vendor service. Never add it on your own (see security-and-cloud.md).

## Quality tiers
| Tier | Use |
|---|---|
| `flash` | Discovery, preview, indexing only. Never the final reading quality |
| `basic` | Private local reading on small hardware (ONNX on CPU, about 2 GB RAM) |
| `standard` | Default for normal reading and complex layouts (about 8 GB RAM on CPU, GPU or Vulkan faster) |
| `advanced` | Difficult documents, slowest; only when the user accepts the wait |
Office, HTML, CSV, EPUB and OFD parse locally at `flash` only. If `standard` is unavailable, present the choices (local server setup, remote with permission, accept `flash`, or another parser) and wait. Do not switch silently.

## Commands
```bash
mineru parse "report.pdf" --pages 1-10 --limit 12000 --json      # first window; default is the first 10 pages
mineru read "doc:ab12cd3/tier:standard/page:11" --limit 12000 --json   # continue with next_request.locator
mineru read "doc:ab12cd3/tier:standard/page:42" --context 1 --json     # neighbouring pages
mineru read "doc:ab12cd3/tier:standard/page:12/block:5" --format image --output ./p12b5.png
mineru search "liquidated damages" --min-tier basic --json       # only inside already indexed documents
```
Locator form: `doc:<short_id>/tier:<tier>/page:<n>/block:<n>`. Keep it next to every quote and cite as `[file p.N]` plus the locator. Quote paths with spaces. Use `--json` for control flow and follow `next_request` exactly.

## Rules
1. Never stream a whole long document into context: read a page window, then continue by locator.
2. For layout, table or figure questions, fetch the page or block image and compare it with the text.
3. Search hits at flash quality are leads: re-read the cited pages at default quality before answering.
4. If only some pages were read, say the answer rests on those pages.
5. Do not run MinerU and another engine on the same file unless the consumers differ.
