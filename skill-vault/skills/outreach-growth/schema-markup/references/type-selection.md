# Choosing schema for a page

Mark up what is on the page, nothing else. Every value you put in markup must be visible to users or be a true property of the page.

## Content type to schema set

| Page | Primary | Supporting |
|---|---|---|
| Home | Organization, WebSite | BreadcrumbList not needed |
| Blog post, guide | Article or BlogPosting | BreadcrumbList, Person (author), ImageObject if licensable |
| News | NewsArticle | BreadcrumbList, Person, Organization |
| Product | Product, Offer | AggregateRating and Review only if real and visible, BreadcrumbList, ProductGroup for variants |
| Category or hub | CollectionPage or ItemList | BreadcrumbList |
| Service | Service | Organization or LocalBusiness as provider, Review if real |
| Local location | LocalBusiness subtype | OpeningHoursSpecification, GeoCoordinates, Review if real |
| Software | SoftwareApplication or WebApplication | Offer, Review if real |
| Video | VideoObject (one indexable watch page per video, and a thumbnail URL that stays the same and does not expire: [guide](https://developers.google.com/search/docs/appearance/video)) | Clip for key moments, Article if embedded in an article |
| Event | Event | Offer, Place, Organization |
| Job | JobPosting | Organization |
| Course list | ItemList of Course | Organization |
| Author or team | ProfilePage with Person | sameAs to real profiles |
| Genuine user Q and A | QAPage | Person |
| Company FAQ | no markup needed | FAQ markup gives no Google result |
| Step-by-step guide | no how-to markup | Use clear step headings |
| Alternative or comparison page | WebPage or Article with ItemList | BreadcrumbList |
| Testimonial page | Review nodes attached to the reviewed entity | Person |

A Review must be attached to what it reviews (nested in or referencing the Product, Service or business). A free-floating Review is not connected.

## Implementation priority

| Tier | Types | Why |
|---|---|---|
| P0 foundation | Organization, WebSite, BreadcrumbList | Entity identity and navigation for every site |
| P1 content | Article, Person, ProfilePage | Editorial pages and authorship |
| P2 commercial | Product, Offer, Review, AggregateRating, Service | Revenue-bearing results |
| P3 authority | sameAs links, Person depth | Entity clarity; no ranking promise |
| P4 specialized | Industry and niche types | Only where a result exists |

## Stacking rules

- Several types on a page are fine when each matches real content.
- BreadcrumbList on every page that shows breadcrumbs; it must match them.
- Article, BreadcrumbList and Person is the common set for posts.
- Do not put Product on a page that does not sell or review one.
- Do not nest unrelated types (Product inside Article). Reference by `@id` instead.
- One entity, one node: if the organization is also a local business, declare one node with the local type, not two competing ones.

## Combining with a graph

Use one script with `@graph` and shared `@id` references so entities link instead of repeating:

```json
{"@context": "https://schema.org", "@graph": [
  {"@type": "Organization", "@id": "https://example.com/#org", "name": "Acme", "url": "https://example.com/"},
  {"@type": "WebSite", "@id": "https://example.com/#site", "url": "https://example.com/", "publisher": {"@id": "https://example.com/#org"}},
  {"@type": "Article", "headline": "Title", "author": {"@type": "Person", "name": "Jane Roe"}, "publisher": {"@id": "https://example.com/#org"}}
]}
```

Separate script tags per type work equally well. Do not mix both styles for the same entity.

## Placement by stack

| Stack | Where |
|---|---|
| Static HTML | Inline script in head, via an include for site-wide nodes |
| WordPress | SEO plugin output for Article and Organization; custom blocks or theme code for the rest; avoid two plugins emitting the same type |
| Webflow and similar | Custom head code per page or generated from CMS fields |
| Shopify and similar | Platform Product markup exists; add Organization and Article; check for duplicate Product nodes |
| Framework apps (React, Next, Vue) | Render the script on the server from real data fields. Avoid injecting it after load, and avoid tag-manager injection for time-sensitive types |
| Custom CMS | Template that reads true field values, never hard-coded copy |

Site-wide: Organization and WebSite in the template. Per page: content nodes and BreadcrumbList.

## Cache and generation hygiene

Generate markup from the same data that renders the visible page, so price, availability, dates and authors cannot drift. Cached pages must refresh markup with the content.
