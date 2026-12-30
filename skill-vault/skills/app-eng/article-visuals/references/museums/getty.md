# Getty Museum: open access recipe

Status: verified live (record fetch, SPARQL query and full-resolution IIIF image).

| Item | Value |
|---|---|
| Records | `https://data.getty.edu/museum/collection/<type>/<id>` (Linked Art JSON-LD, no Accept header needed) |
| Discovery | SPARQL endpoint `https://data.getty.edu/museum/collection/sparql` (browser UI at `/sparql-ui`) |
| Images | IIIF at `https://media.getty.edu/iiif/image/<image-id>/...` |
| Key | none |
| License | Metadata CC0. Images: many are open content (CC0) but not all; per-image rights are inconsistently populated |

There is no keyword search endpoint and no bulk listing; SPARQL is the only query path.

## Recipe

1. Find objects with an image:

   ```sparql
   PREFIX crm: <http://www.cidoc-crm.org/cidoc-crm/>
   SELECT ?obj ?label ?img WHERE {
     ?obj a crm:E22_Human-Made_Object .
     ?obj rdfs:label ?label .
     ?obj crm:P138i_has_representation ?img .
   } LIMIT 20
   ```

   Send it URL-encoded as `?query=`; the default response is SPARQL JSON. `?img` is a ready IIIF URL.
2. Full record: `GET https://data.getty.edu/museum/collection/object/<uuid>`; read `subject_to[]` (license block), `subject_of[]` with label "IIIF Manifest URL", and `representation[].id` (deprecated, smaller).
3. Image sizes: `/full/full/0/default.jpg` (native), `/full/!600,/0/default.jpg` (fit width), `/<x,y,w,h>/<w,h>/0/default.jpg` (crop).
4. Rights: rely on the per-image `subject_to` CC0 marker when present; otherwise confirm on the public object page (open-content items offer a download option) before commercial use.

## Gotchas

- Per-image rights blocks are often empty on older records; never assume CC0 from a successful fetch.
- `representation` is deprecated; use IIIF for durable full resolution.
- The docs page is client-rendered; scrapers get boilerplate.
- No published quota; this is a small non-profit API. Courtesy credit: "J. Paul Getty Museum".
