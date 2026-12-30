---
name: web-performance-budget
description: "Measure, diagnose and budget web page load performance: Core Web Vitals (LCP, INP, CLS), JS bundle size, image and font loading, third-party scripts, lab vs field data, Lighthouse median runs, page-weight regression gate. TR: sayfa hızı, yavaş sayfa yüklemesi, web performans bütçesi"
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Web performance budget

Measure a web page the same way every time, find which metric and which phase is slow, tie the page to numeric budgets, and prove each fix with a before/after table from median runs. This skill owns page-level measurement and budgets; code-level fixes are written with `frontend-implementation`.

## When to use

- "The page is slow", poor Core Web Vitals, a red or orange Lighthouse score, a search-console style vitals warning.
- Setting or enforcing a performance budget (JS, CSS, fonts, images, third-party) for pages or a build.
- Diagnosing which element is the LCP, which interaction is slow (INP), what shifts (CLS).
- Deciding loading strategy for images, fonts and third-party scripts (preload, lazy, facade).
- Adding a regression gate before deploy, or proving a performance fix.

## When not to use

- Writing the React, Vue, Angular or bundler code fix itself: use `frontend-implementation` (its rules are mapped to metrics in [references/diagnose-lcp-inp-cls.md](references/diagnose-lcp-inp-cls.md)).
- Diagnosing slow APIs, server latency, memory leaks or CPU spikes in services: use `perf-investigator` (a slow SQL query itself: `sql-query-writing-tuning`).
- A measured fix loop (one-hypothesis variants, correctness gate, before/after) for non-page code such as functions, builds or test suites: `measured-optimization`.
- Load, stress or soak tests: `performance-load-testing`.
- Crawl and index issues where vitals are one SEO input: `technical-seo`.
- Native mobile app performance: `mobile-app-ui`.

For a library or SDK (no page), use [references/library-gate.md](references/library-gate.md) instead of the page steps.

## Requirements

- `python3` standard library (3.9 or later) for `scripts/lh_run.py`, `scripts/lh_median.py` and `scripts/bundle_budget.py`.
- Lab runs: Node.js >= 22.19 with `npx`, and a local Chrome or Chromium (`CHROME_PATH` picks a specific binary). `lh_run.py` calls the pinned `npx -y lighthouse@13.5.0`; the first run downloads that package from the npm registry into the npm cache, so it needs network access to the registry and the user's approval for the download. If the npm cache is not writable, point `npm_config_cache` at a writable folder.
- Sandbox: Lighthouse launches Chrome, which a command sandbox blocks (it already fails creating its temp profile). Ask the user to approve one `python3 "$SKILL_DIR/scripts/lh_run.py" <url> ...` command outside the sandbox; show it first with `--dry-run`. Do not loosen the sandbox for `npx` in general.
- Data leaving the machine: `lh_run.py` always passes `--no-enable-error-reporting` (Lighthouse 13.5.0 ships a Sentry client) and refuses report uploads such as `temporary-public-storage`. Never add an upload target by hand. `--lh-arg` takes only measurement options (`--throttling.*`, `--screenEmulation.*`, `--max-wait-for-load` and a few more, see references/measurement.md); output, profile and reporting options are fixed, whatever the spelling.
- Optional, free: the `web-vitals` package (pinned) for field collection. Public field-data and page-speed APIs may need an API key and have quotas; local Lighthouse plus your own field collection works without them.

## Steps

1. **Fix the scope.** Pages or page templates to measure (home, listing, detail, checkout), device class (mobile first), and the build to measure: the deployed URL, a preview deployment or the production build served locally. Never a dev server.

2. **Collect the baseline.** (`$SKILL_DIR` is the directory containing this SKILL.md; run the commands from the project root.)
   - Field data if it exists (p75 per template, last 28 days) from your own collection or a field dataset.
   - Lab: 3 pinned Lighthouse runs per URL, medians and the budget gate in one command (outside the sandbox, see Requirements):

     ```bash
     python3 "$SKILL_DIR/scripts/lh_run.py" https://staging.example.com/ --out-dir perf/lh-baseline \
       --budget "$SKILL_DIR/templates/lh-budget.example.json" --write perf/baseline.json
     ```

     It prints the median, min and max per metric, then the budget table (performance score >= 90, LCP <= 2500 ms, TBT <= 200 ms, CLS <= 0.1 by default; `--budget`, `--min-score`, `--max-lcp`, `--max-tbt`, `--max-cls` change it) and `STATUS: PASS` or `FAIL`. Add `--form-factor desktop` for a desktop profile and `--dry-run` to print the exact commands. Reports you already have go straight to `python3 "$SKILL_DIR/scripts/lh_median.py" run1.json run2.json run3.json --write perf/baseline.json`.

   - Bundle: production build, then

     ```bash
     python3 "$SKILL_DIR/scripts/bundle_budget.py" --dir <build-output> --budget "$SKILL_DIR/templates/budget.example.json" --write perf/bundle-baseline.json
     ```

     plus the framework's per-route size summary for first-load JS.
   - Weight and friction evidence: initial JS bytes, request count and third-party share for the primary view, idle animations, modals or badges on load.
   Details: [references/measurement.md](references/measurement.md).

3. **Compare with the budget** in [references/budgets-and-thresholds.md](references/budgets-and-thresholds.md): Core Web Vitals at p75 (LCP <= 2.5 s, INP <= 200 ms, CLS <= 0.1), lab supporting metrics (TBT, FCP, TTFB), resource budget (total < 1.5 MB, JS < 300 KB, CSS < 100 KB, fonts < 100 KB, third-party < 200 KB, above-the-fold images < 500 KB), bundle thresholds (first-load JS 200/300 KB, chunk 150/250 KB gzip). Record the project's own budget if it differs.

