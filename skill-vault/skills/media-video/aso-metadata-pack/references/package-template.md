# Metadata package template

A package is two files in the same folder, by default `aso/<app-slug>/02-metadata/`:
- `metadata.json`: the machine-checked source of truth. The validator and the metadata lint hook read it.
- `metadata.md`: the human copy-paste view, generated from the JSON. Counters come from the validator output, never from hand counting.

## metadata.json schema

```json
{
  "app": "Acme",
  "date": "YYYY-MM-DD",
  "primary_keywords": ["to-do list", "task manager"],
  "competitor_brands": ["names you must never target"],
  "locales": {
    "en-US": {
      "primary_keywords": ["optional per-locale override"],
      "apple": {
        "title": "",
        "subtitle": "",
        "keywords": "",
        "promotional_text": "",
        "description": "",
        "whats_new": "",
        "screenshot_captions": ["", "", ""]
      },
      "google": {
        "title": "",
        "short_description": "",
        "full_description": "",
        "whats_new": "",
        "screenshot_captions": ["", ""]
      }
    }
  },
  "alternatives": {
    "en-US": {
      "apple": {"title": ["", ""], "subtitle": [""]},
      "google": {"title": [""], "short_description": [""]}
    }
  }
}
```
- Omit a platform you do not ship on; omit fields you are not changing.
- Locale keys are store locale codes (`en-US`, `de-DE`, `ja-JP`). For a single locale you may put `apple` and `google` at the top level instead of `locales`.
- Optional Apple fields: `iap_name`, `iap_description`, `event_name`, `event_short_description`, `event_long_description`. Optional Google field: `developer_name`.
- `competitor_brands` turns accidental competitor mentions into errors.

Validate:
```bash
python3 scripts/aso_tool.py validate --file aso/<app-slug>/02-metadata/metadata.json --format text
```
Exit 0 = no errors (warnings may remain and must be reviewed), 1 = errors, 2 = malformed input.

## metadata.md template

````markdown
# Store metadata: <App>

Date: <YYYY-MM-DD> · Locales: <list> · Validator: PASS, <n> warnings reviewed
Keyword source: <file or "assumed: category-based">

## Apple App Store (<locale>)

### Title (<count>/30 chars)
```
<title>
```
Alternatives: `<alt 1>` (<count>/30) · `<alt 2>` (<count>/30)

### Subtitle (<count>/30 chars)
```
<subtitle>
```
Alternatives: `<alt>` (<count>/30)

### Keyword field (<count>/100 bytes, commas, no spaces)
```
<keyword,field>
```

### Promotional text (<count>/170 chars), not indexed, editable without a release
```
<text>
```

### Description (<count>/4000 chars), not indexed, conversion only
```
<description>
```

### What's New (<count>/4000 chars)
```
<notes>
```

### Screenshot captions (indexed)
1. <caption> (<n> words)
2. ...

## Google Play (<locale>)

### Title (<count>/30 chars)
### Short description (<count>/80 chars)
### Full description (<count>/4000 chars) · primary keyword density <x>%
### What's New (<count>/500 chars)
### Screenshot captions

## Keyword map
| Keyword | Apple location | Google location | Confidence |
|---|---|---|---|

## Implementation
<console steps below, trimmed to the platforms in scope>

## Open items
- <warnings kept on purpose, placeholders awaiting verified data, assumptions>
````

## Applying the package

Apple (App Store Connect):
1. Promotional text: edit on the current version page; it goes live without a release.
2. Title, subtitle, keyword field, description, screenshots, What's New: create or open the next app version, paste per locale, submit the version for review. Title and subtitle live under the app information and version localisation pages.
3. Custom product pages: create each page, paste its promotional text and assets, submit it separately.

Google Play (Play Console):
1. Main store listing: paste title, short and full description per language; save and send for review. No app update is needed; changes usually appear within hours after review.
2. Custom store listings: create one per audience and paste its text.
3. What's New ships with the release in the release notes field.

Record what changed and when; ranking and conversion effects need 2-4 weeks to read.

## Self-check before handing over

- [ ] `validate` exits 0; every warning is fixed or listed under Open items with a reason
- [ ] Counters in `metadata.md` match the validator's COUNTS section
- [ ] Primary keyword in both titles; no word repeated across Apple title, subtitle and keyword field
- [ ] Keyword field: singular forms, no spaces, no competitor brands, no other platform names
- [ ] Google title and short description: no emoji, ALL CAPS, claims or calls to action
- [ ] Google full description: primary keyword in the first 300 characters, density 2-3%
- [ ] 2-3 alternatives for title, subtitle and short description
- [ ] No invented proof points; every number in the copy is confirmed by the user
- [ ] Each locale written from local keyword research, not translated word for word
- [ ] No placeholders left in fields that will be pasted
