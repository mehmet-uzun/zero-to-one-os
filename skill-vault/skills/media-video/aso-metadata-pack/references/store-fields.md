# Store fields, limits and policy rules

Last verified: 2026-03, against developer.apple.com and support.google.com. Re-verify before quoting a limit to a client or when this date is more than 6 months old. `scripts/aso_tool.py` encodes the same numbers; update both together.

## Field limits

| Field | Apple App Store | Google Play | Indexed for search | Change needs a new app version |
|---|---|---|---|---|
| Title / App name | 30 chars (min 2) | 30 chars | Yes, strongest signal on both | Apple: yes. Google: no (listing review only) |
| Subtitle | 30 chars | n/a | Yes | Apple: yes |
| Short description | n/a | 80 chars | Yes | Google: no |
| Keyword field (hidden) | 100 **bytes**, comma-separated | does not exist | Yes | Apple: yes |
| Promotional text | 170 chars | n/a | **No** (Apple confirmed) | No, editable any time |
| Description | 4,000 chars, plain text | 4,000 chars, light HTML allowed | Apple: **No**. Google: **Yes, heavily** | Apple: yes. Google: no |
| What's New | 4,000 chars | 500 chars | No | ships with the release |
| Screenshot caption text | no limit, keep 5-7 words | no limit | Apple: yes (since June 2025, extracted from images). Google: no | Apple: yes |
| In-app purchase name / description | 35 / 55 chars | n/a | Name: yes | separate review |
| In-app event name / short / long | 30 / 50 / 120 chars | n/a (promotional content instead) | Name and short: yes | separate review |
| Developer name | not indexed | 64 chars, partial | | |

_Last verified: 2026-03. Re-verify against the official source before relying on it._

**Bytes, not characters.** Apple's keyword field is measured in UTF-8 bytes. Latin letters cost 1 byte; accented Latin letters 2; Arabic, Cyrillic and Greek 2; Chinese, Japanese and Korean 3. A 100-byte field holds about 33 CJK characters.

## What each store indexes

| Field | Apple indexed? | Google indexed? |
|---|---|---|
| Title | Yes | Yes (strongest signal) |
| Subtitle / short description | Yes | Yes |
| Keyword field | Yes (hidden) | Does not exist |
| Long description | No | Yes (heavily) |
| Screenshot captions | Yes (since 2025) | No |
| In-app events | Yes | N/A (promotional content instead) |
| Developer name | No | Partial |
| IAP names | Yes | Yes |

_Last verified: 2026-03. Re-verify against the official source before relying on it._

Consequences for writing:
- Apple: every searchable word lives in title, subtitle, keyword field, captions or IAP names. The long description and promotional text are for conversion only.
- Apple indexes each word once and combines words across title, subtitle and keyword field. Never repeat a word across those three fields; singular and plural are matched together, so keep one form.
- Google: no hidden field. Keywords must appear in visible text; the full description carries them. Google uses language understanding and penalises stuffing.

## Google Play prohibited content (enforced since 2021)

Title, icon and developer name:
- Emojis, emoticons, repeated special characters
- ALL CAPS, unless it is a registered brand
- Performance or ranking claims: "top", "best", "#1", "free", "no ads"
- Misleading store performance or endorsement
- Calls to action: "download now", "install now", "update now", "play now"

Short description:
- The same performance claims and calls to action
- Unattributed testimonials

Screenshots, feature graphic, video:
- Time-sensitive taglines and calls to action
- Must show the real app

_Last verified: 2026-03. Re-verify against the official source before relying on it._

## Apple metadata rejection triggers (App Review Guidelines)

| Guideline | Trigger |
|---|---|
| 2.3.1 | Hidden features, misleading marketing, false pricing |
| 2.3.2 | In-app purchases not disclosed in description or screenshots |
| 2.3.3 | Screenshots that do not show the app in use (only splash or login) |
| 2.3.4 | Preview videos with non-app content |
| 2.3.5 | Wrong category |
| 2.3.7 | Keyword stuffing: trademarks, competitor names, pricing, irrelevant terms |
| 2.3.8 | Metadata not suitable for all audiences (must suit a 4+ rating) |
| 2.3.10 | Other platform names or imagery (for example Android) |
| 2.3.12 | Generic What's New text for significant changes |
| 2.3.13 | Inaccurate in-app event metadata |

Also: no unverifiable claims in the subtitle; the app name must be unique and free of trademarks, competitor names and pricing.

_Last verified: 2026-03. Re-verify against the official source before relying on it._

## Variant pages

| | Apple custom product pages | Google custom store listings |
|---|---|---|
| Maximum | 70 plus the default page | 50 (100 for some partners) |
| What can differ | Screenshots, promotional text, app previews, deep links | Title, short and full description, icon, screenshots, feature graphic, video |
| Targeting | Ad campaigns and links; shown in organic search since July 2025 | Country, pre-registration, install state, ad campaigns, churned users (28+ days inactive) |
| Keyword rule | Each keyword combination may belong to only one custom page | Text is indexed per listing |
| Review | Each page is reviewed separately from app updates | Reviewed with the listing |

Write variant text with the same rules and validate it the same way; a variant page is a separate `metadata.json` locale entry or package.

_Last verified: 2026-03. Re-verify against the official source before relying on it._

## Native listing tests (what text you can test)

| | Apple product page optimization | Google store listing experiments |
|---|---|---|
| Testable | Icon, screenshots, preview video | Icon, feature graphic, screenshots, video, short and full description |
| Not testable | Title, subtitle, description, keywords | Title |
| Variants | Up to 3 treatments vs original, 1 test at a time, max 90 days | Up to 3 variants plus control, at least 7 days |

Title and subtitle alternatives on Apple are therefore compared before and after a release, not in a native test. Plan tests with the store-listing-experiment method.

_Last verified: 2026-03. Re-verify against the official source before relying on it._

Sources: developer.apple.com/app-store/product-page/, developer.apple.com/app-store/search/, developer.apple.com/app-store/review/guidelines/, support.google.com/googleplay/android-developer/answer/4448378, support.google.com/googleplay/android-developer/answer/9898842.
