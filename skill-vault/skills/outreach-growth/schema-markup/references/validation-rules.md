# Validation rules and scoring

`scripts/schema_validate.py` applies these. The score is a completeness heuristic: for each top-level entity, 70 points from required properties and 30 from recommended ones. Google's own documentation decides what is actually required for a result; where this file and Google differ, Google wins.

## Required and recommended properties

| Type | Required | Recommended |
|---|---|---|
| Article, BlogPosting | headline, image, datePublished, author | dateModified, publisher, description, mainEntityOfPage |
| NewsArticle | headline, image, datePublished, author | dateModified, publisher, description |
| Product | name, offers | image, description, sku, brand, aggregateRating |
| Organization | name, url | logo, sameAs, contactPoint, description |
| LocalBusiness and subtypes | name, address | telephone, openingHoursSpecification, geo, priceRange, image, url |
| BreadcrumbList | itemListElement | none |
| VideoObject | name, description, thumbnailUrl, uploadDate | duration, contentUrl, embedUrl, hasPart |
| WebSite | url | name, potentialAction |
| Event | name, startDate, location | endDate, description, image, organizer, offers |
| Recipe | name, image, author, datePublished | description, totalTime, recipeYield, recipeIngredient, recipeInstructions, aggregateRating |
| SoftwareApplication | name, offers | applicationCategory, operatingSystem, aggregateRating, description |
| Service | name, provider | description, areaServed, serviceType, offers |
| JobPosting | title, description, datePosted, hiringOrganization, jobLocation | validThrough, employmentType, baseSalary |
| Person | name | url, sameAs, jobTitle, image |
| QAPage | mainEntity | none |

## Syntax and value checks

| Check | Rule |
|---|---|
| JSON | Parses; no trailing commas; report line and column |
| Context | `"@context": "https://schema.org"` (http works but warn) |
| Type | Every node has `@type`; a block with no `@context` or `@type` cannot be attached to an entity, so a rating inside it never reaches the product |
| Placeholders | No square-bracket tokens, ALL_CAPS_UNDERSCORE tokens, "N/A", "TBD", "lorem ipsum" |
| URLs | Absolute `https://`. url, image, logo, contentUrl, embedUrl, thumbnailUrl, sameAs, item |
| Dates | ISO 8601 (`2026-01-15` or `2026-01-15T10:30:00Z`); real calendar dates |
| Durations | ISO 8601 (`PT1H30M`) |
| Price | A number or numeric string, no currency symbol |
| Currency | Three capital letters (ISO 4217) |
| Availability | Full URL, for example `https://schema.org/InStock` |
| Ratings | ratingValue and reviewCount (or ratingCount) |
| Breadcrumb | positions 1, 2, 3 without gaps |
| Headline | Up to about 110 characters; match the visible H1 |
| Visibility | Markup matches what the page shows. Hidden or invented content is a policy violation, whatever the syntax |

## Contradictions to flag without being asked

- dateModified earlier than datePublished.
- Product with no offers, review or aggregateRating (no product result is possible).
- The same entity declared as Organization and as a local business in separate nodes.
- A type from the deprecated list, or FAQ markup presented as a result lever.
- Review or rating markup with no visible reviews on the page.
- Markup injected only by JavaScript or a tag manager when the content is time-sensitive.
- Missing image on an Article (no article card).

## Merchant completeness ladder (Product)

| Reached | Tier |
|---|---|
| name, image, offers with price and currency | 50 |
| plus aggregateRating | 65 |
| plus sku, gtin or mpn | 75 |
| plus shippingDetails | 85 |
| plus merchant return policy | 90 |
| plus three or more real reviews | 100 |

Do not chase the ladder with invented ratings or reviews. A lower honest tier beats a higher fabricated one.

## Raw versus rendered check

1. Save the raw server HTML and the rendered DOM (headless browser, after scripts ran).
2. `python3 scripts/schema_validate.py raw.html --rendered rendered.html`.
3. Types that appear only in the rendered file are client-injected. Static fetch tools and curl cannot see them and many plugins add them this way, so never say "no schema found" from a static fetch alone.
4. Time-sensitive types (Product, Offer) should be in server HTML.

## Testing workflow and confidence labels

1. Script: `python3 scripts/schema_validate.py page.html`.
2. Google's Rich Results Test on the live URL (renders JavaScript; shows eligible result types).
3. The Schema.org validator for the broader vocabulary check.
4. Search Console enhancement reports after deployment (takes days to weeks; the only place for real-world error counts).

Label each finding in the report:

| Label | Meaning |
|---|---|
| verified | An external validator or Search Console confirmed it |
| script-checked | Passed `schema_validate.py` only |
| assumed | Reasoned from documentation, not tested |

## Hook reuse

`validate_html(html, rendered_html=None)` in `scripts/schema_validate.py` returns a plain dict and has no side effects, so a PostToolUse or PreToolUse hook can import it instead of keeping a second validator. A hook must stay fail-open and fast.
