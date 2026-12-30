---
name: reverse-prd
description: "Reverse-engineer requirements from an existing codebase, screenshots or designs: page, field, API and business rule inventory into a PRD. TR: koddan PRD, tersine gereksinim, ekran görüntüsünden özellik listesi, mevcut ürün envanteri"
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Reverse PRD

Turn an existing product (code, screenshots or design frames) into a requirements inventory that a product manager can read and an engineer or AI agent can use to rebuild every page and endpoint.

Two modes: **code mode** (frontend, backend or fullstack repository) and **visual mode** (images). Pick by input; both end in documents that describe WHAT the product does, in business language.

## When to use

- Documenting a product that has no PRD, or whose PRD drifted from the code.
- Taking over, auditing, migrating or rebuilding a system and needing a feature, field, API and rule inventory.
- Extracting a feature list from competitor screenshots or design exports.
- Specifying the missing API of a prototype that runs on mock data.

## When not to use

- Writing a PRD for a product that does not exist yet: that is forward requirements work, not reverse.
- Code review, architecture analysis or dependency mapping: this skill records product behavior, not code quality.
- Turning an existing PRD into tickets or tests.

## Audience and language rules

Dual audience: product and business readers need to know what the system does; engineers and agents need enough detail to reconstruct fields, interactions and relationships. Write non-technical language and omit no business detail. Include technical details only where they change product behavior: API paths, validation rules, permission conditions.

Write "page loads the first page of results on open", not "useEffect fetches on mount".

## Code mode

Supported: React, Vue, Angular, Svelte, Next.js (app and pages routers), Nuxt, SvelteKit, Remix, Astro; NestJS, Express, Fastify, Django and DRF, FastAPI, Flask. For backend-only projects a "page" becomes an API resource group or admin view; routes become endpoints, components become controllers, interactions become request and response flows. Framework lookup tables: [references/framework-patterns.md](references/framework-patterns.md).

### Steps

1. **Global scan.** Identify the framework from `package.json`, `manage.py`, `requirements.txt` or `pyproject.toml`. Locate routes, components, API layer, state, i18n files (field display names often live there), and for backends modules, controllers, services, DTOs or serializers, entities or models, guards, middleware, admin config.
2. **Inventory.** Build the page inventory (route path, page title, module or menu level, source files; for file-system routing infer from the directory tree). For backends build the endpoint inventory (path, method, handler, owning module, auth required). Capture global context before pages: global state, shared layout and guards, enums and constants, API base config and interceptors, models and relationships, middleware.
3. **Optional scaffold.** Run the helper scripts (stdlib only):
   ```bash
   python3 scripts/codebase_analyzer.py <project> -o <scratch>/analysis.json
   python3 scripts/codebase_analyzer.py <project> -f markdown
   python3 scripts/prd_scaffolder.py <scratch>/analysis.json -o prd/ -n "<Product name>"
   ```
   The analyzer is heuristic regex scanning: treat its page and API counts as a starting list and verify against the real route config. Config routes are read only from files whose name contains `router`, `routes` or `routing` (plus file-system routing for Next, Nuxt, SvelteKit, Remix, Astro); if routes are declared elsewhere, the page count is 0 and you list them by hand. Route path strings can also show up in the API list.
4. **Page-by-page analysis.** One Markdown file per page, using the dimensions below.
5. **Generate documents** in the structure below, then run the quality checklist.

For more than 15 pages work in batches of 3-5 per module with user confirmation between batches: [references/large-projects.md](references/large-projects.md).

### Analysis dimensions per page

- **Overview**: one sentence of purpose, where it sits in the system, what brings a user here.
- **Layout and regions**: search area, table, detail panel, action bar, tabs.
- **Field inventory (be exhaustive).** Form fields: name, type, required, default, validation, business description. Lists: search and filter fields (type, enum options), table columns (format, sortable, filterable), row actions. Field name priority: hardcoded display text, i18n values, `placeholder`, `label` or `title` props, variable name as last resort.
- **Interactions** as "user action, system response": trigger, response, validation, API call, success, failure. Cover page load defaults, search and reset, CRUD, pagination, sorting, selection and bulk actions, status transitions (pending, approved, rejected), import and export, field interdependencies, role-based visibility, polling and auto-refresh, debounce.
- **API dependencies.** Integrated API (real HTTP calls): name, method, path, trigger, key params, notes. Mock API: see below.
- **Page relationships**: inbound pages and parameters, outbound navigation, data coupling (which page refreshes which).
- **Business rules** that fit nowhere else.

### Mock versus integrated

Mock signals: `setTimeout` or `Promise.resolve()` returning data, data defined in the component or in `*.mock.*` files, a `__mocks__` directory. Integrated signals: `axios`, `fetch` or a service layer hitting real paths.

