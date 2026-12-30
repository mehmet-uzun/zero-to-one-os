# Automated tools and probes

Automated checks find roughly a third of WCAG failures (vendor figures range from 30 to about 57 percent of issues by volume). Use them first, deduplicate, and never report conformance from them alone.

## 1. Bundled scripts (no network)

```bash
python3 RECIPE_DIR/scripts/a11y_scanner.py src/ --json --output OUT/scan.json
python3 RECIPE_DIR/scripts/a11y_scanner.py src/ --json --baseline OUT/scan-before.json   # after fixes: new and resolved
python3 RECIPE_DIR/scripts/contrast_checker.py css src/styles/*.css --json > OUT/contrast-css.json
python3 RECIPE_DIR/scripts/contrast_checker.py pair "#777777" "#ffffff"            # 4.48:1, fails AA text
python3 RECIPE_DIR/scripts/contrast_checker.py pair "rgba(0,0,0,.5)" "#fff"        # composited first
python3 RECIPE_DIR/scripts/contrast_checker.py suggest "#999" "#fff"               # nearest passing colours
python3 RECIPE_DIR/scripts/contrast_checker.py batch OUT/measured.json --json      # pairs and targets from the page
```

Scanner exit codes: 0 clean, 1 critical or serious, 2 moderate or minor only, 3 usage error. Checker: 0 all pass, 1 any fail, 2 error. The scanner checks source only: component files skip page-level rules (landmarks, missing h1); layouts and documents get them.

Expected scanner output shape (abridged):

```json
{"summary": {"files_scanned": 1, "framework": "react", "total_issues": 3,
  "by_severity": {"critical": 2, "serious": 1, "moderate": 0, "minor": 0},
  "auto_safe": 1, "needs_human": 2, "weighted_score": 75},
 "findings": [{"rule_id": "img-alt-missing", "severity": "critical", "file": "src/UserCard.tsx",
  "line": 7, "wcag": "1.1.1 Non-text Content", "fix_class": "needs-human",
  "snippet": "<img src={user.avatar} />", "fix": "Describe the image's meaning in alt, or alt=\"\" if decorative."}]}
```

## 2. Vendored axe-core in the rendered page (no network)

`scripts/axe_run.py` runs axe-core 4.14.0 from `assets/axe-core/axe.min.js` inside the page. It checks the file's SHA-256 against the pinned value, serves a local file or folder on `127.0.0.1` (never `file://`), opens the installed Chrome and evaluates axe with `page.evaluate`, so nothing is downloaded and a page CSP cannot block it.

```bash
python3 RECIPE_DIR/scripts/axe_run.py page.html --out OUT/axe.json                    # WCAG 2.0-2.2 A/AA tags
python3 RECIPE_DIR/scripts/axe_run.py http://localhost:3000/ --out OUT/axe.json --best-practice
python3 RECIPE_DIR/scripts/axe_run.py page.html --out OUT/axe.json --fail-on serious   # CI-style gate
python3 RECIPE_DIR/scripts/axe_run.py page.html --engine a11y --out OUT/a11y.json      # fallback probe
```

Exit codes: 0 no violation at or above `--fail-on`, 1 violations, 2 runtime error (browser did not start, hash mismatch, unparsable output), 3 usage error. The saved JSON keeps axe's `violations` and `incomplete` arrays with `testEngine.version`; `passes` and `inapplicable` are counts.

Under the hood it issues three plain `playwright-cli` calls (first word `playwright-cli`, no env prefix, no compound command): `open --browser chrome <url>`, `run-code --filename <out>.runner.js --raw`, `close`. When the script itself runs in a sandbox that blocks Chrome, `--emit-only` writes the runner file and prints these commands plus a `python3 -m http.server ... --bind 127.0.0.1` line; run them one by one from the working directory it names (the `--out` folder unless `--workdir` is given; playwright-cli writes its `.playwright-cli/` logs there), then `axe_run.py --from-output <raw file> --out OUT/axe.json` formats the captured result. A normal run uses a temporary working folder (or `--workdir`) and names it on stderr, so logs never land in the caller's folder.

