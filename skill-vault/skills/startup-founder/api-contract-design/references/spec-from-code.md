# Spec from code

## Choose the approach

| Approach | What it means | Best for |
|---|---|---|
| Design-first | Write the spec, then implement against it | New APIs, parallel consumer and provider work |
| Code-first | Generate the spec from routes and types | Existing APIs with no spec |
| Hybrid | Annotate code, generate the spec, review it as the contract | Evolving APIs on frameworks with good generators |

A spec generated from code records what the code does, not what was agreed. Once generated and reviewed, the spec becomes the authoritative artifact and every later change follows the contract change protocol in the SKILL.

## 1. Prefer the framework's own generator

If the framework already produces OpenAPI (for example FastAPI's `app.openapi()`, decorator-based generators for TypeScript controllers, or annotation scanners on the JVM), use it through a repo script with a pinned version, then review and enrich the output. Only hand-extract when nothing exists.

## 2. Discover routes (language independent)

| Stack | Look for |
|---|---|
| Express, Fastify, Koa | `app.get(`, `router.post(`, `router.use(`, route objects |
| FastAPI, Flask | `@app.get`, `@router.post`, `@app.route` |
| Django, DRF | `urlpatterns`, `path(`, viewsets and routers |
| Go | `http.HandleFunc`, `mux.Handle`, `r.GET(`, `e.POST(` |
| Spring | `@RestController`, `@GetMapping`, `@PostMapping`, `@RequestMapping` |
| Rails | `config/routes.rb`, `resources :` |

```bash
grep -rnE "\.(get|post|put|patch|delete)\(|@(app|router)\.(get|post|put|patch|delete)|@(Get|Post|Put|Patch|Delete)Mapping|HandleFunc" \
  --include='*.ts' --include='*.js' --include='*.py' --include='*.go' --include='*.java' --include='*.kt' src/ app/ 2>/dev/null
```

Read each handler to learn path and query parameters, body, every status it returns (including error branches) and the response shape.

## 3. Extract schemas

- Parse TypeScript interfaces, Pydantic models or dataclasses, Go structs, Java or Kotlin DTOs, serializers and validators.
- Map types: string, integer, number, boolean, array, object; formats such as `uuid`, `date-time`, `email`, `uri`.
- Required versus optional from type annotations and validation rules; nullability from optional or pointer types (`type: [string, "null"]` in 3.1).
- Enum values from constants, enums and string unions.
- Constraints: `minLength`, `maxLength`, `pattern`, `minimum`, `maximum`.
- Serialization aliases (`created_at` in code, `createdAt` on the wire): the spec describes the wire.

## 4. Build the document

- `info`: title and version from package metadata or tags; one-paragraph description of the API's purpose.
- `servers`: local development server plus a placeholder for production; use server variables instead of hardcoded hosts.
- `paths`: one entry per route, every method, path parameters marked `required: true`, query parameters for pagination, filtering and sorting.
- `components`: one schema per domain entity, shared Problem Details error schema, pagination metadata, reusable parameters and responses, security schemes. Use `$ref` instead of duplication.
- `security`: global or per operation; public operations get `security: []`.
- Every operation: `summary`, `description`, at least one success and one error response.
- Semantic `operationId`s: `listUsers`, `getUserById`, `createOrder`; tags by resource.
- Realistic examples (`"jane@example.com"`, a real-looking UUID), never placeholders like `"string"` or `0`.
- YAML unless the repo prefers JSON; `x-` extensions only for tools the repo actually uses.

## 5. Validate before proposing

- Every `$ref` resolves (run `scripts/spec_to_json.py --deref`; it fails on unresolved or non-local refs).
- Every path template variable has a matching required path parameter.
- Every request body declares a content type.
- Response schemas match what handlers actually return, including error branches; spot-check by calling the running service or reading serializer tests.
- Run the review gate from the SKILL.

## 6. Do not overwrite

If a spec file already exists, write the generated one to a new path, show the diff and ask before replacing. Differences between the old spec and the code are findings to resolve with the owners, not noise to overwrite.
