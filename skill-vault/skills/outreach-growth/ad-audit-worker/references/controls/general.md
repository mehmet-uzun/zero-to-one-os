# Slice: other platforms (fallback catalog)

Use for any platform without its own catalog (marketplace retail ads, forum or community ads, pin or visual-discovery ads, ephemeral-message ads, microblog ads, assistant-surface ads, regional platforms). Categories: `measurement`, `structure`, `creative`, `audience`, `budget`, `policy`.
This catalog gives lower confidence. Say so in `recovery_hints`: a platform-specific catalog is a better evidence base. Treat unfamiliar platform facts as `unknown` unless supplied or sourced; load an adjacent-channel evidence gate before asserting current buying, eligibility, measurement or creative rules.

| ID | Category | Sev | Check | Pass when | Evidence |
|---|---|---|---|---|---|
| GEN-01 | measurement | critical | Conversion tracking verified | a test conversion reaches the platform; the definition matches the business outcome | test record |
| GEN-02 | measurement | high | Attribution window stated and comparable | window cited with each figure; platform vs source gap explained | report |
| GEN-03 | structure | medium | Structure follows objective and audience | few units, clear naming, no duplicated audiences competing | structure export |
| GEN-04 | creative | medium | Variants and refresh | at least 3 distinct variants per unit; fatigue watched | inventory |
| GEN-05 | audience | medium | Exclusions and retargeting windows | customers and recent converters excluded; windows by funnel stage | audience list |
| GEN-06 | budget | high | Budget supports learning and has a stop rule | event volume adequate; test has stop condition | spend, events |
| GEN-07 | policy | high | Account in good standing; category rules checked | no open restrictions; sector rules reviewed | status |
| GEN-08 | structure | info | Marketplace specifics (if retail ads) | product feed quality, search term vs product targeting, break-even ACoS from margin | feed, terms |