Manual equivalent with any browser tool that can evaluate a string: evaluate the contents of `axe.min.js`, then evaluate `axe.run(document, {runOnly: {type: 'tag', values: ['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})` and save the result.

Not used, and why:
- `@axe-core/cli`: its 4.13.0 release depends on `chromedriver: "latest"` and `selenium-webdriver`, so the pinned version does not pin the driver, a second browser stack comes in, and the driver binary downloads from a host outside the usual package registry.
- `pa11y`: the default runner is HTML_CodeSniffer (WCAG 2.0 era) and its `WCAG2AA` standard maps to the 2.0 and 2.1 tags only; axe already covers it.

Lighthouse (optional second opinion, network to download, pinned version, error reporting off):

```bash
npx --yes lighthouse@<version> http://localhost:3000/ --only-categories=accessibility --output=json --output-path=OUT/lh.json --no-enable-error-reporting --chrome-flags="--headless"
```

- axe-core added its WCAG 2.2 rules in 4.5 and they run only when `wcag22aa` is requested. Lighthouse bundles its own axe-core copy; read the version from the report before trusting 2.2 coverage. For a project install use `npm ls axe-core`.
- axe counts a non-empty `placeholder` as a label. A placeholder-only field passes axe but still needs a manual 3.3.2 check.
- Deduplicate: one finding per root cause, listing every tool that reported it.

## 3. Playwright with axe (when the project has Playwright)

Scratch spec under `OUT/`, run with the project's config; do not commit it.

```ts
import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

const TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];

test('home: no detectable A/AA violations', async ({ page }) => {
  await page.goto('/');
  const results = await new AxeBuilder({ page }).withTags(TAGS).analyze();
  expect(results.violations).toEqual([]);
});

test('dialog: focus moves in, stays in, returns to trigger', async ({ page }) => {
  await page.goto('/');
  const trigger = page.getByRole('button', { name: 'Edit profile' });
  await trigger.click();
  const dialog = page.getByRole('dialog');
  await expect(dialog).toBeVisible();
  for (let i = 0; i < 15; i++) {
    await page.keyboard.press('Tab');
    expect(await dialog.evaluate(d => d.contains(document.activeElement))).toBe(true);
  }
  await page.keyboard.press('Escape');
  await expect(dialog).toBeHidden();
  await expect(trigger).toBeFocused();
});

test('disclosure: aria-expanded follows state', async ({ page }) => {
  await page.goto('/');
  const toggle = page.getByRole('button', { name: 'Filters' });
  await expect(toggle).toHaveAttribute('aria-expanded', 'false');
  await toggle.press('Enter');
  await expect(toggle).toHaveAttribute('aria-expanded', 'true');
});
```

Tab order walk: press Tab repeatedly and record `document.activeElement` (tag, accessible name, bounding box) each time; compare the sequence with the visual order and look for elements focused but invisible, or visible but skipped.

## 4. In-page probes (feed the bundled checker)

Run with the browser tool's evaluate function or `playwright-cli eval`. Repeat in light and dark (`set-color-scheme dark`) and save the merged `checks` array as `OUT/measured.json`.

