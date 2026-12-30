# Locale formats, register and plural rules

Examples below were produced by CLDR-based formatters (`Intl` in a current runtime, CLDR 48). Formats change between CLDR releases; when a value matters, generate it with the formatter the product uses instead of copying from this table:

```bash
node -e 'const l="tr-TR"; console.log(new Intl.NumberFormat(l).format(1234567.891), new Intl.NumberFormat(l,{style:"currency",currency:"TRY"}).format(1234.5), new Intl.DateTimeFormat(l,{timeZone:"UTC"}).format(new Date(Date.UTC(2026,9,1))))'
python3 -c "from babel.numbers import format_currency; print(format_currency(1234.5, 'EUR', locale='de_DE'))"   # if Babel is installed
```

## Contents

1. Numbers, currency, percent, dates and times
2. Spaces and punctuation that matter
3. Register: formal and informal address
4. Plural categories
5. Text expansion and layout
6. Right-to-left scripts
7. Locale tags

## 1. Numbers, currency, percent, dates and times

Number 1234567.891, amount 1234.50 in the local currency, date 1 October 2026, time 14:05, percent 0.25.

| Locale | Number | Currency | Short date | Time | Percent |
|---|---|---|---|---|---|
| en-US | 1,234,567.891 | $1,234.50 | 10/1/2026 | 2:05 PM | 25% |
| en-GB | 1,234,567.891 | £1,234.50 | 01/10/2026 | 14:05 | 25% |
| tr-TR | 1.234.567,891 | ₺1.234,50 | 01.10.2026 | 14:05 | %25 |
| de-DE | 1.234.567,891 | 1.234,50 € | 1.10.2026 | 14:05 | 25 % |
| de-CH | 1'234'567.891 | CHF 1'234.50 | 1.10.2026 | 14:05 | 25% |
| fr-FR | 1 234 567,891 | 1 234,50 € | 01/10/2026 | 14:05 | 25 % |
| es-ES | 1.234.567,891 | 1234,50 € | 1/10/2026 | 14:05 | 25 % |
| it-IT | 1.234.567,891 | 1234,50 € | 01/10/2026 | 14:05 | 25% |
| pt-BR | 1.234.567,891 | R$ 1.234,50 | 01/10/2026 | 14:05 | 25% |
| nl-NL | 1.234.567,891 | € 1.234,50 | 1-10-2026 | 14:05 | 25% |
| pl-PL | 1 234 567,891 | 1234,50 zł | 1.10.2026 | 14:05 | 25% |
| ru-RU | 1 234 567,891 | 1 234,50 ₽ | 01.10.2026 | 14:05 | 25 % |
| ja-JP | 1,234,567.891 | ￥1,235 | 2026/10/1 | 14:05 | 25% |
| zh-CN | 1,234,567.891 | ¥1,234.50 | 2026/10/1 | 14:05 | 25% |
| hi-IN | 12,34,567.891 | ₹1,234.50 | 1/10/2026 | 2:05 pm | 25% |
| ar-EG | ١٬٢٣٤٬٥٦٧٫٨٩١ | ١٬٢٣٤٫٥٠ ج.م. | ١/١٠/٢٠٢٦ | ٢:٠٥ م | ٢٥٪ |

Long dates: tr-TR "1 Ekim 2026", en-US "October 1, 2026", de-DE "1. Oktober 2026".

Notes:

- Spanish, Italian and Polish skip the thousands separator in four-digit numbers (1234,50 €) and use it from five digits; do not "fix" it.
- Japanese yen has no minor unit: ￥1,235, not ￥1,234.50.
- Hindi groups by two after the first three digits (12,34,567).
- Arabic locales may use Arabic-Indic digits; whether the product does is a product decision, not a translator's.
- `01/10/2026` is 1 October in en-GB, fr, it, pt-BR and 10 January in en-US. In content read across locales, spell the month or use ISO 8601 (2026-10-01).
- `1.234` is one thousand two hundred thirty-four in de-DE and tr-TR and one point two three four in en-US.
- Convert formats, never values: do not convert currency amounts, units or time zones unless the brief asks. When converting units on request, keep the original in parentheses.

## 2. Spaces and punctuation that matter

