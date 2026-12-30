---
name: international-seo
description: "International and multilingual SEO plan: country or language pages, ccTLD vs subfolder, localized keyword research, per-market measurement. Hreflang errors go to technical-seo. TR: çok dilli SEO, yurt dışı SEO, hreflang hangi yapı, Almanya için SEO."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# International SEO

Decide which markets and languages get their own pages, where those pages live, what is researched and written locally, and how each market is measured. This method decides and routes; the neighbouring methods do the detailed work.

## When to use
- A site opens to a new country or language ("we are entering Germany, what do we do for SEO").
- Choosing between a country domain, a subfolder and a subdomain, or between one language page and several country pages.
- A translated section exists but gets no traffic in its market.

## When not to use
- Validating or repairing hreflang, wrong-language results, parity between versions: `technical-seo` (hreflang mode).
- Translating a text: `translation-localization`. App store listings: `aso-metadata-pack`.
- Choosing which country to enter as a business: `market-opportunity-research`.

## Steps
1. **Check that the market is real.** The offer must be buyable there: delivery or access, price, payment, support language, legal pages. Read demand from search console data split by country and query language, and from sales or support contacts. No offer in the market means no market pages; say so and stop.
2. **Choose language pages or country pages.** Start with one page set per language. Split a language by country only where the content really differs: price or currency, law, product range, vocabulary. Swapping a country name is not a difference. Google asks for one preferred version when same-language pages are similar.

   | Situation | Page set |
   |---|---|
   | Same offer and wording across countries | one per language (`de`) |
   | Different price, law, stock or wording | one per country (`de-DE`, `de-CH`) |
   | Demand seen, offer not ready | none; keep on the watch list |

3. **Choose the URL structure** once for the whole site and record why.

   | Option | Fits | Cost |
   |---|---|---|
   | Subfolder `example.com/de/` | default: one team, one host | weaker country signal |
   | Country domain `example.de` | long-term commitment, own local operation | one country only, separate upkeep and authority work |
   | Subdomain `de.example.com` | separate platform or hosting is unavoidable | harder to run as one site |
   | Parameter `?loc=de` | never | Google advises against it |

   Keep a working structure: moving an indexed site only to follow this table costs more than it gains. Do not redirect by IP or browser language; show a visible language switcher with crawlable links.
4. **Research keywords again in every language** with `keyword-content-plan`, set to the target country and language. Never translate the source list: native speakers name the product differently, intent and page type can differ, and one language splits by country (car: `coche` in Spain, `carro` or `auto` across Latin America). Seeds come from local competitors, local autocomplete and customer wording. A source keyword without local demand gets no page.
5. **Split facts from local content.** Verified product facts stay shared and identical. Titles, headings, examples, proof, prices, contact details and legal lines are written for the market. A fluent reviewer signs off each page before indexing; bulk unreviewed translation can fall under scaled content abuse. Launch a small complete set (home, top commercial pages, their support content), not the whole site half translated.
6. **Apply the market card** in [references/market-cards.md](references/market-cards.md) (Türkiye, DACH, Arabic). For any other market, fill the field list at the end of that file from primary sources, with dates.
7. **Hand over.** Hierarchy, slugs and internal links to `site-information-architecture`; hreflang, canonicals and equivalence checks to `technical-seo`, with the list of page clusters and codes from steps 2 and 3; number and date formats to `translation-localization`; personal-data rules to `privacy-compliance`.
8. **Measure per market.** Set a baseline before launch and report every market on its own: indexed pages, impressions and clicks for that country and folder, non-brand queries, conversions. Never blend markets into one score or average position. AI answer visibility is a separate prompt set per language in `geo-citability`. Name the weakest version and its next action.

## Output format
Market table (market, language, evidence of demand, offer ready yes or no, page set, URL pattern), keyword source per language, shared facts versus local content, handover list, and one baseline row per market. Label each number with its source; write `unknown` where data is missing.

## Verification
- Every planned country page names the content difference that justifies it.
- Every target keyword has a local source, not a translation of the original list.
- Each launched version has a named reviewer, passes the `technical-seo` hreflang mode and has its own baseline.

## Pitfalls
- Do not treat hreflang or the `lang` attribute as proof of language: Google reads the visible content. Translated menus around untranslated text are duplicates.
- Do not carry a market share figure or a threshold from one country to another.
- Do not present the legal lines in the market cards as legal advice.

## References
- [references/market-cards.md](references/market-cards.md): Türkiye, DACH and Arabic checks
- Google: [multi-regional sites](https://developers.google.com/search/docs/specialty/international/managing-multi-regional-sites), [localized versions](https://developers.google.com/search/docs/specialty/international/localized-versions), [spam policies](https://developers.google.com/search/docs/essentials/spam-policies)
