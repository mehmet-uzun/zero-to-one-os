# Fix loop (mode `fix` only)

Runs only when the user asked for fixes. The review report from `qa` or `verify` is the change scope; nothing outside it is touched.

## 1. Preconditions

- `git status --porcelain` is empty. If not, stop with `BLOCKED: working tree has uncommitted changes` and let the user commit, stash or abort. Never stash or commit their work yourself.
- The dev server is running and the baseline captures from the review exist (they are the "before" images).
- Commits only when the handoff says `allow_commits: yes`. Otherwise save each fix as a patch: `git diff > OUT/patches/finding-NNN.patch` and keep going on the working tree.

## 2. Per finding, in severity order

1. **Locate the source.** Search for the class name, component name, text or test id seen in the snapshot; then use the styling method to choose the file:

| Styling method | How to detect | Edit |
|---|---|---|
| Plain CSS | `*.css` imported globally or per component | the global or component stylesheet |
| Sass | `*.scss`, `*.sass` | the partial that defines the selector |
| CSS Modules | `*.module.css` | the module next to the component |
| Utility classes | a utility-framework config file, class lists in markup | the class list in the component, or the theme config for tokens |
| CSS-in-JS | `styled.` calls, `css` props, style objects | the JS or TS file that defines the style |
| Inline styles | `style=` attributes | the component, preferably moving the value to a token |

   If the style is generated at build time or the file cannot be found, check the dependency manifest and ask in the report rather than guessing.
2. **Make the smallest change** that resolves the finding. CSS and token changes before structural component changes. Follow the project's existing patterns; no refactors, features or unrelated "improvements".
3. **Commit or save the patch:** one per finding, message `style(design): FINDING-NNN short description`. Never bundle two findings.
4. **Re-test:** reload (or wait for hot reload), capture the same page, width, theme and state as the before image, and check the console. A new console error or a broken neighbour is a regression.
5. **Classify:** `verified` (re-test shows the fix, no new errors), `best-effort` (applied, but the state could not be reproduced for re-test), `reverted` (regression: `git revert HEAD` for a commit, or `git apply -R` for the patch; mark the finding `deferred`).
6. Only when the fix changed JavaScript behaviour (a dropdown, conditional rendering, state handling), add a regression test following the project's existing test conventions; never edit existing tests or CI configuration. CSS-only fixes are covered by re-running the review.

Mark findings that source cannot fix (third-party widget, content the team must supply) as `deferred` regardless of severity.

## 3. Self-regulation

After every 5 fixes, and after any revert, compute the risk:

```
start at 0 %
each revert                            +15 %
each CSS-only file change              +0 %
each component file change (JSX, TSX, Vue, Svelte and similar)  +5 % per file
each fix after the 10th                +1 %
touching a file unrelated to the finding  +20 %
```

Above 20 %: stop, report what was done, and ask whether to continue. At most 3 attempts per issue; on the third failure, defer it and describe what was tried. Hard cap: 30 fixes per run.

## 4. Close

- Re-run the review on every affected page at the same widths and themes.
- If the overall result is worse than the baseline (new HIGH findings, more console errors), say so first.
- Report per finding: status, commit SHA or patch path, files changed, before and after paths. Then totals (verified, best-effort, reverted, deferred), the final risk figure, and a one-line summary suitable for a pull request description.
