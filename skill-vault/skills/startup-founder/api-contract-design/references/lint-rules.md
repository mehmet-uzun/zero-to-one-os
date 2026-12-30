# Lint rules for API contracts

`scripts/api_linter.py` covers structure, naming, methods, status codes and documentation gaps. When the repo already runs a spec linter, encode the house rules there instead of adding a second tool; when it runs none, these rules are worth adding with a pinned version (devDependency plus `npx --no-install`, never a global install).

## Rules worth enforcing

| Rule | Severity | Why |
|---|---|---|
| Every operation has an `operationId`, unique across the spec | error | Stable names for generated clients |
| `operationId` is semantic (`listUsers`, `getUserById`) | warn | Readable SDKs |
| Every operation declares `security`, or `security: []` when public | error | No accidentally public endpoint |
| Security requirements reference defined schemes | error | Broken auth docs |
| Every operation has a 2xx response and at least one 4xx | error / warn | Consumers need the failure contract |
| 4xx and 5xx bodies use `application/problem+json` | warn | One error format |
| Operation `summary` present, `description` present | warn | Documentation |
| `info.description` present | error | Discoverability |
| Path parameters declared and `required: true` | error | Spec validity |
| Path and query parameter casing matches the repo convention | warn | Consistency |
| Schema property casing matches the repo convention | warn | Consistency |
| Request and response media types limited to the allowed set | error | No stray formats |
| Examples validate against their schemas | error | Mocks and docs stay true |
| No `nullable` keyword in a 3.1 spec | error | 3.0 leftover |
| No non-local `$ref` outside allowlisted paths | error | Tooling safety |
| No `X-RateLimit-*` headers when the API uses `RateLimit` | warn | One standard |

## Spectral ruleset example

Adapt casing to the repo convention before use.

```yaml
# .spectral.yaml
extends: ["spectral:oas"]

rules:
  operation-operationId: error
  operation-operationId-unique: error
  operation-operationId-valid-in-url: error
  operation-description: warn
  info-description: error
  operation-success-response: error
  oas3-operation-security-defined: error

  path-params-camel-case:
    description: Path parameters use camelCase (match the repo convention)
    severity: warn
    given: "$..parameters[?(@.in == 'path')].name"
    then:
      function: casing
      functionOptions:
        type: camel

  schema-properties-camel-case:
    description: Schema properties use camelCase (match the repo convention)
    severity: warn
    given: "$.components.schemas[*].properties[*]~"
    then:
      function: casing
      functionOptions:
        type: camel

  no-nullable-in-31:
    description: Use type arrays with "null" instead of nullable in OpenAPI 3.1
    severity: error
    given: "$..nullable"
    then:
      function: falsy
```

```bash
npx --no-install spectral lint openapi.yaml
```

## Redocly config example

```yaml
# redocly.yaml
extends:
  - recommended

rules:
  no-invalid-media-type-examples: error
  no-invalid-schema-examples: error
  operation-4xx-response: warn
  request-mime-type:
    severity: error
    allowedValues:
      - application/json
  response-mime-type:
    severity: error
    allowedValues:
      - application/json
      - application/problem+json
```

```bash
npx --no-install redocly lint openapi.yaml
npx --no-install redocly bundle openapi.yaml --ext json -o openapi.bundled.json   # single file for the review scripts
```

## Test every custom rule

A rule that never fires is worse than none. For each custom rule, lint a small fixture that violates it and confirm the finding appears, then lint the real spec. Rule names and JSONPath support differ between linter versions; check against the pinned version's documentation.