```js
// text and placeholder contrast pairs in the current theme
JSON.stringify({checks: (() => {
  const theme = matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  // background layers from the element up to the first opaque one, top layer first
  const bgOf = el => { const layers = [];
    for (let e = el; e; e = e.parentElement) { const s = getComputedStyle(e), c = s.backgroundColor;
      if (s.backgroundImage !== 'none') return {bg: layers.concat(c === 'rgba(0, 0, 0, 0)' ? [] : [c]).concat('rgb(255, 255, 255)'), image: true};
      if (c === 'rgba(0, 0, 0, 0)' || c === 'transparent') continue;
      layers.push(c);
      if (!/^rgba\(.*,\s*0?(\.\d+)?\)$|\/\s*0?(\.\d+)?\s*\)$/.test(c)) return {bg: layers}; }
    return {bg: layers.concat('rgb(255, 255, 255)')}; };
  const seen = new Map();
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n; (n = walker.nextNode()) && seen.size < 400;) {
    const el = n.parentElement; if (!el || !n.textContent.trim()) continue;
    const shown = el.checkVisibility ? el.checkVisibility({visibilityProperty: true, opacityProperty: true}) : el.getClientRects().length > 0;
    if (!shown || el.closest('[disabled],[aria-disabled="true"],[aria-hidden="true"]')) continue;
    const s = getComputedStyle(el);
    const size = parseFloat(s.fontSize), bold = parseInt(s.fontWeight, 10) >= 700;
    const kind = size >= 24 || (bold && size >= 18.66) ? 'large' : 'text';
    const b = bgOf(el), key = [s.color, b.bg.join('>'), kind].join('|');
    if (!seen.has(key)) seen.set(key, {name: el.tagName.toLowerCase() + ': ' + n.textContent.trim().slice(0, 30), type: 'contrast',
      fg: s.color, bg: b.bg, kind, theme, count: 0, needs_pixel_check: !!b.image});
    seen.get(key).count++;
  }
  document.querySelectorAll('input[placeholder], textarea[placeholder]').forEach((input, i) => {
    seen.set('ph|' + i, {name: 'placeholder: ' + (input.name || input.id || input.placeholder).slice(0, 30), type: 'contrast', kind: 'placeholder', theme,
      fg: getComputedStyle(input, '::placeholder').color, bg: bgOf(input).bg});
  });
  return [...seen.values()];
})()})
```

`bg` is the list of background layers (top first) down to the first opaque one; the checker composites them, so tinted cards and overlays are graded correctly. Computed colours may come back as `rgb()`, `rgba()`, `oklch()` or `color(srgb ...)`; the checker parses all of them. Pairs with `needs_pixel_check` sit on an image or gradient: take an element screenshot, sample the brightest (or darkest) area under the text, and check that colour instead.

```js
// after each Tab press: the focused element's indicator and size
JSON.stringify((() => { const el = document.activeElement, s = getComputedStyle(el), r = el.getBoundingClientRect();
  return {tag: el.tagName, name: el.getAttribute('aria-label') || el.innerText.trim().slice(0, 30),
    outline: [s.outlineStyle, s.outlineWidth, s.outlineColor].join(' '), boxShadow: s.boxShadow,
    box: [Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)],
    obscured: (() => { const t = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2); return !!t && !el.contains(t) && !t.contains(el); })()}; })())
```

Use the outline or box-shadow colour as `fg` with `kind: "focus"` against the adjacent background. `obscured: true` is a 2.4.11 lead: confirm with a screenshot.

```js
// targets smaller than 24x24 CSS px, with an inline hint
JSON.stringify({checks: [...document.querySelectorAll('a[href],button,input:not([type=hidden]),select,textarea,[role=button],[role=link],[tabindex="0"]')]
  .map(e => [e, e.getBoundingClientRect()]).filter(([, r]) => r.width > 0 && (r.width < 24 || r.height < 24))
  .slice(0, 60).map(([e, r]) => ({name: (e.getAttribute('aria-label') || e.innerText || e.tagName).trim().slice(0, 30), type: 'target',
    w: Math.round(r.width), h: Math.round(r.height), platform: 'web',
    inline_hint: !!e.closest('p,li,td') && e.tagName === 'A'}))})
```

Add `"exception": "inline"` (or `spacing`, `equivalent`, `user-agent`, `essential`) only after confirming the exception on the page.

Reflow and spacing:

```js
// at a 320 px wide viewport: true means horizontal scrolling (1.4.10 lead)
document.documentElement.scrollWidth > document.documentElement.clientWidth
```

```js
// 1.4.12 text spacing override; then screenshot and look for clipping or overlap
const st = document.createElement('style');
st.textContent = '*{line-height:1.5!important;letter-spacing:.12em!important;word-spacing:.16em!important}p{margin-bottom:2em!important}';
document.head.appendChild(st);
```

## 5. CI gate (recommendation for the report)

- Fail the pipeline on any axe violation for the tagged set (`axe_run.py` exit 1, `expect(violations).toEqual([])` in Playwright).
- Run `a11y_scanner.py --severity critical,serious` on changed source; exit 1 fails the job.
- Keep the manual track in the release checklist; CI cannot replace it.
