# Slice: short-video ads platform

Platform slice `short-video` (vertical native video, creator content, optional shop integration). Categories: `measurement`, `creative`, `structure`, `bidding_budget`, `policy`.

| ID | Category | Sev | Check | Pass when | Evidence |
|---|---|---|---|---|---|
| SHV-01 | measurement | critical | Browser event source and server-side events | recent valid events; click identifier passed server-side; dedup in place | diagnostics |
| SHV-02 | creative | high | Native vertical format | full-screen vertical, safe zones respected, captions present | asset specs |
| SHV-03 | creative | high | Hook in the first seconds, distinct per variant | hook, demonstration or proof, native style, CTA, placement-safe crop | creative review |
| SHV-04 | creative | high | Creative test capacity and fatigue | enough fresh variants; fatigue tracked on frequency, CTR and completion together | trend export |
| SHV-05 | creative | medium | Creator-style or boosted organic content tested | rights, music licensing and testimonial claims cleared; unknown proof `needs_substantiation` | rights record |
| SHV-06 | creative | medium | Views and CTR are not read as conversion wins | decisions use the named downstream measure | report |
| SHV-07 | structure | medium | Structure and automated campaign use intentional | few units; automated formats used with clear learning evidence | structure export |
| SHV-08 | bidding_budget | high | Bid and budget match volume and target CPA | budget supports the event volume needed to learn | spend, events |
| SHV-09 | policy | medium | Placement, dayparting and shop-integration settings intentional | settings documented | settings |
| SHV-10 | measurement | medium | API responses checked | request errors inside HTTP 200 handled; long IDs kept as strings (integration-driven accounts only) | integration log |
