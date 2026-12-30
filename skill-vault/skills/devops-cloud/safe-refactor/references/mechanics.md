# Refactoring mechanics

Each recipe is one atomic change. After each: tests, type check, lint. Commit when green.

## Extract (function, module, hook, component, method)
1. Data flow of the selected block: variables defined outside and read inside become parameters; variables changed inside and read after become return values; list side effects (I/O, mutation, DOM).
2. Pick the unit: function for pure logic with clear inputs and outputs; module for a cohesive group; class method when it belongs to one object's data; hook for stateful logic with lifecycle (React and similar); component for a UI section with a props interface.
3. Name by purpose, not implementation. Give parameters and return type explicit types.
4. Fewer than 5 parameters; with more, pass an options object.
5. Replace the original block with a call, update imports and every call site if the unit moved, keep the error handling identical.
6. Report: `Extracted <type> <name> from <file> to <file>; params; returns; lines replaced; tests pass/fail`.

State logic: one cohesive hook or object for related state beats many tiny single-field hooks; do not extract a thin wrapper that only passes through.

## Rename (symbol, file, column, route)
1. Classify: variable, function, class, file, database column, CSS class, config key, route.
2. Find all references: source (imports, exports, type references), tests, config (env vars, CI, path aliases), docs, string literals (API routes, error messages), derived names (renaming `User` also touches `UserProps`, `UserSchema`).
3. Handle case variants separately: `myFunc`, `MyFunc`, `MY_FUNC`, `my_func`; keep each convention.
4. Exclude dependency and build directories (`node_modules`, `vendor`, `dist`).
5. Preview every changed line and flag ambiguous matches; get confirmation before applying when matches are ambiguous.
6. Apply in one pass, then type check and run tests.
7. Risk tiers: local variable SAFE; exported symbol, route, database column and config key are RISKY (external consumers, stored data); they need a compatibility alias or migration plan.

Rename priority (naming problems): a name that hides a side effect (`getUser` that also saves) is critical; a vague name (`process`, `data`, `temp`) is major; a convention violation is minor. Fix the misleading name first.

## Split a complex unit
1. Score it by hand or with a tool: count conditionals (`if`, `case`, ternary, `&&`/`||`), nesting depth, lines, state hooks, effects. Decide before touching it: simple (low score) needs no refactor; very high score means refactor before writing tests only if tests cannot be written otherwise, and then write characterization tests for the extracted parts.
2. Drivers and moves:

| Driver | Move |
|---|---|
| Nested conditionals (> 3) | guard clauses and early returns |
| Chain of `if/else` on a type or key | lookup table (or strategy objects) |
| Complex boolean | named boolean variables |
| Loop with several responsibilities | separate loops or higher-order functions |
| Type-check conditionals | polymorphism |
| Scattered state or modal flags | one state unit (reducer, enum, state object) |
| 5+ related state variables | extract one hook or object |
| 300+ lines, several UI sections | split into sub-components, parent only orchestrates |
| Data fetching inside the unit | move to the data layer; do not add passthrough wrappers |

3. Extracted functions stay small (about 15 lines) and single-purpose; target cyclomatic 5 or less for the main function.
4. No new dependencies. If the function has no tests, write them first.
5. Re-measure at the end and report before and after.

## Move
Move one symbol at a time, update imports, keep a re-export only if external consumers need a deprecation window, then remove it. Check dependency direction: a move must not create a cycle.
