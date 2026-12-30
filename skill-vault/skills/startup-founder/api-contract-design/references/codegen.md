# Code generation from the contract

Generated types, clients and mocks are how both sides stay on the same artifact. Hand-written copies drift.

## Rules

- Use the generator already pinned in the repo, invoked through a repo script (`npm run generate:api-types`, `make generate`, `buf generate`), with the version locked in the lockfile or tool config. Never `npm install -g` or an unpinned `npx` download.
- Generators run without network or secrets and write only to the generated-output directory. Review the generated diff before committing.
- Mark generated files as generated (header comment, `linguist-generated` in `.gitattributes`) and never edit them by hand.
- Check drift in CI: regenerate, then `git diff --exit-code -- <generated dir>` must be clean.
- Generate consumer mocks and fixtures from the same types (`satisfies` in TypeScript, schema-validated fixtures elsewhere).
- 64-bit integers and opaque IDs map to `string` (or `bigint`) in JavaScript clients, never `number`.

Typical generator families (pick what the repo already uses): OpenAPI to TypeScript types, OpenAPI Generator for multi-language SDKs (`typescript-fetch`, `python`, `go`), protoc or buf plugins for Protobuf, AsyncAPI generators for message types. GraphQL code generation is covered by `graphql-api`.

## When no generator is available

Write types by hand from the spec, following a fixed mapping, and add runtime guards so drift is caught at the boundary.

### Type mapping

| OpenAPI | TypeScript |
|---|---|
| `string` (any format: uuid, date, date-time, email, uri) | `string` (format in a JSDoc comment) |
| `integer`, `number` | `number` (`string` for int64 IDs) |
| `boolean` | `boolean` |
| `type: [string, "null"]` | `string \| null` |
| `type: object` with `properties` | `interface`; names in `required` have no `?`, others get `?` |
| `type: array`, `items: X` | `X[]` |
| `enum: [a, b]` | `"a" \| "b"` |
| `oneOf: [A, B]` | `A \| B` |
| `allOf: [Base, {...}]` | `interface X extends Base { ... }` |
| `$ref: '#/components/schemas/Product'` | `Product` (reference by name, do not inline) |
| Unknown or missing type | `unknown`, and report it |

### Naming

- Schemas keep their component name: `Product`, `OrderSummary`.
- Per operation: `{Method}{Path}Request` for parameters and body, `{Method}{Path}Response` for the success body, for example `GetUserByIdRequest`, `CreateProductResponse`. Prefer the `operationId` when present.

### Runtime type guards

One guard per main schema:

```typescript
export function isProduct(value: unknown): value is Product {
  return (
    typeof value === "object" && value !== null &&
    "id" in value && typeof (value as any).id === "string" &&
    "title" in value && typeof (value as any).title === "string" &&
    "price" in value && typeof (value as any).price === "number"
  );
}
```

- Check `typeof value === "object" && value !== null` first.
- Each required field: `"field" in value` plus a `typeof` check for primitives, `Array.isArray()` for arrays, `.includes()` against the allowed values for enums.
- Optional fields: check the type only when present.

### Shared error type

Always include the API's error shape and its guard. For RFC 9457 Problem Details:

```typescript
export interface ProblemDetails {
  type: string;
  title: string;
  status: number;
  detail?: string;
  instance?: string;
  code?: string;
  errors?: { field: string; issue: string }[];
}

export function isProblemDetails(value: unknown): value is ProblemDetails {
  return (
    typeof value === "object" && value !== null &&
    typeof (value as any).type === "string" &&
    typeof (value as any).title === "string" &&
    typeof (value as any).status === "number"
  );
}
```

### File header

```typescript
/**
 * Generated from: openapi.yaml (info.version 1.4.0)
 * Do not edit by hand; regenerate from the contract.
 */
```

Record the source spec version rather than a timestamp, so regeneration is reproducible and the drift check stays clean.

## Common errors

| Problem | Action |
|---|---|
| Spec version the generator does not support (3.0 vs 3.1) | Use a generator that supports the repo's version; do not downgrade the spec silently |
| `$ref` not found | List the missing references and stop |
| Circular reference | Keep a named type alias; do not inline |
| Unknown type | Emit `unknown` and warn |
