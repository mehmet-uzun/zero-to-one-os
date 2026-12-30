---
name: frontend-implementation
description: "Write or review framework-idiomatic web UI code: component architecture, hooks and effects, state, form state, SSR and hydration, utility CSS theming, component libraries, i18n wiring, mockup to code. TR: bileşen kodu, durum yönetimi, form kodu, çatıya uygun kod"
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Frontend implementation

Write or review web UI code that is idiomatic for the stack the project actually uses, fast by construction and safe at the server/client boundary: detect the stack, apply the universal rules in impact order, load only the matching stack reference, and finish with typecheck, lint, test and build.

## When to use

- Writing a new component, page, route, hook, store, form or data-fetching layer in a web frontend.
- Reviewing or refactoring frontend code (pull request, "is this React/Vue/Angular code right?").
- Fixing hydration mismatches, effect loops, stale closures, re-render storms, form state bugs.
- Setting up or fixing utility CSS theming, dark mode, a copy-in component library or a bundler config.
- Turning a mockup, screenshot or design-tool frame into code.
- Wiring i18n keys into components.

## When not to use

- Choosing the visual direction, palette, fonts or writing `DESIGN.md`: use `ui-design-system`.
- Craft rules for focus, spacing, contrast and states while editing a component: use `ui-craft-rules` (load both when building UI).
- Animation and transitions: use `ui-motion`.
- Measuring page speed, Core Web Vitals or bundle budgets: use `web-performance-budget`; come back here for the code fix it points to.
- Native or cross-platform mobile screens: use `mobile-app-ui`.
- Translating whole locale files or documents: use `translation-localization`.
- Raising form or signup conversion (fields, friction, copy, funnel): use `conversion-optimization`; come back here for the form state code.
- Reviewing a running UI in a browser with screenshots: use `ui-design-reviewer`. Full accessibility audit: `wcag-a11y-auditor`.
- Writing tests for the code: `test-stack-patterns`, `component-story-testing`, `e2e-test-authoring`.

## Requirements

- Nothing mandatory. Uses the project's own package manager, framework CLI, linter and test runner.
- Optional: a copy-in component registry CLI (run only with a version pinned in the project or approved by the user), a design-tool MCP server for design-to-code (some plans need a paid seat; screenshots work without it).

## Steps

1. **Detect the stack; never assume.** Read `package.json` (dependencies and their versions), the lockfile (it names the package manager), and the config files. Record framework, major versions, router, styling, state and data libraries, test runner.

   | Signal | Load |
   |---|---|
   | `react` / `react-dom` | [references/react-components.md](references/react-components.md), [references/rules-by-impact.md](references/rules-by-impact.md) |
   | `next`, `app/` directory | [references/nextjs-app-router.md](references/nextjs-app-router.md) |
   | `vue`, `nuxt`, `*.vue` | [references/vue-nuxt.md](references/vue-nuxt.md) |
   | `@angular/core`, `angular.json` | [references/angular.md](references/angular.md) |
   | `vite.config.*` | [references/vite-bundler.md](references/vite-bundler.md) |
   | `tailwindcss`, `@import "tailwindcss"`, `components.json` | [references/utility-css-and-components.md](references/utility-css-and-components.md) |
   | `@tanstack/*-query`, `swr`, server data in effects | [references/server-state.md](references/server-state.md) |
   | `react-hook-form`, form libraries, server actions with forms | [references/forms.md](references/forms.md) |
   | `i18next`, `vue-i18n`, `next-intl`, `messages/*.json`, `locales/` | [references/i18n.md](references/i18n.md) |
   | Mockup, screenshot or design-tool link in the request | [references/design-to-code.md](references/design-to-code.md) |
   | `manifest.webmanifest`, service worker, `electron`, `@tauri-apps/*` | [references/desktop-and-pwa.md](references/desktop-and-pwa.md) |

   Check also: is an automatic memoization compiler on (`babel-plugin-react-compiler`, `reactCompiler: true`)? Which React version (19 changes `ref`, `use`, form actions)? Is the project RSC/SSR?

2. **Read the project before writing.** Open two or three neighbouring components, the design tokens or `DESIGN.md`, lint config and any `CLAUDE.md`/contributing notes. The project's established pattern wins over this skill when the two conflict and the project pattern is not a bug; say so when you deviate. Fix the rule violations in code you touch; list the ones you saw but did not touch.

