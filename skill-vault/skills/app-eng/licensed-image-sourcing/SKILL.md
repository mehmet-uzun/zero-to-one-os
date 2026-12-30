---
name: licensed-image-sourcing
description: "Find real, openly licensed images in public archives and museum open access for a page, deck or post: public domain, CC0, CC BY, CC BY-SA only, credit lines, opt-in download. Not AI generation. TR: lisanslı görsel bul, telifsiz görsel, açık lisanslı fotoğraf, görsel kredisi"
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Licensed image sourcing

Find real pictures of the subject's world (places, eras, trades, materials, maps, museum objects, space imagery) in open archives, keep only public domain, CC0, CC BY and CC BY-SA, and deliver each chosen file with a checked licence and a ready credit line.

## When to use

- A page, deck, social post, banner background or document needs a real photograph, archival image, old map, engraving or museum object, and the client has no picture of its own for that slot.
- A design shows a grey box, a drawn placeholder or a stock-looking hero where a real picture belongs (the design review counts fewer than four real pictures on a persuasive page as a ceiling).
- An existing set of found images needs its licences re-checked and one consistent credits list.

## When not to use

| Need | Use instead |
|---|---|
| A picture that does not exist: an imagined scene, a brand-specific moment, a stylised illustration, a texture to order | `image-generate-edit` (AI generation or editing) |
| The client's own product, team, premises or event | The client's own photos; a faithful product set from a real product photo: `product-image-set` |
| Paid stock photography | The client's stock account and its licence terms; this method covers open licences only |
| Visuals for an article end to end (public-domain art headers, concept illustrations, sourced infographics) | `article-visuals`; it can take photographs found here, and its provenance check accepts this method's credit files |
| Logos, icon sets, app icons | `logo-icon-identity` (its `icon_fetch.py` covers open icon libraries) |
| A banner, cover or social card with headline and CTA | `banner-social-graphics`, with a picture from here as the background |
| Charts, diagrams | the data-visualisation and diagram methods |

## Requirements

- Network access to six keyless public archive APIs, source keys `commons` (a free media repository), `openverse` (an open media index), `met` and `aic` (two museum open-access collections), `archive` (a digital library) and `nasa` (a space agency image library); names, endpoints and terms in [references/sources.md](references/sources.md). No account, no key, no paid service.
- `python3` 3.8+ (standard library only) for `scripts/open_image_search.py`.
- Identify the client: set `OPEN_IMAGE_CONTACT` (an email or URL) so the User-Agent carries contact details, as the archives' user-agent policies ask; the script always sends its own name.
- Each service's terms and rate limits apply. The script is serial, pauses between requests per host, retries once on HTTP 429 or 503, and asks for small pages only.
- The outgoing query and record ids are third-party data: the script prints one notice line on stderr naming the hosts before any request. Never put client names, unpublished details or confidential text into a query.

## Steps

`$SKILL_DIR` is the folder holding this file.

1. **Decide that a found picture is the right tool.** A real place, era, trade, material or object that an archive photograph would show: continue. The client's own thing, a specific person, a staged product moment: their photos or `product-image-set`. Something that cannot be photographed: `image-generate-edit`. Write down each image slot first: what it must show, where it sits, the crop ratio, and the medium (web, deck, social, print).

2. **Write queries in the subject's own words plus a medium**, two to four variants per slot: "harbour postcard", "harbour old map", "azulejo tiles", "rotterdam harbour 1920", "basalt texture". Museum sources match one or two words best. Pick sources with the table in references/sources.md.

3. **Search.** Nothing is downloaded here.

   ```bash
   python3 "$SKILL_DIR/scripts/open_image_search.py" search "harbour 1920" --source commons,openverse,archive --limit 5
   python3 "$SKILL_DIR/scripts/open_image_search.py" search "lighthouse engraving" --source museums --license pd --json
   ```

   Options: `--license safe` (default: CC0, public domain, CC BY, CC BY-SA) or `pd` (CC0 and public domain only, no credit obligations); `--min-width` (default 1000 px); `--orientation landscape|portrait|square`; `--width` for the URL size where the source can scale. Each source reports what it kept and what it rejected and why (`licence by-nc (not usable)`, `narrower than 1000 px`, duplicates). NC, ND, "no known restrictions" and unknown licences are never offered.

