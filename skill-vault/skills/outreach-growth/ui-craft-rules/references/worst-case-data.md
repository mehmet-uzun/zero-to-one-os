# Worst-case data stress test

A component that looks right with demo data was usually designed against kind data: names that fit on one line, counts that never need a separator, every optional field filled in. This test undoes that choice one field at a time, puts the realistic worst case behind a dev-only toggle and reports what broke. The rules the fixes must satisfy (truncation, plurals, placeholders, number formats) live in [states.md](states.md); this file is the method and the catalogue of values.

## Ground rules

1. **Plausible or schema-backed, never random.** Every value is something a real user could produce, or the actual limit from the validation schema, database column or API contract. Thirty repeated letters or a 5,000-character name prove nothing and get dismissed. No limit found anywhere is a finding: record "unbounded" and test something long but believable.
2. **Change the data, not the component.** The worst case enters through the same boundary as the demo data (fixture, mock, props, API stub). Hand-editing markup or CSS to provoke a break only tests that edit.
3. **One dataset, many failures.** Spread different failures across the first rows (row 1 the long name, row 2 the unbreakable email, row 3 the one-letter name), the way real data mixes them; the first rows matter most because they are on screen.
4. **The toggle is dev-only** and never ships.
5. **Report before fixing.** Several breaks are design decisions (truncate or wrap, hide a missing role or show a placeholder); list them all with a proposed fix and stop until the owner chooses.
6. Use synthetic values only, never real customer records, and `example.com`, `example.org` or `.test` domains for emails and URLs.

## Steps

1. **Map the surface.** List every value the component renders: `| Field | Source | Type | Limit | Optional |`. Include the ones people forget: counts in headers, relative timestamps, badge and status text, button labels that come from data, tooltips, avatar images, and the list length itself. Look up limits in the validation schema, migrations, API types and `maxLength` attributes, and note where frontend and backend disagree (a 50-character input that saves to a 255-character column will meet a longer value through an import or the API). Done when every rendered value has a source and a limit or "unbounded".
2. **Build the worst case.** Pick values from the catalogue below into one fixture shaped exactly like the demo data. Add the cases that are not one dataset: **Empty** (zero items, no results), **One** (a single item, every count exactly 1), **Huge** (the realistic upper bound, 1,000+ rows when the list is unpaginated, which is a performance break as well as a visual one).
3. **Wire the toggle.** A segmented control `Demo / Worst case / Empty / One / 1,000 rows`, fixed at the bottom centre, plain and obviously chrome, switching instantly with no animation. In a project with a dev server, read a URL parameter (`?data=worst`) where the fixture is chosen so a reload keeps the state, or add a prototype route; for a standalone component, one self-contained HTML file with every dataset inline.
4. **Break it.** View every toggle state at the component's real container width (a sidebar list is not a full-page list), at 320 px and at the widest supported layout; at 200 % zoom; in dark mode and right-to-left (`dir="rtl"` on a wrapper) when the product supports them. Screenshot each state when a browser is available; otherwise reason from the CSS and say which findings were seen and which were inferred.
5. **Report and stop.** Use the output format below and leave the toggle running.
6. **Fix on request,** in the project's conventions and tokens, then flip through every state again, Demo included, because a worst-case fix must not regress the demo. Keep the worst-case fixture as the regression test for the next change.

## Failure signatures

