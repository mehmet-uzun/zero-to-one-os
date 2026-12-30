# Fetch ladder, readiness, failures

## Ladder
| Rung | Tool | Use when | Cost |
|---|---|---|---|
| 1 | `safe_fetch.py` + `clean_html.py` | Static pages, articles, docs, blogs | Lowest, no dependencies |
| 2 | Headless browser render | Rung 1 returned `empty-shell` (client-rendered) | Browser install, slower |
| 3 | Structured extraction script on the rendered page | The ask is a list, table or price set | Same session as rung 2 |
Never skip to a higher rung for convenience. Metadata of a page (final URL, status, redirect chain) is available from the `safe_fetch.py` summary; rung 2 adds nothing to a static page.

## Rendering options (rung 2)
Use a pinned scraping package's browser fetch (for example `scrapling extract fetch URL out.md --ai-targeted --disable-resources --wait-selector "<css>"`), or any headless browser tool already in the session. Rules that apply to all of them:
- Run `safe_fetch.py URL --check` first; browsers do not re-validate redirects against the private-range policy, so keep the redirect policy on safe and compare the final URL afterwards.
- Text-only work: do not load images, fonts, media; no layout or paint.
- Keep sanitizing on (main content only, hidden elements removed); the `--ai-targeted` style flag exists for this.
- Do not enable stealth, fingerprint spoofing, challenge solving or proxy rotation. Skipped on purpose.
- Output to a temp file, read it, then clean the temp file up. Prefer a CSS selector to avoid passing a giant document.
- Fail closed: if sanitizing did not run, write the raw content to a file and read it only as a quoted, fenced section.
- Screenshots and PDFs need layout enabled; redirect them to files and verify signature and size.

## Readiness signals (choose by page behavior)
| Signal | Use | Avoid when |
|---|---|---|
| Content selector (`main article`, `[data-row]`) | Client-rendered lists, articles, results (default choice) | The selector is unstable |
| Specific API response (URL substring, JSON field) | Data arrives from one known call | Many calls race |
| Network idle | API-driven or lazy-loading pages that go quiet | Long polling, streaming |
| DOM stable | Client rendering that settles | Timers, counters, animations mutate continuously |
| Page script truthy (`window.__ready`) | App exposes a ready flag | None exists |
| Fixed delay | Only if nothing observable exists | Always the last resort |
Bound everything with a timeout; replace a broad wait with the narrowest observable signal before raising the timeout.

## Failure table
| Symptom | Likely cause | Action |
|---|---|---|
| `empty-shell` | Client-rendered page | Rung 2 with a content-selector wait |
| 200 with HTML error text | Soft error page | Classify, do not trust status; report |
| 401, login phrases, `login-wall` | Needs account | Stop; the user may supply their own authorized session |
| `paywall` | Metered or subscription content | Stop; report; suggest an official feed or the user's access |
| `captcha`, `challenge`, 403 with challenge page | Bot protection | Stop; never solve or evade |
| `dead-end` (200, tiny redirect stub or search front page) | Cache or relay answer that points back at the blocked page | Not content; report unreachable, see provenance.md |
| 429 | Rate limit | Wait for Retry-After (bounded), one retry, then stop |
| Timeout | Wrong wait signal or slow host | Narrow the wait before raising the timeout |
| Unexpected redirect | Geo, consent or login redirect | Inspect final URL and chain |
| Content missing but page loaded | Content in an iframe or behind an API call | Enable frame loading, or read the data call |
| TLS error | Trust or hostname problem | Fix trust; never disable verification without the user's explicit acceptance |
| Private-address refusal | URL points inside a network | Keep blocked unless the user authorized that intranet task |

## Look first, then extract
1. Look: one script that opens the URL and prints the accessibility tree or visible text, the final URL and console errors. Console errors explain an empty page better than "no data".
2. Extract: one script that builds the whole result inside the page and prints it between `JSON_START` and `JSON_END`; plain objects, strings, numbers only (no DOM nodes). Print an explicit step-done marker; output without it did not finish.
3. Budget 3 to 4 attempts; iterate on selectors, report what was tried and what blocks if still failing, and ask whether to try another selector, another page, or stop. A partial result is never reported as complete.
4. Quote shell-safe: selectors in double quotes, no stray single quotes inside a single-quoted script.

## Hard limits
- Mutating intents (submit, post, send, log in, click to change state, delete, order, book) are refused: this skill is read-only.
- Work only in tabs this skill opened; never read, close or navigate the user's other tabs; close your own when done.
- Never type credentials or read cookies from the user's profile.

## HTML hygiene for text-only runs
Blocking unneeded resource types (images, fonts, media, ad and tracker hosts) cuts time and tokens. Choose the narrowest method for the job: plain HTTP for static content, a full browser only for interaction or rendering.
