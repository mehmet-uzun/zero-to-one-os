# Smithsonian Open Access: recipe

Status: verified live (search with the shared demo key and full-resolution downloads).

| Item | Value |
|---|---|
| Base URL | `https://api.si.edu/openaccess/api/v1.0/` |
| Key | required: free instant key from the api.data.gov signup; the shared `DEMO_KEY` allows 30 requests per hour, a personal key 1,000 per hour |
| License | CC0 for Open Access items; check the media-level flag |
| Endpoints | `search`, `content/{id}`, `stats`, `metadata/v2.0/terms/{category}` |

Keep the key in an environment variable; never commit it or paste it into prompts.

## Recipe

1. Search:

   ```text
   GET https://api.si.edu/openaccess/api/v1.0/search?q=<terms> AND online_media_type:Images AND unit_code:<UNIT>&rows=10&start=0&api_key=$SI_API_KEY
   ```

   `unit_code` scopes to one museum (for example `SAAM` American art, `NPG` portraits, `FSG` Asian art, `CHNDM` design); omit it for all.
2. Walk `content.descriptiveNonRepeating.online_media.media[]`. Require `media.usage.access == "CC0"` on the chosen image (record-level `metadata_usage.access` can differ).
3. Image: `media.content` is an IDS delivery URL; without a size parameter it returns the original; append `&max=2000` to cap the long edge. `media.resources[]` may list named high-resolution TIFF or JPEG links.

## Gotchas

- `cc0:CC0` in the query does not reliably filter; always check the flags in the response.
- `online_media_type:Images` is not a hard filter on every unit; request extra rows and skip results without `online_media`.
- IDS URLs can redirect to object storage; follow redirects.
- Credit where practical, for example "Smithsonian American Art Museum".
