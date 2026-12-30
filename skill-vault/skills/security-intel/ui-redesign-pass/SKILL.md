---
name: ui-redesign-pass
description: "Upgrade an existing site or app in place: audit generic-looking and unfinished patterns, fix them in priority order inside the current stack and brand, no rewrite. Keeps the current look and identity. TR: mevcut siteyi iyileştir, jenerik görünümü düzelt, yerinde iyileştirme, site makyajı"
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# UI redesign pass

Make a working site or app look deliberate and finished without rewriting it: record the before in a real browser, scan the stack, diagnose generic and unfinished patterns against a fixed checklist, then fix them in a set priority order with small, reviewable changes that keep the framework, the content, the brand and every function intact, and prove the result with before/after evidence.

## When to use

- A live or nearly finished site, app or theme looks templated, "AI-made" or unfinished, and the owner wants it upgraded, not replaced.
- A WordPress, static or framework site needs a visual polish pass before launch or after years of patches.
- A page passes functional QA but still has dead links, missing states, placeholder copy or default fonts.

## When not to use

- Choosing a new palette, type system or overall look, or writing `DESIGN.md`: `ui-design-system`. Several directions side by side: the `design-variants` workflow. Once a new direction is approved there, applying it inside the existing stack is the restyle scope of this method (step 1).
- A design critique or "does this look generated?" verdict with no changes: `ui-design-reviewer` (`critique` mode and its slop-tells registry). Review-only requests here stop after step 5.
- Usability polish on a working UI that keeps its identity, with browser evidence: `ui-design-reviewer` fix mode (`references/finishing-pass.md`). This method is for generic or unfinished tells, run with the static scan and a fixed fix order.
- Rules while writing a single component (focus, spacing, contrast): `ui-craft-rules`.
- Rebuilding a page from a reference image or screenshot: `screenshot-to-code`.
- Motion design: `ui-motion`. Full WCAG audit: `wcag-a11y-auditor`. Speed budget: `web-performance-budget`. Interface wording as the main job: `ux-microcopy-plain-language`.
- Native mobile screens: `mobile-app-ui`; scoring a built iOS app: `ios-design-review`.

## Requirements

- `python3` (standard library only) for `scripts/redesign_scan.py`.
- Optional: the sibling `ui-design-system/scripts/page_preflight.py` for built HTML, and a browser tool for before and after screenshots (the `ui-design-reviewer` capture rules). No paid service.

## Steps

