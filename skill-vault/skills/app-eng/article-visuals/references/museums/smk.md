# SMK (National Gallery of Denmark): open access recipe

Status: verified live (search counts, full-resolution JPEG and IIIF info).

| Item | Value |
|---|---|
| Base URL | `https://api.smk.dk/api/v1` |
| Key | none |
| License | Public Domain Mark 1.0 for `public_domain: true` items (`rights` = `https://creativecommons.org/publicdomain/mark/1.0/`); credit "SMK" requested, not required |
| Docs | `https://api.smk.dk/api/v1/docs/` |

## The trap: repeat `filters`

Pass `filters` as a repeated query parameter, one `[field:value]` bracket each. Concatenating them into one value returns HTTP 200 but silently ignores the second condition:

| Query | Results |
|---|---|
| `filters=[public_domain:true]` | 150,301 |
| `filters=[has_image:true]` | 54,393 |
| `filters=[public_domain:true][has_image:true]` (one value) | 150,301, wrong |
| `filters=[public_domain:true]&filters=[has_image:true]` | 39,479, correct |

## Recipe

1. Search:

   ```text
   GET https://api.smk.dk/api/v1/art/search?keys=<term>&filters=%5Bpublic_domain:true%5D&filters=%5Bhas_image:true%5D&offset=0&rows=10
   ```

   `keys` is required (`*` matches everything); `rows` up to 2000; `fields` restricts output; other facets use the same bracket syntax (`[on_display:true]`).
2. Each item already carries the image: `image_native` (full-resolution JPEG download link), `image_thumbnail` (about 1024 px via IIIF), `image_iiif_id` and `image_iiif_info`, `image_width`, `image_height`.
3. Single object later: `GET /art?object_number=<number>` (for example `KKS5261`).

## Gotchas

- `image_hires` exists in the schema but is often null; use `image_native`.
- `image_native` URLs are opaque tokens; take them verbatim from the response, never construct them.
- The IIIF server accepts standard sizes, for example `<image_iiif_id>/full/1024,/0/default.jpg`.
- `object_number` is the human id; `id` is internal.
- No rate limit hit in testing; this is a small team's free API, so be polite at bulk scale.
