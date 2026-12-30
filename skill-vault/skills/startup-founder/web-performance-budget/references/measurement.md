# Measurement

## Lab vs field

| | Lab (synthetic) | Field (real users) |
|---|---|---|
| Tools | Lighthouse CLI, browser Performance panel, WebPageTest | web-vitals library to your endpoint, public field datasets for popular origins, search-console style reports |
| Strength | reproducible, debuggable, before/after on one change | the truth users experience, includes INP |
| Weakness | one device and network profile, no real interactions | slow (28-day windows), needs traffic |
| Use for | diagnosis, regression gates, verifying a fix | priorities, confirming impact, budgets per page template |

Report which kind each number is. A lab LCP of 1.9 s does not prove field LCP passes.

## Lab protocol

1. **Measure a production build**: the deployed URL, a preview deployment, or the production build served locally with the framework's start/preview command. Never a dev server (unminified, unbundled, extra tooling).
2. **Mobile profile by default** (it is the stricter one): Lighthouse's default mobile emulation with simulated throttling; add desktop separately when relevant.
3. **At least 3 runs per URL, report the median.** Same machine, same network, no other heavy processes. Note the spread; a spread above about 10 points means the environment is noisy.
4. **Record the tool version** (the Lighthouse version is in every JSON report); compare only runs from the same version, URL and profile.
5. Keep the JSON reports; the HTML report is for reading.

```bash
# 3 pinned runs (lighthouse@13.5.0), medians, budget and baseline gate in one command.
# Run it as one approved command outside the command sandbox: Lighthouse launches Chrome.
python3 "$SKILL_DIR/scripts/lh_run.py" https://staging.example.com/ --out-dir perf/lh-current \
  --budget "$SKILL_DIR/templates/lh-budget.example.json" --baseline perf/baseline.json --write perf/current.json
# what each run executes (print it with --dry-run):
#   npx -y lighthouse@13.5.0 <url> --output=json --output-path=perf/lh-current/runN.json --quiet \
#     --no-enable-error-reporting --chrome-flags=--headless --only-categories=performance
```

Error reporting stays off (`--no-enable-error-reporting`); report uploads such as `temporary-public-storage` are refused by the script. Extra Lighthouse options go through `--lh-arg=--name=value` (for example `--lh-arg=--throttling.cpuSlowdownMultiplier=4`) and are checked against an allowlist of measurement options: `--throttling.*`, `--throttling-method`, `--screenEmulation.*`, `--max-wait-for-load`, `--emulated-user-agent`, `--blocked-url-patterns`, `--extra-headers`, `--locale`, `--only-audits`, `--skip-audits`, `--disable-full-page-screenshot`. Names are normalized first (camelCase, `_`, a `--no-` prefix), so spellings such as `--outputPath`, `--enableErrorReporting` or `--no-enable-error-reporting=false` are refused, as are short aliases (`-G`, `-A`) and bare values; output, profile and reporting options are fixed. Exit codes: 0 pass, 1 budget breach, regression or a report that is not 13.5.0, 2 the run failed (no npx, Chrome did not start, page error).

Lighthouse requires Node.js >= 22.19 and a local Chrome or Chromium (`CHROME_PATH` selects one).

## Bundle measurement

```bash
npm run build
python3 "$SKILL_DIR/scripts/bundle_budget.py" --dir <build-output-dir> --budget "$SKILL_DIR/templates/budget.example.json" \
  --baseline perf/bundle-baseline.json --write perf/bundle-current.json
```

Add the framework's own route size summary (printed at the end of most production builds) for per-route first-load JS. For composition (what is inside a chunk) use the bundler's analyzer or visualizer plugin occasionally, not on every build.

## Field collection

```js
import { onLCP, onINP, onCLS, onTTFB, onFCP } from 'web-vitals';   // pin the installed version
function send(metric) {
  const body = JSON.stringify({ name: metric.name, value: metric.value, rating: metric.rating,
    id: metric.id, page: location.pathname, nav: metric.navigationType });
  navigator.sendBeacon?.('/vitals', body) || fetch('/vitals', { body, method: 'POST', keepalive: true });
}
[onLCP, onINP, onCLS, onTTFB, onFCP].forEach(fn => fn(send));
```

- Report CLS values as-is (unitless); other metrics in milliseconds.
- Aggregate at the 75th percentile per page template and device class; segment by connection type if available.
- Do not send personal data with the metrics; the page path, not the full URL with query strings.

Optional external sources: public field datasets and page-speed APIs can need an API key and have quotas; they are optional and only cover origins with enough traffic.

## Before/after proof for a fix

1. Baseline: 3+ lab runs (median), bundle report, and the relevant field numbers if they exist.
2. One change at a time.
3. Re-run exactly the same protocol; re-run the specific Lighthouse audit that flagged the issue and confirm it now passes.
4. Present a before/after table (median, same version and profile) and check the page still looks and behaves the same (visual check, keyboard path for accessibility-related changes).
5. Watch field data over the next weeks.