| What you see | Usual cause | Fix |
|---|---|---|
| avatar or icon squeezed into an oval | a flex child shrinking | `flex-shrink: 0` on avatars, icons and any fixed-size box |
| text overflows its box instead of wrapping or truncating | flex or grid child keeps `min-width: auto` | `min-width: 0` on the text column (`minmax(0, 1fr)` in grid) |
| email or URL runs past the edge | no break opportunity in the string | `overflow-wrap: anywhere` on that element |
| trailing action (menu, button) pushed off-screen | the middle content took all the space | `min-width: 0` on the middle, `flex-shrink: 0` on the action |
| badge wraps onto two lines | badge allowed to shrink | `white-space: nowrap; flex-shrink: 0`, and decide what yields instead |
| avatar adrift beside a three-line name | `align-items: center` on rows of varying height | top-align once text can wrap |
| last row cut mid-glyph at a hard edge | fixed height with no scroll affordance | a visible scrollbar or fade mask, and a deliberate `overflow` |
| heading broken mid-word | `word-break: break-all` | `overflow-wrap: anywhere`, which breaks only when it must |
| wrong or broken initials | first character of the first word, or a split surrogate pair | initials from grapheme clusters (`Intl.Segmenter`), first plus last word, an icon fallback |
| orphaned dash or empty line where an optional field was | placeholder rendered for a missing value | omit the line, or reserve its height on purpose |
| "1 members", "0 member" | hard-coded plural | `Intl.PluralRules` or a plural-aware formatter |
| numbers jitter while updating, columns misalign | proportional digits | `font-variant-numeric: tabular-nums` |
| `1284`, `1,284.000000001`, `NaN`, `undefined` on screen | raw number rendered | `Intl.NumberFormat` in the user's locale; guard null |
| translated button label overflows | fixed-width button | width from content with a `min-width` |
| diacritics or tall scripts clipped top or bottom | tight `line-height` with `overflow: hidden` | looser leading, or no clipping on text boxes |
| broken-image icon in an avatar | no error fallback | fall back to initials; `object-fit: cover` for any aspect ratio |
| truncated text with no way to read it | ellipsis and nothing else | a focus-reachable full-text path (`states.md`, truncation) |
| scrolling 1,000 rows stutters | every row rendered | virtualise or paginate, and say which |
| literal `<b>`, `&amp;` or `**text**` on screen | wrong escaping layer | escape once, at render; never inject user data as HTML |

