# Browser probes

Command shapes for each probe. Examples use `playwright-cli` (see the `browser-cli-driver` skill); with a project-local install run `npx playwright cli <command>` instead. With another driver (built-in browser or preview tools, a browser MCP) use the equivalent action from the table at the end; the evidence you record stays the same.

Use one named session per viewport so runs never touch the user's tabs: `-s=qa-desktop`, `-s=qa-mobile`.

## Session and devices

```bash
playwright-cli -s=qa-desktop open                     # blank page: session and error hook come before the first goto
playwright-cli -s=qa-desktop resize 1440 900
playwright-cli -s=qa-desktop state-load <storage-state-from-handoff>.json   # provided session, never typed credentials
# install the error hook (next section), then:
playwright-cli -s=qa-desktop goto http://localhost:3000/
playwright-cli -s=qa-mobile open --device="iPhone 15"                       # same order in every device session
playwright-cli -s=qa-tablet open --device="iPad (gen 7)"
playwright-cli -s=qa-tablet-land open --device="iPad (gen 7) landscape"
playwright-cli close-all                                                     # at the end
```

Device emulation sets viewport, device scale factor, touch and user agent; a resized desktop window does not. Device names follow Playwright's device list; if a name is rejected, `resize` to the width and say so in the report.

## Error hook (install before the first navigation)

