# Sitemap rules

## Limits and basics
- Per file: at most 50,000 URLs and 50 MB uncompressed, whichever comes first. Above that, split with a sitemap index.
- URLs absolute, on the sitemap's own host, https only.
- `<lastmod>` must be a valid W3C Datetime and reflect the last significant content change (main content, structured data, links), not a footer edit or a build. Google uses lastmod only when it is consistently accurate, so identical values on every URL, or "today" on each fetch, teach it to ignore the field.
- `<priority>` and `<changefreq>` are ignored by Google. Note them as info, never recommend work on them.
- Declare every sitemap in robots.txt (`Sitemap:` lines). Declared but stale or invalid entries are findings in their own right; report "no sitemap found" only when the discovery list is empty.
- Sitemap index when over the limits; split by type (pages, posts, images, video) for easier diagnosis.
- The XML parser must refuse DOCTYPE and external entities. Never parse sitemap XML with entity resolution on.

## A sitemap is a list of canonical, indexable, 200 URLs
Cross-check a sample of listed URLs against reality and bucket the failures:

| Bucket | Meaning | Action |
|---|---|---|
| non-200 | 404, 410 or 5xx listed | Remove |
| redirect | A 3xx URL listed | List the final URL |
| noindex | meta robots or `X-Robots-Tag` says noindex | Remove (contradictory signal) |
| canonical elsewhere | page canonicalises to another URL | List the canonical instead |
| robots-blocked | disallowed in robots.txt | Remove or unblock, whichever is the intent |
| parameter or duplicate | filter, sort or session URLs | Remove; they should not be indexed at all |

Then check the inverse: indexable pages missing from the sitemap (compare with internal links, a crawl or the Search Console pages list). Output two lists, **Remove** and **Add**, plus structural fixes.

Many failures in a CMS sitemap come from which post types and taxonomies are included, not from hand-editing XML; fix the configuration.

## Subtypes
- **Image** (`sitemap-image/1.1` namespace): only `<image:image>` and `<image:loc>` remain; at most 1,000 images per `<url>`. Caption, geo_location, title and license tags were deprecated in 2022; flag as removable info.
- **Video**: required `<video:video>` with thumbnail_loc, title, description, plus content_loc or player_loc. Flag removed tags (category, gallery_loc, price, tvshow, player autoplay and allow_embed) as removable info; recheck the current docs before citing a removal date.
- **News**: at most 1,000 `<news:news>` per file (not 50,000); only articles from the last 2 days; required publication name and language, publication_date and title. When the `news:` namespace is present, apply the 1,000 cap instead of the generic one.

## Generating a sitemap
1. Detect the business type or ask. 2. Plan the structure with the owner. 3. Apply the quality gates: warn at 30 or more location pages (require 60% or more unique content per page), stop at 50 or more and require written justification. 4. Emit valid XML, split at the limits with an index. 5. Write a short STRUCTURE note describing the layout.

Safe to generate at scale: integration pages with real setup docs, tool or template pages with downloadable content, glossary entries of 200 or more words, product pages with unique specs, user-generated profiles. Penalty risk at scale: location pages with only the city swapped, "best X for Y" pages without Y-specific value, comparison pages without real data, generated pages with no human review.
