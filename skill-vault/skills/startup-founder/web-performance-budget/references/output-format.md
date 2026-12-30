# Output format

Copy and fill. Bottom line first; every number names its source (lab or field), tool version and profile.

```markdown
# Page performance: <page or template> (<date>)

**Bottom line:** <pass/fail against budget in one sentence; top problem and expected gain>

## Context
- URL(s): <url>             Build: <commit or version>
- Lab: Lighthouse <version>, <mobile|desktop>, <throttling>, median of <n> runs
- Field: <source, period, p75>  (or "no field data")

## Metrics
| Metric | Field p75 | Lab median (before) | Lab median (after) | Budget | Status |
|---|---|---|---|---|---|
| LCP | | | | <= 2.5 s | |
| INP | | n/a (TBT proxy) | | <= 200 ms | |
| CLS | | | | <= 0.1 | |
| TBT | n/a | | | <= 200 ms | |
| Performance score | n/a | | | >= 90 | |

## Weight and friction
| Item | Value | Budget |
|---|---|---|
| First-load JS (gzip) | | 200-300 KB |
| Largest chunk (gzip) | | 150-250 KB |
| Requests on primary view (third-party) | ( ) | |
| Fonts | | 100 KB |
| Idle animations / modals or badges on load | / | 0 / <= 1 |

## Findings
### Critical (x)
- **[LCP]** <issue>. File: `path/to/file.tsx:123`
  - Impact: <what it costs, measured or estimated with method>
  - Fix: <specific change; code fix via frontend-implementation rule id if applicable>
### High (x)
### Medium (x)
### Low (x)

## Fixes applied and proof
| Fix | Audit or metric re-run | Before | After |
|---|---|---|---|

## Checklist
- [ ] LCP element identified and prioritized; no lazy-loading on it
- [ ] Images sized, modern formats, dimensions set
- [ ] JS within budget; heavy and third-party code deferred
- [ ] Fonts subset, preloaded where above the fold, no swap shift
- [ ] Caching headers correct for HTML, hashed assets, API
- [ ] No source maps publicly deployed
- [ ] Regression gate passed (score drop <= 5, bundle growth within limits)

## Not verified
- <anything that was not measured, with the reason>
```

Severity guide:

| Level | Meaning | Action |
|---|---|---|
| Critical | broken loading or a metric in "poor" on a key page | fix now |
| High | a Core Web Vital in "needs improvement", budget breach | fix before release |
| Medium | clear opportunity, no threshold crossed | fix within the sprint |
| Low | minor optimization | when convenient |

Cadence:
- Before every deploy: lab median on key templates, bundle gate, no console errors.
- Weekly: field trends per template, dependency size changes.
- Monthly: full audit with profiling of the slowest interactions and a third-party inventory review.
