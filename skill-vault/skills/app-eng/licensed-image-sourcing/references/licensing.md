# Licensing and credits

## Accepted licences

| Code | Licence | Commercial and client use | Credit | Changes (crop, recolour, composite) |
|---|---|---|---|---|
| `cc0` | CC0 1.0 public domain dedication | yes | not required; give it anyway | allowed |
| `pd` | Public domain (public domain mark, expired copyright, government work) | yes | not required; give it anyway | allowed |
| `by` | CC BY (any version) | yes | required: title, creator, source, licence link | allowed; say that you changed it |
| `by-sa` | CC BY-SA (any version) | yes | required, as BY | allowed; say so, and an adapted version must be shared under the same licence |

Public domain is per jurisdiction. A note "public domain in the United States" means use elsewhere needs the source page checked (for example a work whose author died less than 70 years ago).

## Rejected, always

| Code | Why |
|---|---|
| `by-nc`, `by-nc-sa`, `by-nc-nd` | Non-commercial only: not for a business, a shop, a client site, an ad or a paid product |
| `by-nd` | No derivatives: no crop, no colour treatment, no composite, which design work almost always needs |
| `nkcr` | "No known copyright restrictions" is an archive's statement, not a licence |
| `unknown` | No licence, a licence outside the set (GFDL, custom terms, "attribution" templates), or a record credited to a third party |

There is no flag that turns these on. If the user still wants such a picture, it is their decision with their own legal check, outside this method.

## What a licence does not cover

- **People.** A recognisable person can have personality and privacy rights whatever the copyright licence says; a Commons `Restrictions` note says so. No archive photo of a person may stand for the client's team, customer or testimonial.
- **Trademarks and logos** visible in a picture, and government insignia, are not licensed by the photo's licence.
- **Endorsement.** Museum, agency or photographer credit never implies they endorse the client.
- **Truth.** A found picture shows the subject's world. Never present it as the client's own product, room, dish, building, person or event.
- **Description text.** Museum label and description text can carry a different licence from the image.

## Credit format

The credit follows the TASL order (title, author, source, licence):

```text
"<Title>" by <Creator>[, <date> for museum objects], <Licence>, via <Source>[; <changes>]
```

- Unknown or anonymous creators are left out rather than written as "Unknown".
- `<Licence>` links to the licence deed (`CC BY-SA 4.0` to `https://creativecommons.org/licenses/by-sa/4.0/`); `<Title>` links to the source page.
- `<changes>` is recorded with `credits --changed REF=NOTE` ("cropped", "recoloured", "combined with other images"). CC BY and BY-SA require it; for public domain it is a courtesy.
- `credits --format html` prints one `<p class="credits">` line for a footer; `--format md` prints a list; `--format text` adds the page URL for the report.

Where the credit goes, by medium:

| Medium | Placement |
|---|---|
| Web page | next to the image (caption) or a credits line in the footer that the image's section links to; full ink, readable size |
| Article or blog | caption under the image |
| Deck | small line on the slide, or a credits slide at the end |
| Social post or carousel | in the caption (or the first comment where the platform's caption is too short), not only burned into the image |
| Print, packaging, poster | a colophon or credits block |
| Video | end card or description |

## Files the script writes

- `<file>.credit.json` next to each saved image: ref, title, maker, date, institution, licence label and code, licence URL, credit, credit required, object page, the URL it was downloaded from, size, bytes, retrieval date, changes, notes. The same sidecar name is used by the article visuals method, so its provenance check accepts these files.
- `credits.json` in the folder: one entry per saved file, the source of the `credits` output. Remove entries for files the deliverable no longer uses.
