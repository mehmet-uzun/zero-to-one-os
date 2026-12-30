# TypeScript and Node.js

Assumes Node.js 20 LTS or later and TypeScript 5.x with `strict`. For NestJS also read [typescript-nestjs.md](typescript-nestjs.md).

## Detect

- `package.json`: `engines.node`, `"type": "module"` (ESM) or CommonJS, `scripts` (the real build, test, lint and typecheck commands), framework dependency (`express`, `fastify`, `hono`, `@nestjs/core`, `next`).
- Package manager from the lock file: `package-lock.json` npm, `pnpm-lock.yaml` pnpm, `yarn.lock` yarn, `bun.lock` / `bun.lockb` bun. Use that one; never mix.
- `tsconfig.json`: `strict`, `module`/`moduleResolution`, `noUncheckedIndexedAccess`. Validation library: zod, valibot, class-validator, joi. Express major version (4 or 5) changes error handling.

## Decide before coding

New service or new component in an unclear context: ask instead of defaulting.

| Situation | Usual choice |
|---|---|
| Edge or serverless, cold start matters | Hono |
| High-throughput JSON API | Fastify |
| Large team, wants structure and DI | NestJS |
| Existing app, largest middleware ecosystem | Express |
| API next to a React front end | The front-end framework's route handlers or tRPC |

In an existing project, keep its framework and patterns. Ask: deployment target, cold-start sensitivity, team experience, legacy code to keep.

## Idioms

- `strict: true`; no `any` (use `unknown` and narrow); `readonly` for data that should not change; discriminated unions with an exhaustive `never` check in `switch`.
- One source of truth for types at boundaries: infer from the schema (`type User = z.infer<typeof UserSchema>`) instead of a hand-written interface that drifts.
- ESM for new projects; `node:` prefix for built-ins (`import { readFile } from "node:fs/promises"`); `import type` for type-only imports.
- Built-in `fetch` with a deadline: `fetch(url, { signal: AbortSignal.timeout(5000) })`.
- Node 22.6+ can run `.ts` files by stripping types, but it does not type-check: `tsc --noEmit` stays in the closing chain.
- Layering: route/controller (HTTP details, validation) to service (business logic, framework-free) to repository (data access only). Dependencies come through constructors so each layer can be tested alone. Collapse the layers for a small script; ask "will this grow?".

## Validation

Validate at every boundary: request body, params, query, headers, cookies, uploaded files, external API responses, and environment variables at start-up.

```typescript
const Env = z.object({
  DATABASE_URL: z.string().url(),
  NODE_ENV: z.enum(["development", "test", "production"]).default("development"),
  PORT: z.coerce.number().int().default(3000),
});
export const env = Env.parse(process.env);   // throws at boot, not at the first request
```

