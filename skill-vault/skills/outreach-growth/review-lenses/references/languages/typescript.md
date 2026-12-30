# TypeScript and JavaScript review notes

Load with `universal.md`. Only TypeScript and JavaScript specifics are here. For `.tsx`, `.jsx` and `.vue` also load `ui-components.md`; its lane table says which items belong where.

## Before reviewing

- Use the project's own check script first (`npm run typecheck`, `pnpm lint`, and so on). Without one, type-check with the `tsconfig` that actually covers the changed files (in project-reference setups, the repo's non-emitting solution check), not blindly the root config: `tsc --noEmit -p <config>`. Skip the type check for JavaScript-only projects.
- A change to `tsconfig*.json` or lint config that weakens strictness (`strict`, `noImplicitAny`, `strictNullChecks` turned off, rules disabled) is an explicit finding.
- Example commands: `npx eslint .`, `npx prettier --check .`, `npm audit` (or the package manager's equivalent), `vitest run`, `jest --ci`.

## Risk signals

- `console.log` or `debugger` left in production code.
- `// eslint-disable`, `@ts-ignore`, `@ts-expect-error`, `@ts-nocheck` without a reason.
- `any` without justification; `eval` or `new Function` anywhere.

## Security

- `eval` / `new Function` with dynamic input.
- `innerHTML`, `outerHTML`, `document.write` with user-controlled data: use `textContent` or a sanitizer.
- Path traversal: user input in `fs` calls or `path.join` without `path.resolve` plus a prefix check.
- Prototype pollution: merging untrusted objects into plain objects (deep merge, `Object.assign` from parsed JSON) without schema validation or `Object.create(null)`.
- `child_process.exec` / `spawn` with user input: allowlist and pass arguments as an array.
- JWTs decoded without verifying the signature.
- Cookies without `httpOnly` / `secure` / `sameSite`.
- External data accepted at a boundary without schema validation (zod, valibot, joi or the project's choice).

## Type safety

- `any` where `unknown` plus narrowing or a precise type works.
- Non-null assertions (`value!`) without a preceding guard.
- `as` casts to unrelated types to silence an error: fix the type instead.
- Public functions without explicit return types where inference leaks `any`.
- Narrow with `typeof`, `instanceof` or discriminated unions instead of casting.
- `catch (e)` used as `any` without narrowing.

## Async

- Floating promises: async calls neither awaited nor given `.catch()` (event handlers and constructors are typical spots).
- `array.forEach(async ...)`: `forEach` does not await; use `for...of` or `Promise.all`.
- Sequential `await` in a loop for independent work: `Promise.all`; `Promise.allSettled` when one failure must not cancel the rest.
- No process-level `unhandledRejection` handling in Node services.
- Callbacks mixed with `async`/`await` in the same flow.

## Errors

- `JSON.parse` on external input without `try`/`catch`.
- Throwing strings or plain objects instead of `Error` (or a subclass for domain errors).
- Re-throwing a new `Error` without `{ cause }`: the original stack is lost.

## Resources

- Streams without `close`/`destroy` on error.
- Event listeners added in a loop or per request and never removed.
- `setInterval` / `setTimeout` handles not cleared when the owner unmounts or shuts down.
- Database clients or pool connections not released.

## Node.js specifics

- Synchronous `fs` calls (`readFileSync`) in request handlers block the event loop.
- `process.env` read without startup validation or a fallback.
- `require()` in ESM code, or mixed module systems without intent.

## Performance

- Several `filter`/`map`/`find` passes over the same large array where one pass works.
- DOM queries inside loops.
- `JSON.parse` / `JSON.stringify` on large objects in hot paths.
- Whole-library imports where a named or tree-shakeable import exists.

## Idioms

- `var`: use `const` by default, `let` when reassigned.
- `==` instead of `===` (except deliberate `== null`; flag it when only one of `null`/`undefined` is intended).
- Prefer `?.` and `??` over manual null guards, but deep `a?.b?.c?.d` with no fallback can hide a missing required value.
- Magic numbers or strings: named constants or enums.
- Module-level mutable state shared across requests.
