# Market cards

Linked sources checked 2026-12-22; open them again when a card is more than six months old. Lines without a link are working practice, not engine rules. Legal lines only flag scope and are not legal advice: a local lawyer confirms them, and personal data goes to `privacy-compliance`. Number, date and currency formats are in `translation-localization`; keyword normalisation belongs to `keyword-content-plan`.

## Türkiye (tr-TR)

- **AI results:** Google announced AI Mode and AI Overviews for Türkiye on 2026-02-18, as a gradual rollout ([Google blog](https://blog.google/intl/tr-tr/urun-duyurulari/turkiyede-ai-modu-ve-ai-bakisi-donemi-basliyor/)). Do not use "AI Overviews in Türkiye" data from before that date, and mark the date in before and after comparisons.
- **Yandex:** decide its budget from your own referral and conversion data. Public share estimates move too much between months to plan on.
- **Yandex and hreflang:** Yandex reads language versions only from the HTML head and no longer from the sitemap ([Yandex](https://yandex.com/support/webmaster/en/yandex-indexing/locale-pages)). If Yandex matters, tell `technical-seo` to use the head method.
- **Brand results:** search the brand name, alone and with "şikayet" and "yorum". Complaint platforms such as Şikayetvar can rank there; answer open complaints before spending on brand content.
- **Paid articles:** links in a paid placement (tanıtım yazısı) carry `rel="sponsored"` ([Google](https://developers.google.com/search/docs/crawling-indexing/qualify-outbound-links)).
- **Wording:** research with and without Turkish characters, and suffixed forms, but write the page in correct Turkish.

## DACH (de-DE, de-AT, de-CH)

- **Split:** start with one `de` set. Add `de-AT` or `de-CH` only for a real difference in price, delivery, law or vocabulary.
- **Impressum:** commercial digital services in Germany must keep provider details easy to recognise, directly reachable and always available ([§ 5 DDG](https://www.gesetze-im-internet.de/ddg/__5.html)). Link the page from every template footer. Check Austrian and Swiss rules separately.
- **Paid content:** hiding a commercial purpose can be unfair competition ([§ 5a UWG](https://www.gesetze-im-internet.de/uwg_2004/__5a.html)). Put a visible "Werbung" or "Anzeige" label on the page; `rel="sponsored"` alone speaks only to search engines.
- **Compounds:** research the closed compound, the hyphenated form and the split form as separate queries. Use the correct compound in the title and heading.
- **Swiss German pages:** `ss` instead of `ß`, prices in CHF, and local terms where they differ from Germany.
- **Address:** choose Sie or du once per market and keep it across titles, pages and forms.
- **Bing:** include it in the desktop and B2B baseline, and size the effort from your own data.

## Arabic (ar)

- **Direction:** set `dir="rtl"` on the `html` element, not in CSS; use logical CSS properties for layout ([W3C](https://www.w3.org/International/questions/qa-html-dir)).
- **Mixed text:** wrap Latin brand names, codes and phone numbers tightly in an element with `dir="ltr"`; use `bdi` when the direction is unknown until runtime ([W3C](https://www.w3.org/International/articles/inline-bidi-markup/)).
- **Titles and attributes:** markup does not work there. Isolate a Latin phrase with U+2066 (LRI) and close it with U+2069 (PDI); U+2067 opens a right-to-left phrase and U+2068 detects direction. Look at the real title in a browser tab and in a result.
- **Language variety:** track Modern Standard Arabic and each target dialect (Gulf, Egyptian, Levantine) as separate keyword lists. As a starting assumption use the standard form for legal, financial and B2B pages, and test dialect wording on consumer pages.
- **Country split:** use plain `ar` unless price, delivery or law differs; then use country codes such as `ar-SA` or `ar-AE`.
- **Digits:** choose one digit system per page and keep prices, dates and phone numbers consistent with it.
- **Review:** a native reader from the target country checks the rendered page, not only the text file.

## Fields for another market

- Search engines in your own referral data, and any engine that handles hreflang differently.
- Provider details, paid-content labels and other visible legal lines, each with a primary source and a check date.
- Spelling, script, word forms and address style; platforms that rank for brand queries.