Captures uncaught exceptions, unhandled rejections and `console.error` calls into a page variable. The init script stays registered for every later navigation of that tab, but the array starts empty on each new document, so read it before you leave a page. Run it once per session (with that session's `-s=` name):

```bash
playwright-cli -s=qa-desktop run-code "async page => { await page.addInitScript(() => { window.__qaErrors = []; const push = m => window.__qaErrors.push(String(m).slice(0, 500)); const oe = console.error; console.error = (...a) => { push(a.map(String).join(' ')); oe.apply(console, a); }; window.addEventListener('error', e => push('uncaught: ' + e.message)); window.addEventListener('unhandledrejection', e => push('unhandledrejection: ' + ((e.reason && e.reason.message) || e.reason))); }); }"
```

After every navigation and every interaction:

```bash
playwright-cli -s=qa-desktop --raw eval "JSON.stringify(window.__qaErrors || [])"
playwright-cli -s=qa-desktop console          # driver-level console messages
playwright-cli -s=qa-desktop requests         # look for status >= 400 and failed loads
```

Record each new error with the URL and the action that preceded it. Analytics, ad and extension errors are noise: list them separately, do not score them. A `favicon.ico` 404 in the console is the Low "missing favicon" finding, not a console error.

`--raw eval` prints the result as a JSON string literal (`"[\"boom\"]"`); decode it with `jq -r .` before reading it as JSON.

## Page reading

```bash
playwright-cli -s=qa-desktop snapshot --filename=<REPORT_DIR>/home-snapshot.yml   # optional; keep only when used as evidence
playwright-cli -s=qa-desktop find "Sign in"
playwright-cli -s=qa-desktop --raw eval "JSON.stringify({ url: location.href, title: document.title })"
```

Never read product source during discovery to explain a behavior; observe it.

## Links (same origin, safe paths)

Collect links and skip dangerous paths:

```bash
playwright-cli -s=qa-desktop --raw eval "JSON.stringify([...new Set([...document.querySelectorAll('a[href]')].map(a => a.href))].filter(h => { try { const u = new URL(h); return u.origin === location.origin && !/logout|log-out|signout|sign-out|delete|remove|cancel|unsubscribe/i.test(u.pathname + u.search); } catch (e) { return false; } }))"
```

Status check, LOCAL targets only (requests carry the session cookies):

```bash
playwright-cli -s=qa-desktop --raw eval "(async () => { const bad = /logout|log-out|signout|sign-out|delete|remove|cancel|unsubscribe/i; const links = [...new Set([...document.querySelectorAll('a[href]')].map(a => a.href))].filter(h => { try { const u = new URL(h); return u.origin === location.origin && !bad.test(u.pathname + u.search); } catch (e) { return false; } }).slice(0, 200); const out = []; for (const l of links) { try { let r = await fetch(l, { method: 'HEAD', redirect: 'manual' }); if (r.status === 405 || r.status === 501) r = await fetch(l, { redirect: 'manual' }); out.push([r.type === 'opaqueredirect' ? 'redirect' : r.status, l]); } catch (e) { out.push(['ERR', l]); } } return JSON.stringify(out); })()"
```

- 4xx, 5xx and `ERR` are broken; a redirect to the sign-in page for a protected route is expected, not broken.
- Single-page apps answer 200 for unknown routes: visit links that lead to app routes and check for a "not found" view.
- On non-local targets mark links "unverified" unless you visited them through navigation.

## Forms and state changes

```bash
playwright-cli -s=qa-desktop fill e12 "qa+run42@example.com"
playwright-cli -s=qa-desktop fill e13 ""
playwright-cli -s=qa-desktop click e14
playwright-cli -s=qa-desktop snapshot
```

Inputs to try: empty required field, invalid format, boundary length, 5000-character text, special characters (`<script>`, quotes, emoji, right-to-left text), leading and trailing spaces, double click on submit.

Before and after evidence for every state-changing step:

1. Screenshot `issue-NNN-before.png` (or `NN-<flow>-before.png`) and record the persisted value that should change (visible count, list entry, a read-only API response).
2. Perform the action once.
3. Screenshot `...-after.png`, reload, and read the same value again.
4. Write `before=<x> after=<y> expected=<z>` in the finding or charter outcome. For a rejected action, show the value did not change.

## Screenshots

```bash
playwright-cli -s=qa-desktop screenshot --filename=<REPORT_DIR>/screenshots/01-home-desktop.png
playwright-cli -s=qa-desktop screenshot e7 --filename=<REPORT_DIR>/screenshots/issue-003.png   # element only
```

Naming: `NN-<page-or-flow>-<state>.png` for coverage, `issue-NNN-before.png`, `issue-NNN-after.png`, `issue-NNN.png` for static defects. Read each screenshot after saving it (that is how you judge it). Crop to the element or mask personal data before saving when a page shows real user data.

## Responsive checks

Horizontal overflow and the elements causing it:

```bash
playwright-cli -s=qa-mobile --raw eval "JSON.stringify({ overflow: document.documentElement.scrollWidth > document.documentElement.clientWidth, culprits: [...document.querySelectorAll('body *')].filter(e => e.getBoundingClientRect().right > document.documentElement.clientWidth + 1).slice(0, 10).map(e => e.tagName.toLowerCase() + (e.id ? '#' + e.id : '')) })"
```

Touch targets smaller than 24x24 CSS px (WCAG 2.2 SC 2.5.8 minimum; inline links in text are exempt):

```bash
playwright-cli -s=qa-mobile --raw eval "JSON.stringify([...document.querySelectorAll('button, a[href], input, select, textarea, [role=button], [role=link]')].filter(e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && (r.width < 24 || r.height < 24) && !(e.tagName === 'A' && e.closest('p, li')); }).slice(0, 20).map(e => (e.getAttribute('aria-label') || e.textContent || e.tagName).trim().slice(0, 40)))"
```

200% zoom on a 1280 px window equals a 640 px CSS viewport: `resize 640 400` and check nothing is cut off or overlapping. The reflow criterion (WCAG 1.4.10) is a 320 px width without two-dimensional scrolling.

Dark mode and reduced motion when the app supports them:

```bash
playwright-cli -s=qa-desktop set-color-scheme dark
playwright-cli -s=qa-desktop set-reduced-motion reduce
```

## Accessibility scan (optional)

Use the project's own `axe-core` copy; never install it and never inject a script from a CDN into the app under test:

```bash
test -f node_modules/axe-core/axe.min.js && playwright-cli -s=qa-desktop run-code "async page => { await page.addScriptTag({ path: 'node_modules/axe-core/axe.min.js' }); return await page.evaluate(async () => { const r = await axe.run(document, { runOnly: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'] }); return JSON.stringify(r.violations.map(v => ({ id: v.id, impact: v.impact, nodes: v.nodes.length, help: v.help }))); }); }"
```

If the scan cannot run, record "automated scan not run" and keep the manual checks. Manual checks always run: Tab through the page (every control reachable, visible focus, logical order, focus not hidden under sticky elements), Escape closes dialogs and returns focus, form fields have labels, meaningful images have alt text, landmarks exist (`main`, `nav`), key text has sufficient contrast.

## Driver mapping

| Probe | playwright-cli | Other drivers |
|---|---|---|
| Open, navigate | `open`, `goto` | navigate action |
| Page structure | `snapshot`, `find` | accessibility tree or read-page action |
| Click, type | `click eN`, `fill eN "text"` | click and type actions on element refs |
| Run JavaScript | `eval`, `run-code` | evaluate or JavaScript action |
| Console, network | `console`, `requests` | console and network read actions |
| Screenshot | `screenshot --filename=...` | screenshot action; save the file into `screenshots/` |
| Viewport | `open --device=...`, `resize` | resize or device emulation action |

When a driver cannot save screenshots to disk, describe the evidence in the finding and mark it "screenshot not retained".
