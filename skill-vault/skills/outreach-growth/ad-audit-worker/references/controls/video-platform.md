# Slice: video ads platform

Platform slice `video` (long and short video inventory, connected TV, shorts, video-led demand generation). Report it as its own platform even when the data comes from the same API as the search slice. Categories: `measurement`, `structure`, `audience`, `creative`, `budget`, `policy`.

| ID | Category | Sev | Check | Pass when | Evidence |
|---|---|---|---|---|---|
| VID-01 | measurement | critical | Conversion setup and view-based attribution understood | conversion actions defined; view-through contribution labeled and not mixed into click-based CPA | conversion list, report definitions |
| VID-02 | measurement | medium | Brand-lift or incrementality evidence where budget is large | a lift or holdout study exists, or the gap is stated | study record |
| VID-03 | structure | high | Campaign type matches the goal | awareness, consideration and action formats not confused; objective aligned with bidding | campaign list |
| VID-04 | audience | medium | Audience signals and exclusions | custom segments and exclusions set; overlap with search and social understood | audience list |
| VID-05 | creative | high | Hook in the first seconds; skippable vs non-skippable fit | hook tested; length per format; vertical and horizontal coverage | asset list |
| VID-06 | creative | medium | Format coverage: shorts, in-stream, connected TV | formats used with a purpose | placement report |
| VID-07 | budget | medium | Frequency control | frequency capped or monitored by audience | reach report |
| VID-08 | policy | high | Brand-safety controls and content exclusions | inventory type and exclusions chosen deliberately | settings |
| VID-09 | measurement | medium | Experiment on creative or audience | at least one controlled test per quarter, or the gap stated | experiment record |
