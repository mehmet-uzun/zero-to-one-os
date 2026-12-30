# Glossary, do-not-translate list and style sheet

Settle terminology before translating. The terms nobody thought to check are the ones that drift between pages, strings and translators.

## Glossary CSV (read by `scripts/l10n_check.py --glossary`)

```csv
source,target,dnt,note
Acme Cloud,,yes,product name; never translated or inflected inside the name
API key,API anahtarı,,
workspace,çalışma alanı,,UI label in Settings; must match the shipped UI
invoice,fatura,,
sign in,oturum aç,,verb; noun form "oturum açma"
```

| Column | Meaning |
|---|---|
| source | Term as it appears in the source language. Matching is case-insensitive and allows suffixes. |
| target | Required rendering in the target language. Leave empty for do-not-translate rows. |
| dnt | `yes` when the term stays exactly as in the source: product and company names, feature names the brand keeps in the source language, code identifiers, CLI flags, file names, units of measure symbols. Matching in the target is case-sensitive. |
| note | Part of speech, context, where the term appears in the UI, forbidden alternatives. |

How the checker uses it:

- `dnt` rows: the target must contain the term verbatim at least as often as the source does (ERROR otherwise).
- Rows with a `target`: if the source term occurs and the target rendering does not, the checker warns. Prefix matching tolerates suffixes ("fatura" matches "faturanızı"), which matters for agglutinative languages such as Turkish, Finnish and Hungarian. Inflect the term as the grammar needs; do not force the bare form into a sentence.

Keep one glossary per language pair and product. When a reviewer changes a rendering, change the glossary in the same piece of work, not only the one file.

## Unlisted terms

- Look for an established rendering first: the product's shipped UI strings, the platform vendor's localized documentation for the same concept, the target market's standard industry term.
- If there is no established rendering, keep the source term (with a short gloss on first use when the reader needs it) and list it under **Pending terms** in the delivery notes with a suggested rendering. Never invent a rendering inline.

## Style sheet (one page per language pair)

```markdown
# Style sheet: en -> tr-TR (Acme)

Register: siz in body text and emails; bare imperative on buttons (Kaydet, Gönder).
Audience: small-business owners; avoid developer jargon outside the API docs.
Numbers and dates: tr-TR formats (1.234,50; 01.10.2026; %25). Currency amounts never converted.
Capitalization: sentence case in headings and buttons; product names as in the glossary.
Quotation marks: “…”. Apostrophe before suffixes on names and numerals (Acme'nin, 2026'da).
Placeholders: never attach a suffix to a runtime value; rephrase ("{name} adlı kullanıcı").
Length: buttons at most 20 characters; email subject at most 60 characters.
Do not translate: everything marked dnt in glossary.csv; code, CLI flags, paths, URLs, e-mail addresses.
Review: legal and pricing pages need a native reviewer before release.
```

## Delivery notes template

```markdown
Translation: <source file> (<source locale>) -> <target file> (<target locale>)
Path: whole document | pair update (<scope from brief>) | i18n keys (<n> keys in <n> files)
Register and audience: <decision>
Glossary decisions: <term -> rendering, why>
Pending terms: <term: suggested rendering, reason> | none
Adaptations (transcreation): <source passage -> target passage, reason> | none
Locale-specific link targets: <source URL -> target URL> | none
Checks: l10n_check.py <mode> exit <n> (<summary>); back-translation <done by fresh subagent | not done: reason>; render check <done | not applicable>
Needs native or specialist review: <items and why> | none
Status: DRAFT until the review above is done | final
```
