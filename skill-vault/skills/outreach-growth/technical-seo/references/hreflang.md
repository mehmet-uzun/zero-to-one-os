# Hreflang reference

## Validation rules

1. **Self-reference.** Every page lists itself. The self URL must equal the page's canonical URL exactly. Google asks every version to list itself along with the others.
2. **Return tags.** If A lists B, B must list A. Check the full mesh. Google ignores a pair that does not point both ways and still processes the versions that do. This is the most common error; check it first.
3. **x-default.** Recommended when a selector or fallback page exists. One per set, and it needs return tags like any alternate.
4. **Language codes.** ISO 639-1 two-letter, lowercase (`en`, `fr`, `ja`); values are case-insensitive, so a case difference is style, not an error (the script lists it as info). Wrong: `eng`, `jp` (Japanese is `ja`), `iw`, underscores (`en_US`). An optional ISO 15924 script subtag is valid: `zh-Hans`, `zh-Hant`, `zh-Hans-US`. Prefer script codes when targeting a script.
5. **Region codes.** ISO 3166-1 alpha-2 after the language: `en-GB`, `pt-BR`. A region alone is invalid (`be` is the Belarusian language). Wrong: `en-uk` (use `GB`), `EU`, `UN`, `es-LA`, UN M.49 numerics such as `es-419` (list specific countries).
6. **Canonical alignment.** Hreflang belongs on canonical URLs. A page whose canonical points elsewhere has its hreflang ignored. A cross-language canonical silently de-indexes translated pages.
7. **Protocol and slash consistency.** One protocol across the set; match the canonical's trailing-slash form.
8. **Targets must be fetchable.** Absolute URLs that return 200, are indexable, self-canonical and not redirecting.
9. **One method.** Use HTML head, HTTP `Link` header or XML sitemap, not two that disagree. The head suits small sites, the header suits non-HTML files, the sitemap suits large or cross-domain sets.

Google does not use hreflang or `lang` to detect a page's language; the visible text decides. Yandex reads hreflang from the HTML head and no longer supports the sitemap form (https://yandex.com/support/webmaster/en/yandex-indexing/locale-pages), so use the head when it is a target. A multilingual plugin and an SEO plugin can both print a set: count the blocks and keep one. No proven effect of hreflang on AI answer engines.

Hreflang is a hint, not a directive. Locale-signal heuristic (not a confirmed ranking order): country-code domain, then hreflang, then server location, then on-page language, currency and addresses. Search Console's International Targeting report and country setting were removed in 2022, so do not recommend them. Do not redirect by IP in a way that traps users or crawlers in one version; offer a banner or selector.

## Severity table

| Issue | Severity | Fix |
|---|---|---|
| No self-reference | Critical | Add the page's own URL to its set |
| Missing return tag | Critical | Add matching tags on every alternate |
| Cross-language canonical | Critical | Each version canonicalises to itself |
| Invalid language or region code | High | Replace with the correct code |
| Hreflang on a non-canonical URL | High | Move it to the canonical URL |
| Alternate redirects, 404s or is noindex | High | Point to a live, indexable URL |
| Method signals disagree | High | Keep one method |
| No x-default where a fallback exists | Medium | Point it at the selector or default version |
| http and https mixed | Medium | Standardise on https |
| Trailing-slash mismatch | Medium | Match the canonical |

## Sitemap form

```xml
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">
  <url>
    <loc>https://example.com/page</loc>
    <xhtml:link rel="alternate" hreflang="en-US" href="https://example.com/page"/>
    <xhtml:link rel="alternate" hreflang="fr" href="https://example.com/fr/page"/>
    <xhtml:link rel="alternate" hreflang="x-default" href="https://example.com/page"/>
  </url>
  <!-- every alternate gets its own <url> with the full set, itself included -->
</urlset>
```
Declare the `xhtml` namespace; split files at 50,000 URLs or 50 MB uncompressed.

Rules: https://developers.google.com/search/docs/specialty/international/localized-versions

## Content equivalence between versions

Run on a few representative page clusters. Page existence counts most, then SEO elements, then structure, then freshness.

| Dimension | Acceptable variance | Severity if failing |
|---|---|---|
| Equivalent page exists in every declared language | none | High |
| Localised title tag (not left in the source language) | none | High |
| Structured data present and localised | same types and key properties | High |
| Meta description localised, within limits | localised | Medium |
| Section count (H2/H3) | plus or minus 1 | Medium |
| FAQ item count | plus or minus 2 | Medium |
| Images with localised alt text | exact | Medium |
| Word count against the expected ratio | plus or minus 30% | Low |

Expected length ratio against English: German 1.25 to 1.35, French and Spanish 1.15 to 1.25, Japanese 0.75 to 0.90, Chinese 0.70 to 0.80. A translation clearly shorter than the source probably lost content; a Japanese version longer than English probably carries padding.

Translation freshness (source updated after the translation): up to 7 days fine, 8 to 30 low, 31 to 90 medium, over 90 high. Compare modification timestamps, front-matter dates or content hashes of the source.

Parity score out of 100: page existence 30, SEO elements 30, structure 25, freshness 15. Bands: 90+ excellent, 70 to 89 minor gaps, 50 to 69 significant, under 50 failing.

Also look for: wrong-jurisdiction legal references, currency or unit mismatches, untranslated navigation or buttons, and a `lang` attribute (or `inLanguage` in structured data) that does not match the body. Unreviewed machine translation across many pages is treated as scaled content abuse; machine translation reviewed by a fluent speaker is fine, and machine-translated interface strings are localisation, not content.

## Locale formats

Number, date and currency forms per locale live in one place: `references/locale-formats.md` of the `translation-localization` method. For a locale missing there (de-AT, es-MX, ko-KR), generate the form with the CLDR formatter command at the top of that file; do not write it from memory.

Check prices, statistics, dates in posts and copyright lines, and phone numbers (international format with the right country code) against the page's declared locale.
