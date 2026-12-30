# Signal-based framework: Angular

Best practices differ sharply between Angular versions. Read `@angular/core` in `package.json` (or run `ng version`) before giving guidance or generating code.

## Contents

1. Version-aware project creation
2. Generate, then build
3. Components and template control flow
4. Signals: computed, linkedSignal, resource, effect
5. Forms
6. Dependency injection
7. Routing and rendering strategies
8. Anti-patterns
9. Load deeper docs per topic

## 1. Version-aware project creation

Decide the command for a new project strictly in this order:

1. The user asked for a specific version: `npx @angular/cli@<version> new <name>` (ignore any local install).
2. Otherwise run `ng version`. If a CLI is installed, use it: `ng new <name>`.
3. No CLI and no requested version: ask before fetching the latest CLI with `npx @angular/cli@latest new <name>` (it downloads a package).

Do not pin a version in generated instructions unless the user asked for one.

## 2. Generate, then build

- Scaffold with the CLI (`ng generate component|service|directive|pipe|guard`) to match the project's conventions.
- After generating or editing code, run `ng build`. Read every error and fix it before moving on; this step is not optional because it is also the type check.
- Tests: `ng test --watch=false`; component harnesses for interaction; `RouterTestingHarness` for routes.

## 3. Components and template control flow

- Standalone components with `imports: [...]` for everything the template uses.
- Built-in control flow: `@if / @else`, `@for (item of items; track item.id)`, `@switch`, `@defer` for lazy blocks (also the unit of incremental hydration).
- In nested `@for`, capture the outer index with `let outerIdx = $index`; there is no `$parent`.
- Signal inputs and outputs: `name = input('Guest')`, `age = input.required<number>()`, `disabled = input(false, { transform: booleanAttribute })`, `selected = output<string>()`, `value = model<string>()`.
- Host bindings in the `host` metadata object.

## 4. Signals

| Need | Use |
|---|---|
| State | `signal(initial)`; read by calling it: `count()` |
| Strictly derived, never written | `computed(() => ...)` |
| Derived default that the user may override | `linkedSignal(() => options()[0])`, or the `{ source, computation }` form to keep a still-valid previous choice |
| Async data into signals | `resource({ params, loader })` (pass `abortSignal` to `fetch`), or `httpResource` with `HttpClient` interceptors; read `value()`, `hasValue()`, `isLoading()`, `error()`, `status()`; `reload()` to refetch |
| Sync to a non-signal API (analytics, storage, canvas, third-party widget) | `effect()` in an injection context, with `onCleanup` |
| DOM reads and writes after render | `afterRenderEffect({ earlyRead, write, mixedReadWrite, read })`; never read in `write`; client-only |

Never propagate state with an effect (`.set()` inside `effect` to mirror another signal): it causes `ExpressionChangedAfterItHasBeenChecked` errors and loops. Use `computed` or `linkedSignal`. `resource` was experimental in early versions; check the installed version's status.

## 5. Forms

- New form and the installed version supports Signal Forms: prefer Signal Forms.
- Existing forms or older versions: match the project's current strategy (reactive forms for complex, template-driven for simple).
- Signal Forms initial values are `''`, `0` or `[]`, never `null`/`undefined`. Call the field before reading state: `form.email().valid()`. Put `min`, `max`, `disabled`, `readonly` in schema rules, not as HTML attributes on `[formField]` inputs.

## 6. Dependency injection

- `inject()` inside an injection context (constructor, field initializer, factory); elsewhere wrap with `runInInjectionContext`.
- `providedIn: 'root'` for app-wide singletons; component `providers` for per-instance services; `InjectionToken` for non-class values.

## 7. Routing and rendering strategies

- Lazy-load feature routes (`loadComponent`, `loadChildren`); guards with `CanActivate`/`CanMatch` functions; resolvers with `ResolveFn` when data must exist before activation.
- Route transitions via the View Transitions integration when wanted (respect reduced motion).

| Requirement | Strategy |
|---|---|
| SEO + static content | Prerender (SSG) |
| SEO + dynamic content | SSR with hydration (event replay captures early clicks) |
| No SEO, high interactivity | CSR |
| Mixed | Hybrid per route; incremental hydration through `@defer` blocks |

## 8. Anti-patterns

- `effect()` for derived state (use `computed`).
- `null`/`undefined` initial values in signal forms.
- Reading field state without calling the field.
- New forms on older APIs when Signal Forms are available.
- `inject()` outside an injection context.
- `$parent.$index` in nested loops.
- Skipping `ng build` after generating code.

## 9. Load deeper docs per topic

Read only the topic you need from the official guide (angular.dev): components, inputs/outputs, signals, linkedSignal, resource, effects, signal forms, reactive forms, DI, routing (define routes, loading strategies, outlets, navigation, guards, resolvers, lifecycle), rendering strategies, Angular Aria headless components (accordion, listbox, combobox, menu, tabs, toolbar, tree, grid), styling and Tailwind integration, animations (prefer native CSS), testing and harnesses, CLI. If the project configures the Angular MCP server, its documentation tools may be used for the same lookups.