- `safeParse` at request boundaries, branch on `success`, return `error.flatten().fieldErrors` (or the project's error shape) as 400 or 422.
- `z.coerce.number()` / `z.coerce.date()` for strings from forms and URLs. **`z.coerce.boolean()` turns any non-empty string, including `"false"` and `"off"`, into `true`.** Use `z.enum(["true", "false"]).transform((v) => v === "true")`, or `z.stringbool()` on Zod 4.
- `.optional()` only adds `undefined`: an empty string from a form is still a string and runs through the inner checks (an optional email field rejects `""`, a bare optional string accepts it as a value). When empty means "no value", map `""` to `undefined` first (`z.preprocess((v) => (v === "" ? undefined : v), z.string().email().optional())`).
- `z.object` strips unknown keys by default; use `.strict()` where unknown keys should be rejected.
- Distinct create and update schemas when constraints differ; `.partial()` is not always enough. Pass `path` in `.refine()` for cross-field errors so they attach to the right field.

## Concurrency

| Need | Use |
|---|---|
| Sequential dependent steps | `await` in order |
| Independent operations, all must succeed | `Promise.all` |
| Independent operations, some may fail | `Promise.allSettled`, then inspect each |
| Deadline or first answer wins | `AbortSignal.timeout`, `Promise.race` |
| Many items against a rate-limited service | A bounded pool (for example `p-limit`) |

- Never block the event loop in request paths: no `readFileSync`, `execSync` or synchronous crypto; CPU-heavy work goes to `worker_threads` or a job queue.
- Stream large data with `pipeline()` from `node:stream/promises` so back-pressure and errors are handled.
- Graceful shutdown on `SIGTERM`: stop accepting connections, finish in-flight requests with a deadline, close database pools, then exit.
- Unhandled promise rejections crash the process by default: let it crash and restart under a supervisor rather than continuing in an unknown state; log the cause first.

## Errors

```typescript
export class AppError extends Error {
  constructor(message: string, readonly statusCode = 500, readonly code = "INTERNAL",
              readonly isOperational = true) {
    super(message);
    this.name = new.target.name;
  }
}
export class NotFoundError extends AppError {
  constructor(message = "Resource not found") { super(message, 404, "NOT_FOUND"); }
}
export class ConflictError extends AppError {
  constructor(message: string) { super(message, 409, "CONFLICT"); }
}
```

- Throw from any layer; catch once in a central error middleware that maps `AppError` to its status and a stable error code, and answers anything else with a generic 500.
- Clients get status, error code and a safe message; logs get the stack, request ID, route and user ID. Never send stack traces or SQL errors to clients.

| Situation | Status |
|---|---|
| Malformed input | 400 |
| Missing or invalid credentials | 401 |
| Authenticated but not allowed | 403 |
| Not found | 404 |
| Duplicate or state conflict | 409 |
| Well-formed but violates a business rule | 422 |
| Server fault | 500 |

- Express 4 does not catch rejected promises from `async` handlers: wrap handlers (`(fn) => (req, res, next) => Promise.resolve(fn(req, res, next)).catch(next)`) or use a small library that patches it. Express 5 forwards rejected promises to the error middleware on its own.

## Security

- Parameterised queries only. Never build SQL column or table names from request keys (`Object.keys(req.body)` into `SET ...`): map through an allowlist.
- Password hashing with argon2 or bcrypt; JWT verification checks signature, expiry and an allowlist of algorithms.
- Security headers (helmet or equivalent), rate limiting on public endpoints, CORS with explicit origins (never `*` together with credentials), HTTPS in production, secrets only from the environment, dependencies audited (`npm audit` or the package manager's equivalent).

## Testing

- The runner the project uses (`node:test`, Vitest, Jest); HTTP-level tests with supertest or the framework's inject helper.
- Test the error middleware and the validation layer directly: invalid body, unknown fields, wrong types, coerced booleans.
- Mock at module or network boundaries, not the code under test. Runner specifics: `test-stack-patterns`.

## Anti-patterns

| Anti-pattern | Fix |
|---|---|
| Business logic in route handlers | Service layer |
| `any` at boundaries, unvalidated `req.body` | Schema parse, inferred types |
| `z.coerce.boolean()` on form input | Explicit enum transform or `z.stringbool()` |
| Sync file or crypto calls in request handlers | Async APIs or workers |
| Swallowed promise (`void doThing()` with no catch) | Await it, or attach error handling |
| Dynamic SQL identifiers from user keys | Allowlist mapping |
| Stack traces in API responses | Central error handler with safe messages |
| Express 4 async handler without wrapper | Wrapper or Express 5 |
| New framework for an existing project | Follow the project's framework |

## Closing chain

Use the project's package manager and scripts; the generic equivalents are:

```bash
npx tsc --noEmit              # or: npm run typecheck
npm run lint                  # eslint or biome, as configured
CI=true npm test              # one-shot, no watch mode
npm run build
npm run test:e2e              # when present and relevant
```

If the project uses Prisma, check `npx prisma migrate status`; for other ORMs use their migration status command.
