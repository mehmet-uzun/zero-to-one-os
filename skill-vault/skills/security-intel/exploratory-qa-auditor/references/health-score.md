# Health score and verdict

The score and the verdict are computed by `scripts/qa_tool.py score`, never by hand. This file defines the input, the rubric and the rules the script applies.

## findings.json

Write it to `REPORT_DIR/findings.json` after classification:

```json
{
  "url": "http://localhost:3000",
  "tested": ["console", "links", "functional", "ux", "content", "accessibility", "visual"],
  "vision": true,
  "console_errors": 2,
  "broken_links": 1,
  "baseline_required": false,
  "baseline_available": false,
  "flows": [
    {"name": "sign up and reach dashboard", "critical": true, "status": "pass"},
    {"name": "checkout with test card", "critical": true, "status": "blocked"},
    {"name": "change avatar", "critical": false, "status": "fail"}
  ],
  "issues": [
    {"id": "ISSUE-001", "title": "Save button on profile form does nothing", "severity": "high",
     "category": "functional", "url": "/settings/profile", "confirmed": true},
    {"id": "ISSUE-002", "title": "Hero text clipped at 375 px", "severity": "medium",
     "category": "visual", "url": "/", "confirmed": true, "key": "visual|hero-clipped-mobile"}
  ]
}
```

| Field | Meaning |
|---|---|
| `tested` | Categories you actually exercised. Leave out what you skipped. |
| `vision` | `false` when you could not view images; Visual is then excluded and visual items stay "not verified". |
| `console_errors` | Unique first-party errors and exceptions, deduplicated by message and source across pages. Warnings and third-party noise excluded. Defaults to the number of console-category issues. |
| `broken_links` | Unique broken destinations. Defaults to the number of links-category issues. |
| `baseline_required` / `baseline_available` | Set `baseline_required` when the scope asked for a visual or regression comparison. |
| `flows[].status` | `pass`, `fail`, `blocked` or `not-run`. `critical` defaults to `true`. |
| `issues[].severity` / `category` | From [issue-taxonomy.md](issue-taxonomy.md). |
| `issues[].confirmed` | `true` only when the same steps from the same starting state reproduced it a second time. |
| `issues[].key` | Optional stable key for matching across runs; otherwise category plus normalized title. |

## Rubric

| Category | Weight | Score |
|---|---|---|
| Console | 15% | 0 errors 100; 1-3 errors 70; 4-10 errors 40; 11+ errors 10 |
| Links | 10% | 100 minus 15 per broken link, floor 0 |
| Visual | 10% | 100 minus deductions |
| Functional | 20% | 100 minus deductions |
| UX | 15% | 100 minus deductions |
| Performance | 10% | 100 minus deductions |
| Content | 5% | 100 minus deductions |
| Accessibility | 15% | 100 minus deductions |

Deductions per finding: Critical 25, High 15, Medium 8, Low 3; floor 0. Console and Links use their counts instead.

Final score: `sum(category score x weight) / sum(weights of tested categories)`, rounded once at the end (0.5 rounds up).

Counting rules:

- Deduplicate the same root cause across pages; one finding, one primary category, no double deductions.
- Untested categories are excluded from the average. Any untested category makes the score **provisional**; report which categories were covered. Nothing tested: "not scored".
- A category with a finding counts as partially tested even if it was not in `tested`; the script adds it and says so.
- Failures you cannot see still count: uncaught exceptions and 4xx/5xx responses on a page that looks fine lower the score.
- Compare scores between runs only when both tested the same categories.

## Verdict

Applied in order; the first rule that matches wins.

| Verdict | When |
|---|---|
| DO NOT SHIP | Any Critical or High finding, or any critical path with status `fail` |
| INCONCLUSIVE | Nothing tested, a critical path `blocked` or `not-run`, or a requested comparison has no baseline |
| SHIP WITH FIXES | Medium findings, or a non-critical flow failed, and no blockers |
| SHIP | Only Low findings or none, all critical paths passed |

- **Weakest critical path decides.** A good average never hides a broken flow: one failed critical path is DO NOT SHIP even with a high score.
- **No baseline, no pass.** Visual or regression comparison without a baseline is INCONCLUSIVE, never a silent SHIP.
- Blocking findings that were observed only once still count; the script lists them so the parent can replay them.
- The verdict is about the tested scope only. State the scope next to it.

## Baseline and regression

`qa_tool.py score findings.json --baseline-out REPORT_DIR/baseline.json --url <target>` writes this run's baseline (date, URL, score, tested categories, category scores, issues). It never overwrites an existing file, and earlier runs keep their own baselines.

Regression mode:

```bash
python3 scripts/qa_tool.py compare <previous-run>/baseline.json <this-run>/baseline.json
```

It lists fixed (only in the previous run), new (only in this run) and still-open issues, and the score delta when coverage matches. Put that table in the report's Regression section.

## Proposed regression tests

The auditor writes no tests. For each confirmed defect worth a test, add a value card and the assertion on the channel where the defect was observed (a console-only error needs a console assertion, not an exception hook):

```
Value: protects=<behavior>; fails_when=<what breaks it>; why_new=<why existing coverage misses it>; seam=none
Precondition: ...  Action: ...  Expected assertion: ...
```

Skip a proposal when existing coverage already catches it (name that test instead) or when it would need a production seam no real caller uses. When the project has no E2E framework, list the proposals as a coverage gap; do not set one up.
