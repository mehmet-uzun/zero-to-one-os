# National Gallery of Art (Washington): open access recipe

Status: verified live (CSV rows, IIIF info and full-resolution JPEG).

| Item | Value |
|---|---|
| Metadata | CSV files in the GitHub repo `NationalGalleryOfArt/opendata` (`data/*.csv`, updated frequently) |
| Images | IIIF Image API 2.0 at `https://api.nga.gov/iiif/{uuid}/{region}/{size}/{rotation}/{quality}.{format}` |
| Key | none |
| License | Dataset CC0; image rights gated per row by `published_images.openaccess` |

There is no live search API: filter the CSVs locally (streaming, or load into SQLite or DuckDB).

## Files

- `objects.csv`: `objectid`, `uuid`, `title`, `attribution`, `displaydate`, `medium`, `classification`, `creditline`, ...
- `published_images.csv`: `uuid`, `iiifurl`, `iiifthumburl`, `viewtype`, `width`, `height`, `maxpixels`, `openaccess`, `depictstmsobjectid`, `assistivetext` (a ready alt-text description).

## Recipe

1. Download `https://raw.githubusercontent.com/NationalGalleryOfArt/opendata/main/data/published_images.csv`.
2. Keep rows with `openaccess == "1"` and `viewtype == "primary"`.
3. Join `depictstmsobjectid` to `objects.csv.objectid` for title, maker, date, credit line.
4. Image: `https://api.nga.gov/iiif/{uuid}/full/full/0/default.jpg` (native resolution) or `.../full/!1600,1600/0/default.jpg` (fit). `info.json` gives native size.

## Gotchas

- `openaccess=0` rows still serve an image but capped by `maxpixels` (about 900 px); these are rights-restricted. Exclude them.
- The CSVs are large (130k+ objects); stream them.
- `assistivetext` is useful alt text.
- Citation requested for datasets: "National Gallery of Art Open Data Program"; per-object credit lines are in `objects.csv`.