4. **Diagnose the worst metric first** with [references/diagnose-lcp-inp-cls.md](references/diagnose-lcp-inp-cls.md):
   - LCP: identify the element; split into TTFB, resource load delay, load duration, render delay; fix the largest part.
   - INP: find the slow interaction; split into input delay, processing, presentation; fix the dominant phase.
   - CLS: list shifted nodes and their sources (unsized media, injected content, font swap, layout animation).

5. **Choose the fix** from [references/loading-strategies.md](references/loading-strategies.md): LCP image priority and sizing, modern image formats and responsive images, font subsetting, preload and fallback metrics, deferring and facading third-party scripts, critical CSS, caching headers, compression. For framework code (waterfalls, bundle splitting, re-renders, hydration) hand over to `frontend-implementation` with the metric and rule family.

6. **Apply one change at a time and prove it.** Re-run the same protocol, re-run the specific audit that flagged the issue and confirm it passes, and compare with the baseline:

   ```bash
   python3 "$SKILL_DIR/scripts/lh_run.py" https://staging.example.com/ --out-dir perf/lh-current \
     --budget <lh-budget.json> --baseline perf/baseline.json --write perf/current.json
   python3 "$SKILL_DIR/scripts/bundle_budget.py" --dir <build-output> --budget <budget.json> --baseline perf/bundle-baseline.json
   ```

   A performance score drop of more than 5 points, a lab median over budget, or a bundle category growing more than 5 percent and 10 KB gzip fails the gate (exit code 1; exit 2 means the run itself failed, for example Chrome could not start). Check that the page still looks and behaves the same.

7. **Write the result** in the format of [references/output-format.md](references/output-format.md): bottom line, metrics table (field p75, lab median before/after, budget, status), weight and friction table, findings by severity with `file:line`, fixes with before/after proof, checklist, and an explicit "not verified" list.

8. **Keep the gate.** Store the baseline JSON files with the project, run both scripts before deploys (or in CI), and review field trends weekly and a full audit monthly.

## Verification

- Every lab number is a median of at least 3 runs with the tool version, URL and profile written next to it; `lh_run.py` (or `lh_median.py`) reports `STATUS: PASS`, or the budget breach or regression is explained.
- Check the evidence, not only the exit code: `perf/<run>/run1.json` to `run3.json` exist and carry `"lighthouseVersion": "13.5.0"`, the summary JSON has `"status"` and a `budget` row for performance, LCP, TBT and CLS, and the command line printed for each run contains `--no-enable-error-reporting` and no upload target.
- The scripts' own tests pass: `python3 -m unittest discover -s "$SKILL_DIR/tests" -v` (they replace `npx` with a fake command, so they need no Node, Chrome or network).
- `bundle_budget.py` output attached; budget breaches and regressions are fixed or accepted with a reason; no public source maps.
- Each claimed improvement has a before/after row from the same protocol and the originally failing audit now passes.
- Field data is labelled as field, lab data as lab; INP is never claimed from lab runs alone.
- Anything not measured (for example no field data yet, no low-end device) is listed as not verified.

## Pitfalls

- Single-run scores. Lighthouse varies run to run; use medians and note the spread.
- Running Lighthouse inside the command sandbox: Chrome cannot start and every run fails with exit 2. Run the one approved command outside it instead of retrying.
- An unpinned `npx lighthouse` (or a global install of another version): baselines stop being comparable and `lh_run.py` flags reports that are not 13.5.0.
- Measuring a dev server or a different tool version than the baseline.
- Treating a lab pass as a field pass, or reporting FID instead of INP.
- Lazy-loading the LCP image, or preloading so many resources that the LCP image loses bandwidth.
- Deferring everything: critical CSS and the LCP resource must stay early.
- Fixing the Lighthouse score instead of the user metric (for example hiding content until after load).
- Counting directory totals as page weight; a page loads only its route's chunks. Use the route summary or a network trace for per-page numbers.
- Third-party tags added outside the codebase (tag managers) that bypass the budget; inventory them.
- Copying framework-specific image props from old examples; check the installed framework version's image component API.

## References

- [references/budgets-and-thresholds.md](references/budgets-and-thresholds.md): vitals thresholds, supporting metrics, resource and bundle budgets, friction evidence, regression rules.
- [references/diagnose-lcp-inp-cls.md](references/diagnose-lcp-inp-cls.md): element and phase detection snippets, cause and fix tables, web-vitals attribution, routing to code fixes.
- [references/loading-strategies.md](references/loading-strategies.md): transport, critical path, JS, images, fonts, third-party and facades, caching, runtime hygiene.
- [references/measurement.md](references/measurement.md): lab vs field, lab protocol, bundle measurement, field collection, before/after proof.
- [references/output-format.md](references/output-format.md): result template, severity guide, cadence.
- [references/library-gate.md](references/library-gate.md): for libraries and SDKs, a CI gate on type-check cost (generated worst-case fixture) and entry bundle size, pull request versus base.
- `scripts/lh_run.py` (pinned Lighthouse runs, medians, budget gate), `scripts/lh_median.py`, `scripts/bundle_budget.py`, `templates/lh-budget.example.json`, `templates/budget.example.json`; tests: `python3 -m unittest discover -s tests -v`.