4. **Look before you choose.** Open the preview and the source page of every candidate. Check what is in it: recognisable people, logos, signage text, watermarks. Read the notes: public domain in one country only, a restrictions field, an uploader-stated licence (`archive` source), share-alike. For a set, choose pictures that share one light, one grade and compatible crops; mixed stock looks like stock.

5. **Save the chosen files into the artifact that uses them**, never hotlink:

   ```bash
   python3 "$SKILL_DIR/scripts/open_image_search.py" get commons:46794124 aic:16568 --out site/assets/img            # dry run: re-checks, writes nothing
   python3 "$SKILL_DIR/scripts/open_image_search.py" get commons:46794124 aic:16568 --out site/assets/img --download # saves
   ```

   `get` re-reads the live record and refuses the file if its licence is no longer one of the four. With `--download` it writes the image, `<file>.credit.json` and an entry in `credits.json`, and reads the real pixel size from the file. `--name 01-art-harbour` sets the file name (one ref), for example to fit the article visuals naming.

6. **Use the picture honestly.** Write alt text that says what the picture shows. Crop and treat as the design needs; for CC BY and BY-SA record the change: `credits --out <dir> --changed commons:46794124=cropped`. A BY-SA picture that you alter stays BY-SA. Deliver web sizes and formats with `image-generate-edit` [references/web-delivery.md](../image-generate-edit/references/web-delivery.md). Never present a found picture as the client's own product, place, person or event.

7. **Credit it where the medium expects it** ([references/licensing.md](references/licensing.md)):

   ```bash
   python3 "$SKILL_DIR/scripts/open_image_search.py" credits --out site/assets/img --format html   # footer line
   python3 "$SKILL_DIR/scripts/open_image_search.py" credits --out site/assets/img --format md     # report or caption list
   ```

   Web: caption or a footer credits line at full contrast. Deck: slide footer or a credits slide. Social: in the caption, not only burned into the image. Print: colophon. Public domain and CC0 need no credit; give it anyway.

8. **Hand off.** Design and build: the image slots in the page plan or `DESIGN.md` get real files, and `credits.json` travels with the assets as the rights and provenance evidence of the design plan. Social and banners: the composing method takes the file as its background and the credit goes into the post text. Articles: `article-visuals` captions it with the credit line. Remove files and `credits.json` entries the deliverable no longer uses.

## Verification

- Every image used in the deliverable has `<file>.credit.json` and an entry in `credits.json`; `credits --format json` lists exactly the files in use.
- Every licence code is `cc0`, `pd`, `by` or `by-sa`, confirmed on the live record at download time by `get`.
- Every altered CC BY or BY-SA file has its change recorded, and the published credit shows it.
- The credit line is visible in the deliverable where the medium expects it, with title, creator, licence link and source link.
- The report lists each file with its credit and source page, and says which slots stayed empty because nothing honest was found.
- Script self-test, offline: `python3 -m unittest discover -s tests -v` from this folder.

## Pitfalls

| Pitfall | Instead |
|---|---|
| Hotlinking the archive's URL | Download with `get --download` into the project; hosts change URLs and some block embedding |
| Trusting the collection-level "open access" claim | The per-record licence, re-checked by `get` on the live record |
| Taking an NC picture "for now" on a client page | Rejected by design; find another, or generate one |
| A recognisable person from an archive as "our team" or "a customer" | Use people only as people of the place and era, never as testimonials or staff |
| Logos and shop signs in a street photo | Crop them out or choose another frame; the photo licence does not license the mark |
| Credit buried in the image or left out because "public domain" | A readable text credit, every time |
| Cropping a BY-SA photo and publishing the result under another licence | The adaptation stays BY-SA; record the change |
| Private or client names in the search query | Generic subject words; the query leaves the machine |
| A shared folder of favourite downloads reused everywhere | A fresh search per slot; download only what the artifact uses |
| Several mismatched found images on one page | One light and grade across the set, or fewer pictures |

## References

- [references/sources.md](references/sources.md): which source for which need, the request each source receives, licence signals, terms and rate limits, etiquette.
- [references/licensing.md](references/licensing.md): accepted and rejected licences, what a licence does not cover, credit format, placement per medium, files written.
- `scripts/open_image_search.py`: `search`, `get` (dry run unless `--download`) and `credits`; `--help` on each.
- Tests: `tests/test_open_image_search.py` with fixture API responses in `tests/fixtures/` (normalisation, licence filtering, credit formatting, downloads, rate-limit handling), no network.
