# Reference example library

A category-tagged library of store creative examples (icons, screenshots, captions, paywalls) with performance labels. When writing screenshot captions or a visual brief, load the 3-5 examples that match the app's category and platform as few-shot references.

The library starts empty. It grows from finished listing experiments (the store-listing-experiment method writes one file per tested element) and from examples the user adds.

## Layout

```
references/ornekler/<category>/<YYYY-MM-DD>-<element>-<short-slug>.json
```
`<category>` is a lowercase store category slug, for example `productivity`, `health-fitness`, `finance`, `games-puzzle`.

## Entry schema

```json
{
  "category": "productivity",
  "element": "screenshot",
  "platform": "apple",
  "locale": "en-US",
  "description": "First screenshot: benefit headline 'Never miss a deadline' over a today view, dark background",
  "caption_text": ["Never miss a deadline"],
  "asset_path": "optional relative path or URL of an image the user owns",
  "performance": "won",
  "evidence": {
    "test": "native store listing experiment",
    "metric": "first-time installers",
    "lift_pct": 8.2,
    "confidence": "store report 90%",
    "dates": "2026-05-01..2026-05-21"
  },
  "learning": "Benefit headline beat the feature name in this category",
  "source": "own experiment"
}
```
- `element`: `icon`, `screenshot`, `caption`, `video`, `feature_graphic`, `paywall`, `short_description`.
- `platform`: `apple`, `google` or `both`.
- `performance`: `won`, `lost` or `unknown`. Use `unknown` for examples without a test result.
- `source`: `own experiment`, `user supplied` or `public listing observation`. Do not store third-party images; store a description and, if needed, a link.

## Where it lives

This folder ships with the plugin and is replaced when the plugin updates. For records that must survive updates, or when the plugin folder is read-only, keep the same layout in the project at `aso/ornekler/<category>/` and write new records there. Readers check both locations; project records win on conflict.

## Using it

1. List `references/ornekler/<category>/` and the project's `aso/ornekler/<category>/` for the app's category; fall back to the closest category.
2. Prefer `won` entries on the same platform, then `unknown`; read `lost` entries as what to avoid.
3. Put 3-5 entries in context before drafting captions or a visual brief, and name which ones you used.
4. Never copy another app's wording; reuse the pattern, not the text.
