# Test log and example library record

## Test log (one file per test)

Save as `aso/<app-slug>/03-test/<YYYY-MM-DD>-<element>-<short-name>.md` unless the caller named the file. Use real dates from `date +%Y-%m-%d`. Fill everything above `## Result` before launch; fill the rest when the test ends.

```markdown
# Test: <short name>

- Test ID: <platform>-<YYYY-MM-DD>-<element>
- Platform / locales: <iOS | Google Play> / <en-US, de-DE ...>
- Element: <icon | screenshots | video | feature graphic | short description | full description>
- Type: <native experiment | before/after (directional)>
- Hypothesis: If we change <X to Y>, then <metric> will increase by <Z%>, because <evidence>.
- Primary metric: <platform conversion rate | first-time installers | retained first-time installers>
- Decision rule: <platform verdict at N% threshold>
- Baseline: <rate> (<source, date range>)  [verified | estimated | assumption]
- Sample size: <n per arm> x <arms>, inputs: MDE <x>, confidence <x>, power <x>
- Planned window: <start YYYY-MM-DD> to <end YYYY-MM-DD> (<days> days)
- Concurrent changes during window: <none | list>

## Variants
| Arm | Description | Asset reference |
|---|---|---|
| Control | <current> | <file or link> |
| Treatment A | <change> | <file or link> |

## Result
| Arm | Visitors | Conversions | Rate | Lift vs control | Platform verdict |
|---|---|---|---|---|---|
| Control | | | | - | |
| Treatment A | | | | | |

- Cross-check (two-proportion z-test): z = <>, p = <>, CI(diff) = [<>, <>]
- Decision: <apply A | keep control | inconclusive, next test>
- Applied on: <YYYY-MM-DD>; post-apply monitoring until <YYYY-MM-DD>

## Learnings
- <what this says about the audience, one line each>
- <next hypothesis this suggests>
```

## Example library record (one JSON file per tested element)

Path: `../aso-metadata-pack/references/ornekler/<category>/<YYYY-MM-DD>-<element>-<short-slug>.json` (relative to this skill's folder). The schema owner is `aso-metadata-pack/references/ornekler/README.md`; if it changes, follow it over this copy. Filled example for a finished icon test:

```json
{
  "category": "productivity",
  "element": "icon",
  "platform": "apple",
  "locale": "en-US",
  "description": "Saturated background with a filled glyph, replacing a muted grey background with a line glyph",
  "caption_text": [],
  "asset_path": "",
  "performance": "won",
  "evidence": {
    "test": "native store listing experiment",
    "metric": "conversion rate",
    "lift_pct": 11.6,
    "confidence": "store report 90%",
    "dates": "2026-01-06..2026-01-20"
  },
  "learning": "Saturated backgrounds stand out in a muted category grid",
  "source": "own experiment"
}
```

Field rules:
- `element`: one of `icon`, `screenshot`, `caption`, `video`, `feature_graphic`, `paywall`, `short_description`. Tests of other fields (full description, title before/after) stay in the project test log only.
- `platform`: `apple`, `google` or `both`.
- `performance`: `won`, `lost` or `unknown` (inconclusive, or before/after comparisons, which are directional).
- `source`: `own experiment` for native tests.
- Describe assets in words; set `asset_path` only for images the user owns. Never copy other apps' assets into the library.
