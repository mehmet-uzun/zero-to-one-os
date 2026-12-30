# Art Institute of Chicago: open access recipe

Status: JSON API verified live; scripted image downloads are blocked by the image host.

| Item | Value |
|---|---|
| Base URL | `https://api.artic.edu/api/v1` |
| Key | none |
| Rate limit | 60 requests per minute per IP; about 1 request per second for bulk work |
| License | CC0 for data and images of `is_public_domain: true` works (the `description` field is CC BY 4.0) |
| Docs | `https://api.artic.edu/docs/` |

## Recipe

1. Search:

   ```text
   GET https://api.artic.edu/api/v1/artworks/search?q=<term>&query[term][is_public_domain]=true&fields=id,title,image_id,artist_display&limit=20
   ```

   `image_id` is returned only when requested in `fields`. Skip results with an empty `image_id`.
2. Build the image URL from `config.iiif_url` in the response (currently `https://www.artic.edu/iiif/2`): `{iiif_url}/{image_id}/full/843,/0/default.jpg` (site default, most likely cached) or `.../full/full/0/default.jpg` (maximum).
3. Single artwork: `GET /artworks/{id}?fields=id,title,image_id`.

## Gotchas

- The image host sits behind a bot challenge: scripted requests get HTTP 403 regardless of headers. Do not try to bypass it. Use the JSON metadata here and take the image bytes from another museum, or let the user download the image in their own browser.
- Not every `is_public_domain` record has an `image_id`.
- Credit (good practice): "Digital image courtesy of the Art Institute of Chicago."