For a mock page, reverse-engineer the API the page needs from its behavior and data shape: method, suggested path, trigger, input params (name, type, required, description), output fields (name, type, description), core business logic. Label it `[Mock - verify with backend]`.

### Output structure

```
prd/
  README.md               system overview, module table, page inventory with links, permission model, common patterns
  pages/NN-<module>-<page>.md   one self-contained file per page
  appendix/enum-dictionary.md
  appendix/page-relationships.md
  appendix/api-inventory.md
```

Per-page file: header with route, module and date; Overview; Layout; Fields (one table per region); Interactions (Page Load, then one subsection per scenario with Trigger, Behavior, Special rules); API Dependencies table; Page Relationships (From, To, Data coupling); Business Rules. Modals and drawers are documented inside the page that opens them, never as separate files.

### Page type focus

| Type | Focus |
|---|---|
| List or table | Search conditions, columns, row actions, pagination, bulk operations |
| Form (create, edit) | Every field, validation, interdependencies, post-submit behavior |
| Detail | Displayed info, tab or section organization, available actions |
| Dashboard | Data cards, chart meaning, filter dimensions, refresh frequency |
| CRUD endpoint | DTO or serializer fields, validation, permissions, pagination, filtering, sorting |
| Auth endpoint | Login and register flow, token format, refresh, reset, OAuth providers |
| File upload | Accepted types, size limits, storage, processing |
| Webhook or event | Trigger, payload shape, retry policy, idempotency |
| Background job | Trigger, schedule, input and output, failure handling |
| Django admin | Registered models, `list_display`, `search_fields`, filters, inlines, custom actions |

## Visual mode

Input is screenshots or design frames. Use five phases: scope confirmation, parallel analysis by three subagents per image (UI, interaction, business, launched in one message), synthesis, completeness review against the images, dated plan file `docs/plans/YYYY-MM-DD-<product>-features.md`. Full procedure, scope questions, output template: [references/visual-mode.md](references/visual-mode.md). Subagent prompts and JSON schemas: [references/subagent-prompts.md](references/subagent-prompts.md).

Core rule: say what to build, never how; no technology stack in tasks. Anything not visible (empty, error, permission states) is `[TBC]`.

## Key principles

1. Business language first.
2. Hunt hidden logic: field interdependencies, conditional button visibility, data formatting (currency decimals, date formats, status label mappings), default sort and page size, debounce, polling.
3. List every enum value and meaning; enums hide in constants files, `valueEnum` configs and API response mappers.
4. Mark uncertainty `[TBC]` with what you observed and why you are unsure. Never fabricate business meaning.
5. Keep each page file self-contained; use relative links to other pages and the appendix.

## Verification

Run [references/prd-quality-checklist.md](references/prd-quality-checklist.md) before delivery: every route has a document; every field, column, button and endpoint is listed; mock versus integrated is marked; enums are exhaustive; route paths, labels, validations and permission conditions match the code (spot-check at least three pages against the source); uncertain items carry `[TBC]`; README, `pages/` and the three appendix files exist. For visual mode, compare the final list with the images once more.

## Pitfalls

| Pitfall | Fix |
|---|---|
| Component name used as page name | `UserManagementTable` becomes "User Management List" |
| Skipping modals and drawers | They hold critical logic; document fully inside the parent page |
| Missing i18n field names | Read translation files, not only JSX |
| Ignoring dynamic route params | `/order/:id` means the page needs an order ID to load |
| Forgetting permission controls | Record which roles see which pages and buttons |
| Assuming every API is real | Check for mock patterns first |
| Skipping Django `admin.py` | List filters, custom actions and inlines carry business rules |
| Missing NestJS guards and pipes | `@UseGuards` and `@UsePipes` hold auth and validation logic |
| Ignoring DB constraints | `unique`, `max_length`, `choices` are validation rules |
| Overlooking middleware | Auth, rate limiting and CORS define system-wide behavior |
| Trusting the analyzer output | It is regex based; confirm routes and APIs in the source |

## Requirements

`python3` (stdlib only) for the two scripts in code mode. Visual mode needs a model that can read images and permission to spawn subagents. No paid service or key needed.

## References

- [references/framework-patterns.md](references/framework-patterns.md): where routes, state, APIs, forms, permissions live per framework.
- [references/prd-quality-checklist.md](references/prd-quality-checklist.md): completeness, accuracy, readability, structure, backend checks.
- [references/large-projects.md](references/large-projects.md): batching and subagent use.
- [references/visual-mode.md](references/visual-mode.md), [references/subagent-prompts.md](references/subagent-prompts.md): screenshot pipeline.
