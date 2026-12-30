# JavaScript and TypeScript

## Runner config skeletons

```typescript
// vitest.config.ts
export default defineConfig({ test: { globals: true, environment: "node",
  coverage: { provider: "v8", reporter: ["text", "html", "lcov"], exclude: ["**/*.d.ts", "**/dist/**"] },
  setupFiles: ["./src/test/setup.ts"] } });
```
```typescript
// jest.config.ts
const config: Config = { preset: "ts-jest", testEnvironment: "node", roots: ["<rootDir>/src"],
  testMatch: ["**/__tests__/**/*.ts", "**/?(*.)+(spec|test).ts"],
  coverageThreshold: { global: { branches: 80, functions: 80, lines: 80, statements: 80 } } };
```
Use the API of the runner the project has: `vi.*` in Vitest, `jest.*` in Jest, `mock` and `mock.module` from `bun:test` in Bun's native runner (coverage thresholds in `bunfig.toml`). Never mix them.

## Patterns

- Pure functions: table of inputs with literal expected values; include zero, negatives, and the error branch (`expect(() => divide(10, 0)).toThrow("Division by zero")`).
- Classes: fresh instance in `beforeEach`; one `describe` per method; test error branches (already exists, not found).
- Async: `await expect(service.fetchUser("999")).rejects.toThrow("User not found")`; mock the network boundary and assert the call arguments with `expect.objectContaining`.
- Dependency injection through an interface beats module mocking: pass `{ findById: vi.fn(), create: vi.fn() }` typed as the interface, use `vi.mocked(...).mockResolvedValue(...)`, and give each branch (found, missing, failing) its own value.
- Spies: `vi.spyOn(logger, "info")`, restore in `afterEach`; assert logging only when the log is the contract.
- Module mocks (`vi.mock("nodemailer", ...)`) only for slow or external libraries you cannot inject.
- Fixtures and factories with overrides:
  ```typescript
  export function createUserFixture(overrides?: Partial<User>): User {
    return { id: faker.string.uuid(), name: faker.person.fullName(), email: faker.internet.email(), ...overrides };
  }
  ```
  Seed faker (`faker.seed(123)`) for reproducibility.
- Property-based (fast-check): round-trip `decode(encode(x)) === x`, sorting preserves length and order, idempotent operations; keep example tests next to them.
- Timers: fake timers for time-dependent logic, restore real timers after.

## Conventions

AAA structure (arrange, act, assert), one behavior per test, name pattern "should X when Y", independent tests, mock only boundaries, no execution-order dependence, `data-testid` only as a last resort.