- French uses a narrow no-break space (U+202F) as the thousands separator and a no-break space (U+00A0) before the currency sign and the percent sign; typographic French also puts one before `; : ! ?`. Do not collapse these to normal spaces, or lines break between the number and its unit.
- German and Russian use a no-break space between a number and the currency or percent sign.
- Quotation marks: English “…”, German „…“, French « … » (with no-break spaces inside), Turkish “…”, Japanese 「…」. Keep the project's style sheet if it says otherwise.
- Chinese and Japanese prose uses full-width punctuation (，。：？！); half-width stays inside code, numbers and quoted English.
- Turkish casing: lowercase i ↔ uppercase İ, lowercase ı ↔ uppercase I. "istanbul" uppercases to "İSTANBUL" in tr-TR and to "ISTANBUL" with a locale-agnostic function. Use locale-aware case functions in code and check all-caps headings by hand.
- Turkish puts the percent sign before the number (%25) and attaches case suffixes with an apostrophe to proper nouns and numerals ("Acme'nin", "2026'da").

## 3. Register: formal and informal address

| Language | Formal | Informal | Typical product default |
|---|---|---|---|
| Turkish | siz (Kaydedin) | sen (Kaydet) | UI buttons commonly use the bare imperative; body text follows the brand's choice, consistently |
| German | Sie | du | B2B and banking: Sie; many consumer apps: du |
| French | vous | tu | vous, except youth-oriented brands |
| Spanish | usted | tú (vos in parts of Latin America) | tú is common in consumer products; check the target market |
| Italian | Lei | tu | tu in most consumer UI |
| Portuguese (Brazil) | o senhor / a senhora | você | você |
| Japanese | keigo (です/ます and honorifics) | plain form | です/ます in UI and documentation |

Decide the register once, write it in the style sheet, and apply it to every string, including error messages and emails. Mixed address in one product reads as a defect. Match the existing product strings when updating a shipped product.

## 4. Plural categories

CLDR cardinal categories used for plural selection (CLDR 48). "other" is always required.

| Categories | Locales |
|---|---|
| other | id, ja, ko, ms, th, vi, zh |
| one, other | bg, da, de, el, en, et, fa, fi, hi, hu, nb, nl, sv, tr |
| one, many, other | ca, es, fr, it, pt |
| zero, one, other | lv |
| one, two, other | he |
| one, few, other | hr, ro, sr |
| one, two, few, other | sl |
| one, few, many, other | cs, lt, pl, ru, sk, uk |
| zero, one, two, few, many, other | ar |

Check a locale that is not listed: `node -e 'console.log(new Intl.PluralRules("xx").resolvedOptions().pluralCategories)'`.

Rules for translators:

- In ICU messages translate only the text inside the branches; keep the argument name, the type keyword (`plural`, `select`, `selectordinal`), the category keywords and `#`.
- Add the categories the target locale needs (Russian needs `few` and `many`), drop the ones it never selects only if the project's tooling accepts that.
- `many` in French, Spanish, Italian and Portuguese is selected for large round numbers (a million); libraries that use `Intl.PluralRules` expect the key.
- Ordinal plurals differ from cardinal ones (English: one, two, few, other for 1st, 2nd, 3rd, 4th; Turkish: other only).

## 5. Text expansion and layout

- Translations from English into German, French, Russian or Spanish often run noticeably longer (a quarter to a third is a common planning figure for running text; short labels can double). Chinese, Japanese and Korean often run shorter in characters but need more height.
- Buttons, tabs, table headers, subject lines and slide text boxes have hard limits. Shorten the wording before you shrink the font; never go below the deck's or design system's minimum size.
- Do not hyphenate or abbreviate labels in ways the locale does not use; ask for a layout change instead and list it in the delivery notes.
- Render slides, documents and UI after translation and look at them (office-visual-qa for office files, a browser screenshot for UI).

## 6. Right-to-left scripts

- Arabic, Hebrew, Persian and Urdu are written right to left; numbers and Latin runs inside them stay left to right.
- Keep strings in logical (typing) order. Never reverse characters or words by hand to make them "look right" in a left-to-right editor.
- Placeholders can move within the sentence; the rendering engine handles direction if the markup sets `dir` correctly. Report mirrored icons, arrows and progress direction as layout issues for the product team.

## 7. Locale tags

Use BCP 47 tags: language, optional script, optional region. `pt-BR` and `pt-PT`, `es-ES` and `es-419`, `zh-Hans` and `zh-Hant`, `sr-Cyrl` and `sr-Latn` are different targets with different spelling, vocabulary or script. A request for "Chinese" or "Portuguese" needs the market before work starts.