Per-field choice between wrapping, end truncation, middle truncation and clamping follows [states.md, Truncation](states.md#truncation); numbers, amounts and dates the user compares are never truncated.

## Catalogue

Synthetic values that a real user could produce, grouped by what the component renders.

**People and names**

| Value | Tends to break |
|---|---|
| `Katarzyna Wiśniewska-Nowakowska` | long, hyphenated, diacritics; wraps, and the hyphen is a break point |
| `Maximilian Theodore Ashworth III` | suffix; naive first-plus-last initials give `MI` |
| `Jo` / `J` | a nearly empty name column, one-character initials, a tiny click target when the name is the link |
| `Ólöf Björk Þórsdóttir` | leading accented capital, non-ASCII letters; sorting and initials |
| `Nguyễn Thị Ngọc Hạnh` | stacked diacritics clipped by tight leading |
| `李秀英` | no spaces; word-based initials find one word, and the text breaks anywhere |
| `نور الهدى عبد الرحمن` | right-to-left; punctuation and icons land on the wrong side without `dir="auto"` |
| `Siobhán O'Sullivan-Ní Bhriain` | apostrophe and accents; escaping, initials, search |
| `María José de la Fuente y Ortega` | lowercase particles; initials and last-name sorting |
| `dana` | all lowercase; initials should still be uppercase |
| `🦊 Fox`, `👩🏽‍💻 Priya` | emoji first; slicing by code unit returns half a character, a joined emoji sequence is several units long |
| `  Sam   Lee ` | leading, trailing and repeated spaces; empty "words", odd gaps |
| missing | only an email exists; the UI needs a fallback |

**Emails, URLs, identifiers** (no spaces, so nowhere to wrap)

| Value | Tends to break |
|---|---|
| `maximilian.ashworth@acme-industries-holdings.example.com` | pushes every sibling off the row without `overflow-wrap: anywhere` |
| `a@b.co` | a layout that assumed a long value looks empty |
| `first.last+billing-notifications@example.com` | validation rejecting `+`; truncation hiding the meaningful part |
| `ops@sub.department.region.example.co.uk` | domain extraction, two-part top-level domains |
| `https://example.com/workspaces/acme/projects/q3-launch/docs/9f8e7d6c5b4a?tab=comments&filter=unresolved` | overflow; end truncation hides the part that differs |
| `9f8e7d6c-5b4a-4c3d-8e2f-1a0b9c8d7e6f` | width; a middle-truncation candidate |
| `Q3 board deck FINAL (revised) v12 [approved by legal].pdf` | end truncation hides version and extension |
| `IMG_20250914_183022_HDR_portrait_edited_edited.HEIC` | unbreakable, uppercase extension |
| `@a` / `@averyveryveryverylongusernamethatisallowed` | handle extremes |

**Labels and copy from data**

| Value | Tends to break |
|---|---|
| `Senior Product Design Engineer, Platform Infrastructure` | three lines in a secondary slot |
| `Invitation expired 12 days ago` | a status badge that wraps or squeezes the name |
| `Benachrichtigungseinstellungen` | a 30-character compound with no spaces |
| `Paramètres de confidentialité et de sécurité` | translated copy runs about 30 % longer |
| twelve tags on one item, or one tag named `customer-feedback-from-enterprise-onboarding` | a wall of tags with no `+8` overflow; one tag wider than its container |
| `Untitled`, an empty string, whitespace only | collapsed heading, zero-height row |
| `<script>alert(1)</script>`, `&amp;`, `**bold**` | must render as literal text |
| a newline inside a single-line field | doubled row height, or the text silently dropped |
| a 2,000-character pasted description | clamping, "show more", textarea growth |

**Numbers and money:** `0` (zero states, empty bars, division by zero in percentages), `1` (plurals), `1284` (thousands separator), `1000000` (badge width; compact form only where precision does not matter), `12345678.9` as currency (totals column overflow), `-42.5` (sign, colour logic, accounting parentheses), `0.1 + 0.2` rendered raw, `142 %` and `-3 %` (meters past their bounds), `null`, `undefined`, `NaN`, the same value in two locales (`1.284` versus `1,284`), a live value crossing a digit boundary (`99` to `100`).

**Collections:** 0 items; 1 item (a grid that looks broken, "1 of 1"); exactly the page size and the page size plus one (off-by-one counts, an empty second page); 1,000+ unpaginated items; one item ten times the size of the others; items with identical names.

**Time:** now ("0 seconds ago" instead of "just now"), 12 days, 11 months and 3 years ago (switch to an absolute date after about a week), a future date, `1970-01-01` (a zero timestamp shown as real), a timestamp just before midnight in a negative UTC offset (a different day in UTC), a very long duration that never rolls up (`1,284 hours`). Format with `Intl.RelativeTimeFormat` and `Intl.DateTimeFormat`.

**Images and media:** an avatar URL that returns 404; no avatar at all (fallback size parity); a 4000 x 200 panorama and a 200 x 4000 strip as avatar or cover; a transparent dark logo on a dark theme; a slow-loading image (layout shift without dimensions or `aspect-ratio`).

**States:** loading (skeletons that do not match the final layout), an API error (no error state, or a raw exception message on screen), partial data in one list, every status value at once, no permission (does the row still lay out the same?), the current user in the list ("You", actions that should not apply to yourself).

**Environment:** a 320 px container, a 280 px sidebar placement, a 2560 px wide screen, 200 % zoom or a large text setting, dark mode, `dir="rtl"`, a touch device (hover-only actions become unreachable).

## Output

1. **What broke**, worst first: `| # | Severity | Field | Worst-case value | What happens | Fix |`, with `file:line` for each fix. Severity: **Broken** (content unreadable, action unreachable, wrong data shown), **Ugly** (readable but visibly wrong), **Fragile** (fine now, one realistic step from breaking: no limit, no fallback).
2. **Decisions for the owner:** breaks with more than one right answer, one line each with a recommendation and why.
3. **What held up:** the worst cases already handled, so the owner knows what not to touch.

Close with where the toggle lives (URL or file) and which states it has.