3. **Apply the universal rules in impact order** (details and code pairs in [references/rules-by-impact.md](references/rules-by-impact.md)):

   | Priority | Area | Core rule |
   |---|---|---|
   | 1 Critical | Waterfalls | Start independent async work together (`Promise.all`), await late, check cheap sync conditions before awaiting, put Suspense close to the data. |
   | 2 Critical | Bundle | No barrel imports from large libraries (or use the framework's import optimizer), statically analyzable dynamic imports, lazy-load heavy or conditional modules, load analytics after hydration. |
   | 3 High | Server | Authenticate and authorize inside every server action and route handler; no mutable module-level request state in SSR; pass only the fields the client uses across the server/client boundary. |
   | 4 Medium-high | Client data | A server-state cache library instead of fetch-in-effect; one shared listener per global event; passive scroll/touch listeners; versioned, minimal `localStorage`. |
   | 5 Medium | Re-render | Derive during render, never effect + setState; user actions in event handlers; primitive dependencies; functional setState; never define components inside components. |
   | 6 Medium | Rendering | Ternary instead of `&&` when the value can be `0` or `''`; `content-visibility` or virtualization for long lists; hydration-safe client-only values; `defer`/`async` scripts. |
   | 7 Low-medium | JS hot paths | Maps/Sets for lookups, combine iterations, hoist RegExp, `toSorted()` over in-place `sort()` on props or state. |
   | 8 Low | Advanced | Effect events are not dependencies; init once per app load, not per mount. |

   Memoize only with profiler evidence or when all three hold: the component re-renders often, its props are usually equal, and its render is measurably expensive. With an automatic memo compiler on, treat manual-memo rules as review-only.

4. **Respect the architecture limits** (measurable, check them in review):
   - Layering: page > layout > feature > UI primitive; a layer imports only from layers below it.
   - A component past ~150 lines, or a hook doing two independent jobs, gets split.
   - No single JS chunk above ~200 KB gzip; route-level code splitting is the default.
   - Server state lives in the server-state cache, client UI state in local state or a small store, shareable view state (filters, page, tab) in the URL. Never copy server data into a client store.
   - Prefer the framework's server rendering default (server components, SSR, prerender) and opt into client code only for interactivity, hooks or browser APIs.

5. **Write the code.** Order inside a component: hooks, local state, derived values, event handlers, early returns, render. Every component that fetches renders loading, empty and error states. Use semantic HTML (`button` for actions, `a` for navigation), a label for every input, keyboard reachability; leave the deeper craft rules to `ui-craft-rules`. Security floor: no secrets in client-exposed env vars, sanitize any raw HTML binding (`dangerouslySetInnerHTML`, `v-html`, `[innerHTML]`), validate input on the server, treat route and search params as untrusted.

6. **Review mode.** Report findings ordered by the impact table, one line each: `file:line` | rule id (for example `async-parallel`, `server-auth-actions`) | what is wrong | the fix. Separate "must fix" (correctness, security, critical/high impact) from "consider". Do not rewrite working code to match taste.

7. **Finish with the project's own checks**, in this order, and fix what fails before reporting done:

   | Check | Typical command (use the project's scripts if they exist) |
   |---|---|
   | Types | `npx tsc --noEmit`, `vue-tsc --noEmit`, `ng build` (Angular type-checks in build) |
   | Lint | `npm run lint` (hooks rules, a11y rules on) |
   | Tests | `npm test` / `npx vitest run` / `ng test --watch=false` |
   | Build | `npm run build` (Vite and many bundlers do not type-check; step 1 of this table is not optional) |

## Verification

- Typecheck, lint, tests and production build pass; paste the command output, not a summary.
- For UI changes, the page renders in a production build or dev server without console errors or hydration warnings; for visual confirmation hand over to `ui-design-reviewer`.
- Review findings each cite `file:line` and a rule id; every "must fix" is fixed or explicitly deferred with a reason.
- No new `useEffect` that only syncs derived state, no new server action without an auth check, no new secret in a client env var (grep the diff for `NEXT_PUBLIC_`, `VITE_`, `NUXT_PUBLIC_` additions).

## Pitfalls

- Guessing the framework version. Next 15+ `params` are async, React 19 drops `forwardRef` and adds `use()`, Vue 3.5 destructured props are reactive, Tailwind 4 moves theme config into CSS. Read the installed version first.
- Treating "it works in dev" as done. Dev and production builds differ (bundling, hydration, env inlining).
- `useEffect` to keep two pieces of state in sync, to relay a click, or to fetch data. Each has a better pattern in [references/react-components.md](references/react-components.md).
- Hiding a hydration bug with `suppressHydrationWarning` or `ssr: false` instead of making the first render deterministic.
- Adding a global store or context for state that one subtree uses.
- Running a component registry CLI with an unpinned `@latest` or letting it overwrite locally modified components without a dry run and diff.
- Shipping the design screenshot itself as an image asset in design-to-code work.
- Calling a lint or type error "pre-existing" without checking `git stash`/base branch output.

## References

- [references/rules-by-impact.md](references/rules-by-impact.md): the eight rule categories with ids, code pairs and Web Vitals mapping.
- [references/react-components.md](references/react-components.md): composition, effect-free patterns, state location, React 19 APIs, testing rules.
- [references/forms.md](references/forms.md): form state as subscriptions, defaults and reset, controlled inputs, number fields, server-action forms.
- [references/server-state.md](references/server-state.md): query keys, stale vs gc time, mutations, optimistic updates, SSR prefetch.
- [references/nextjs-app-router.md](references/nextjs-app-router.md): SSR meta-framework: server default, streaming, routes, server actions, caching, version notes.
- [references/vue-nuxt.md](references/vue-nuxt.md): SFC framework and its meta-framework: Composition API, Pinia, hydration safety, route rules.
- [references/angular.md](references/angular.md): signal-based framework: version-aware scaffolding, signals, forms, rendering.
- [references/vite-bundler.md](references/vite-bundler.md): env exposure, type-check gap, chunking, stale chunks after deploy.
- [references/utility-css-and-components.md](references/utility-css-and-components.md): utility-first theme architecture, dark mode, variants, copy-in component registry rules.
- [references/i18n.md](references/i18n.md): key usage context, placeholders, safe file edits.
- [references/design-to-code.md](references/design-to-code.md): screenshot as target, asset fidelity, verification.
- [references/desktop-and-pwa.md](references/desktop-and-pwa.md): installable web apps and desktop web shells.
