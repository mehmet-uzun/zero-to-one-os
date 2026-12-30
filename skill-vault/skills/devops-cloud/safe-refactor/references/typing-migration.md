# Type migration (adding types without changing behavior)

Applies to JavaScript to TypeScript, untyped Python to type-hinted Python, and weakly typed files.

## Per file
1. Read the file; rename `.js` to `.ts` (`.jsx` to `.tsx`) only for a JS to TS migration; create the compiler config if missing, strict mode on.
2. Find weak spots: `any`, implicit any parameters, untyped variables, untyped exports.
3. Infer from usage: call sites give parameter and return types; imported modules may ship types (check for missing third-party types).
4. Add explicit types at function boundaries (parameters and return types of all exported functions); let inference handle locals.
5. Interfaces for object shapes, type aliases for unions and primitives; use utility types (`Partial`, `Pick`, `Omit`) instead of duplicating shapes; `readonly` for values that must not change; const assertions for literals.
6. Use `unknown` instead of `any` for truly unknown values and narrow it before use.
7. Convert `require`/`module.exports` to `import`/`export` only in a JS to TS migration, and only when the module system allows it.
8. Add null checks where a value can be null or undefined; type callbacks, event handlers and promises with real signatures.
9. Run the compiler; report remaining errors under strict mode.

## Hard rules
- Add types only. Runtime behavior does not change; the diff, apart from imports and annotations, should be empty.
- Never silence an error with a type assertion (`as`, `# type: ignore`) when the root cause can be fixed; assertions only where narrowing is impossible, each with a comment saying why.
- Do not widen to `any` to make the compiler pass.

## Report
Types added, `any` remaining (count and where), type coverage percentage of exported functions (target 100%), compiler output after the change.
