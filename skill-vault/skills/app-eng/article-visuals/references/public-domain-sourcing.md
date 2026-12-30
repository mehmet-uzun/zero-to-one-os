# Public-domain artwork sourcing

Curated, historically significant art reads as credible; generated or generic stock imagery reads as filler. For decorative and evocative needs, pull a real public-domain work first.

## Contents

- [Which source](#which-source)
- [Quick-pick table](#quick-pick-table)
- [Freshness over caching](#freshness-over-caching)
- [Licensing rules](#licensing-rules)
- [Credit lines](#credit-lines)
- [Key-gated and aggregator sources](#key-gated-and-aggregator-sources)
- [Script usage](#script-usage)

## Which source

1. **Met, then Cleveland, then SMK.** Keyless, one JSON hop, CC0 or public domain, broad collections. Fastest path to a high-resolution image.
2. **Dutch and Flemish masters, prints, decorative arts:** Rijksmuseum (keyless, three hops).
3. **European painting, photography, antiquities when a keyword is not essential:** Getty (keyless, SPARQL).
4. **Nothing fits, or a cross-museum search is wanted:** Wikimedia Commons (keyless aggregator with normalized license metadata).
5. **Historical illustration, engraving, old photograph rather than a painting:** Internet Archive or Wikimedia Commons.
6. **Science, health or medical essay figure:** Wellcome Collection (keyless, CC0 or public domain).

Not for: product screenshots, UI mockups, data charts, logos, or diagrams that must explain a claim.

## Quick-pick table

| Rank | Museum | Key | License | One-line recipe | Strong in |
|---|---|---|---|---|---|
| 1 | Met | none | CC0 when `isPublicDomain: true` | `GET /search?q=X&hasImages=true&isPublicDomain=true`, then `/objects/{id}`, read `primaryImage` | Western painting, Asian art, antiquities, American art |
| 2 | Cleveland | none | CC0 | `GET /api/artworks/?q=X&cc0=1&has_image=1`, read `images.print.url` (3400 px) or `images.full.url` (TIFF) | European and American painting, Asian art; archival TIFF tier |
| 3 | SMK | none | Public Domain Mark 1.0 | `GET /art/search?keys=X&filters=[public_domain:true]&filters=[has_image:true]` (repeat `filters`), read `image_native` | Nordic and European painting, decorative arts |
| 4 | Rijksmuseum | none | mostly CC0 or PD; check per object | search, then object, VisualItem, DigitalObject; `access_point[0].id` is the IIIF URL | Dutch and Flemish masters, prints |
| 5 | NGA | none | CC0 dataset; per-image `openaccess` flag | CSV `published_images.csv` filtered `openaccess=1`, IIIF `full/full` | American and European painting; offline bulk |
| 6 | Art Institute of Chicago | none | CC0 | JSON search with `is_public_domain`, build IIIF URL from `image_id`; image host blocks scripted downloads | Impressionism, European and American painting |
| 7 | Getty | none | CC0 dataset; per-image rights inconsistent | SPARQL returns a ready IIIF image URL | European painting, photography, antiquities |
| 8 | Smithsonian | free key | CC0 per media item | `GET /search?q=X AND online_media_type:Images&api_key=KEY`, check `media[].usage.access` | Very broad: American art, portraits, Asian art, design, natural history |

## Freshness over caching

Fetch fresh per need. Do not build a reusable local pool of downloaded images to draw from: a small cached set gets reused everywhere and becomes the new "same stock photo on every post". The variety of a huge open collection is the point, and fetching is keyless and fast.

- Cache recipes and metadata, not images; the recipes in `museums/` are that cache.
- Commit an image only into the specific artifact that uses it (the post's `imgs/`, the deck's media), with its credit sidecar.
- Each new visual is a fresh query. Vary search terms and the source museum so consecutive posts do not converge on the same crowd-pleasers.

## Licensing rules

- **True CC0, no attribution required:** Met (per-object flag), Cleveland, Art Institute of Chicago, Smithsonian (per media item), NGA (dataset; images gated by `openaccess=1`).
- **Public Domain Mark or open but not CC0 (free to use, credit requested):** SMK, and the public-domain subset of Rijksmuseum.
- **Verify per image; never trust the collection-level claim:** Getty (per-image rights block often empty on older records; cross-check the public object page, which marks open-content items with a download option), Rijksmuseum (some CC BY items require attribution), NGA (`openaccess=0` images are resolution-capped and restricted), Smithsonian (record-level and media-level flags can differ; the media flag decides).
- When the API exposes a rights or license field: filter on it in the query and check it again on the chosen record. `museum_search.py download` does the second check automatically.
- Text descriptions can carry a different license from the image (for example CC BY descriptions with CC0 images). Do not copy museum label text into the article without checking.

## Credit lines

A short credit costs nothing and avoids ambiguity even when not legally required:

```text
<Title>, <maker>, <date>. <Museum>. Public domain (<license>).
```

Short form for captions: "Image: <Museum>, public domain." Keep the credit when the image is cropped, masked or composited.

## Key-gated and aggregator sources

| Source | Key | Use |
|---|---|---|
| Wikimedia Commons API | none | Best cross-collection fallback; `extmetadata.LicenseShortName` per file; raw bytes via `Special:FilePath/<filename>` |
| Wellcome Collection | none | CC0 or PD medical, scientific and historical imagery |
| Internet Archive | none | Public-domain book illustrations, engravings, historical photos, ephemera |
| Yale collections (Linked Art) | none | British art, rare books |
| Paris city museums open data | none | French painting and decorative arts, explicit CC0 |
| Europeana | free key | 50M+ items from European institutions |
| Harvard Art Museums | free key | Teaching-collection art and object photography |
| NYPL Digital Collections | free key | Public-domain prints, maps, photographs, illustrations |
| DPLA | free key | Federated US libraries, archives and museums |
| Smithsonian | free key (shared demo key: 30 requests per hour) | See [museums/smithsonian.md](museums/smithsonian.md) |

Endpoints:

- Wikimedia Commons: `https://commons.wikimedia.org/w/api.php?action=query&generator=search&gsrsearch=<term>&gsrnamespace=6&prop=imageinfo&iiprop=url|extmetadata&format=json`
- Wellcome: `https://api.wellcomecollection.org/catalogue/v2/works?query=<term>`
- Internet Archive: `https://archive.org/advancedsearch.php?q=<term>&fl[]=identifier&output=json`
- Europeana: `https://api.europeana.eu/record/v2/search.json?wskey=<KEY>&query=<term>`
- Harvard: `https://api.harvardartmuseums.org/object?apikey=<KEY>&q=<term>`
- DPLA: `https://api.dp.la/v2/items?q=<term>&api_key=<KEY>`

Keep keys in environment variables; never paste them into prompts, files or URLs that get committed.

## Script usage

`scripts/museum_search.py` covers the keyless one-hop sources (Met, Cleveland, SMK) and Wikimedia Commons:

```bash
# Search; prints one candidate per line (add --json for JSON lines)
python3 scripts/museum_search.py search "lighthouse" --source met --limit 5
python3 scripts/museum_search.py search "botanical engraving" --source all --limit 3

# Download the chosen image (license re-checked on the live record), write <out>.credit.json
python3 scripts/museum_search.py download --source met --id 436535 --out imgs/01-art-field.jpg
python3 scripts/museum_search.py download --source smk --id KKS5261 --out imgs/02-art-scene.jpg --size full
python3 scripts/museum_search.py download --source wikimedia --id "File:Example.jpg" --out imgs/03-art.jpg
```

`--size web` (default) takes a web-sized rendition; `--size full` the original. Wikimedia files licensed CC BY or CC BY-SA are refused unless `--allow-attribution` is passed, in which case the sidecar marks attribution as required. For Rijksmuseum, NGA, Getty, Art Institute of Chicago and Smithsonian, follow the recipe files and write the same sidecar fields by hand: `source`, `id`, `title`, `maker`, `date`, `license`, `object_url`, `image_url`, `credit`.
