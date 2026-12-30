# Localization

Rule: localize from local keyword research, not by translating the source copy. People in each market search with their own words, word order and script mix; a literal translation of a good English keyword is often a term nobody types.

## Steps per locale

1. List the local search terms: native-speaker input, the store's own search suggestions in that storefront, and local competitors' titles and subtitles (the keyword researcher can collect these per country with `store-search --country <cc>`).
2. Pick the primary and secondary keywords for that locale; they may differ from the source locale.
3. Write title, subtitle or short description, and keyword field for the locale from those terms. Keep the brand spelling consistent.
4. Recalculate the Apple keyword field budget in bytes for the script:

| Script | Bytes per character | Approx. characters in 100 bytes |
|---|---|---|
| Basic Latin | 1 | 100 |
| Accented Latin (e, u, n with marks) | 2 for accented letters | 70-95 |
| Cyrillic, Greek, Arabic, Hebrew | 2 | 50 |
| Chinese, Japanese, Korean | 3 | 33 |

5. Expect length changes for visible fields: German and French copy usually runs 20-30% longer than English, CJK shorter. Rewrite to fit; never truncate mid-word.
6. Add the locale under `locales` in `metadata.json` and run the validator; it checks every locale separately, including bytes.

## Notes by market type

- Mixed-script markets (for example Japanese): users search in kanji, kana and English loanwords; cover the forms people actually type.
- Compound-word languages (for example German): compounds eat characters; prefer the shorter common form.
- Markets with language protection rules may expect local terms over English ones.
- Apple storefronts index some additional locales per country; check the store's current locale table before assuming one locale per country.

## Verification

- `validate` passes for every locale
- Each locale's keyword map lists the source of its terms (native speaker, store suggestions, competitor titles) with a confidence label
- A native speaker has read the visible fields