1. **Fix the scope before touching code.** Confirm in one message: which pages or screens, what must not change (brand colors, logo, copy owned by the client, URLs, routes, forms, data, integrations), the deadline, and the scope:
   - **polish** (default): the identity stays; only generic and unfinished patterns change.
   - **restyle**: the layout stays; type, color and components come from a direction approved through `ui-design-system` (the brand's fixed assets are kept and mapped onto it).
   - **review only**: stop after step 5 with the findings, their measurements and the three changes that would move the page most.

   Work on a branch or a copy, never on the live site. If `DESIGN.md` exists, read it; every change stays inside it or becomes a proposed `DESIGN.md` edit.
2. **Scan the stack.** Identify framework, styling method (Tailwind and its version: v3 `tailwind.config.*` versus v4 `@theme` in CSS; CSS modules; vanilla CSS; CSS-in-JS), components, loaded fonts, icon set, the dependency file, and the build and test commands. WordPress: classic or block theme (`theme.json`), child theme present, page builder in use. Edit only the child theme, `theme.json` or the theme's own customization layer, never a parent theme or plugin files.
3. **Record the before in a real browser.** Run the project as it is (dev server or a local build of the copy) and keep everything under `before/` in an evidence folder outside the repository (default `${TMPDIR:-/tmp}/ui-redesign/<slug>/`, which also holds `after/` and `compare/`):
   - screenshots of every in-scope page at 375 and 1440 px (plus 768 when the layout changes there), `before/<page>-<width>.png`, captured with the `ui-design-reviewer` capture rules (ready condition, frozen animations);
   - the measurements: the reviewer's in-page probes (rendered fonts, colors, type sizes, overflow, small targets) and the slop-tells probe (centred share, distinct font sizes, left edges), saved as `before/<page>-<width>.json`;
   - the working inventory in `before/inventory.md`: every link, form, menu, dialog, tab and route that works today, with how it was checked. This is the list that must still work at the end.

   Without a browser, say so: visual claims become inferred and the result cannot be proven, so the report says "not verified".
4. **Run the mechanical scan** from the project root and keep the output:

   ```bash
   python3 "$SKILL_DIR/scripts/redesign_scan.py" <src-or-theme-dir>            # grouped by fix priority, exit 1 on FAIL
   python3 "$SKILL_DIR/scripts/redesign_scan.py" <src-or-theme-dir> --json     # full list with file:line
   python3 "$SKILL_DIR/../ui-design-system/scripts/page_preflight.py" <built-page.html>   # rendered-HTML checks
   ```

   `$SKILL_DIR` is the folder containing this SKILL.md. The scanner reads source; the preflight reads built HTML; together they cover structure, focus, motion, tokens and the generic tells. Both report candidates: confirm each on screen.
5. **Run the judgment audit** with [references/audit-checklist.md](references/audit-checklist.md) on the before screenshots, never on the code, area by area: typography, color and surfaces, layout, interactivity and states, content, component patterns, icons and imagery, code quality, omissions. Record each finding as one row: area, where (page and element or file:line), evidence (screenshot, measurement or scan rule), fix, risk. A **review only** scope stops here: report the rows with their measurements and name the three changes that would move the page most.
6. **Plan the fixes in this order**, biggest effect for least risk first:

   | Order | Area | Typical change |
   |---|---|---|
   | 1 | Type | faces: one characterful family (or a display and text pair) with fallbacks and `font-display: swap`; scale: a decisive body-to-heading jump, about five sizes, tracking on large headings, measure about 65 characters, `text-wrap: balance` |
   | 2 | Color | one ground, one ink, one accent; one gray family; off-black instead of `#000`; tinted shadows |
   | 3 | Frame | max-width container with equal side margins, section rhythm (more space between sections than inside them), a title on the first screen that says what this is, a heading on every section (wording from the owner, or marked inferred), aligned card internals |
   | 4 | States | hover, active and `:focus-visible` on every control; loading, empty, error and success views |
   | 5 | Stock components | replace icon-card rows, pill badges, gradient blobs, three equal cards and carousel testimonials only where content supports it |

   In a restyle, rows 1, 2 and 5 take their values from the approved direction. Show the plan with the finding rows mapped to it before editing when more than one page or a shared stylesheet changes.
7. **Apply area by area, keeping the stack, the content and what works.** One area per commit or reviewable change set. Rules: no framework or styling-library migration; stay in the existing styling method and components; check the dependency file before importing anything; express new values as tokens or theme settings, not inline literals; animate only `transform` and `opacity` and respect `prefers-reduced-motion`; replace placeholder or cliché copy only with wording the owner supplied or approved, mark the rest `<!-- inferred: ... -->`.
8. **Verify after each area**, not only at the end: build and tests pass, the scan shows the fixed rules gone, and nothing in `before/inventory.md` broke. A change that makes contrast, focus or layout worse is reverted, not patched over.
9. **Prove it.** Record the after the same way into `after/` (same pages, widths, capture settings and probes), put each pair side by side (`png_diff.py before/home-1440.png after/home-1440.png --sheet compare/home-1440.png` from `ui-design-reviewer`), and click through every item of `before/inventory.md` again. For a final independent check, hand the after state to `ui-design-reviewer` in `verify` mode with the before folder as the baseline.
10. **Report**: bottom line first, then a before/after table per page (screenshots and the probe numbers side by side: fonts, distinct sizes, centred share, overflow, contrast), the scan counts before and after, the inventory click-through result, remaining findings with the reason each is kept, and everything not verified (devices, browsers, logged-in states).

## Verification

- `before/` and `after/` hold screenshots and probe JSON for every in-scope page at the same widths and capture settings, or the report says they could not be taken and marks the result "not verified".
- Every item of `before/inventory.md` was clicked through again after the last change and still works.
- `redesign_scan.py` exits 0 (no FAIL), and every remaining WARN is fixed or justified in the report; `page_preflight.py` FAILs are fixed.
- Build, tests and a click-through of links and forms pass after the last change.
- Each commit or change set maps to one area of the fix order; the stack, routes, brand colors and owner-supplied copy are unchanged unless the owner approved.

## Pitfalls

| Pitfall | Do instead |
|---|---|
| Rewriting the site or switching framework or CSS library | Improve what exists; migrations are a separate decision |
| Starting edits before recording what works | `before/` screenshots, probes and the working inventory first; without them the after cannot be proven |
| Judging the redesign from the code you just wrote | Judge the after screenshots and numbers; your intent is not on the page |
| Removing tells and leaving the gap empty | Close the gap or let content or a picture take the space; an emptied page is thin, not finished |
| Changing the brand's direction during a polish pass | Keep the identity; a new direction belongs to `ui-design-system` |
| Font swap without loading strategy | Self-host or preload, set fallbacks with similar metrics, check layout shift |
| Invented testimonials, metrics, names or dates to look "realistic" | Real content from the owner; demo data only in mockups and labelled as such |
| Placeholder images hot-linked from third-party hosts | Owner's assets or local placeholders; external hosts leak visitor data and break later |
| Grain, blur and glass layers on every section | Use one surface effect, check contrast on it and measure paint cost |
| Removing a pattern the scan flags without looking (three columns can be right) | Treat scan output as a candidate; decide on the rendered page |
| Editing parent theme or plugin files on WordPress | Child theme, `theme.json` or the theme's customization layer |
| Fixing everything in one large diff | One area per change set, verified before the next |
| Cookie banner, legal links or consent text decided by the agent | List the gap; the owner decides the legal text |

## References

- [references/audit-checklist.md](references/audit-checklist.md): the full audit by area with the tell, the fix and how to check it, plus upgrade techniques and their costs.
- `scripts/redesign_scan.py`: static scan for generic and unfinished patterns (run with `--help`). Tests: `python3 -m unittest discover -s tests -v` from this folder.
