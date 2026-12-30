# NestJS

Read [typescript-node.md](typescript-node.md) first; this file adds the framework layer. If the problem turns out to be pure TypeScript typing, database tuning or Node runtime behaviour, switch to the matching method and stop here.

## Detect

```bash
test -f nest-cli.json && echo "Nest CLI project"
grep -E '"@nestjs/(core|typeorm|mongoose|passport|jwt|config)"|"@prisma/client"' package.json
find src -name "*.module.ts" | head
```

Note the Nest major version, the ORM (TypeORM, Mongoose, Prisma) and the auth setup before changing anything; match the existing module patterns and naming.

## Structure

```
src/
├── main.ts
├── app.module.ts
├── common/          # cross-cutting filters, guards, interceptors, pipes, decorators
├── config/          # configuration factory and env validation
└── modules/
    └── users/
        ├── users.module.ts
        ├── users.controller.ts
        ├── users.service.ts
        ├── dto/
        └── entities/
```

- Domain code lives in feature modules; DTOs stay next to the module that owns them.
- Export only the providers other modules need, and export the **service**, not the module itself (`exports: [UsersService]`).

## Bootstrap

```typescript
const app = await NestFactory.create(AppModule, { bufferLogs: true });
app.useGlobalPipes(new ValidationPipe({
  whitelist: true,              // strip properties without decorators
  forbidNonWhitelisted: true,   // reject them instead of silently stripping
  transform: true,
}));
app.useGlobalInterceptors(new ClassSerializerInterceptor(app.get(Reflector)));
app.useGlobalFilters(new HttpExceptionFilter());
app.enableShutdownHooks();
```

- One global validation pipe instead of per-route configuration.
- `transformOptions.enableImplicitConversion` converts query strings by declared type, and the string `"false"` becomes `true` for a boolean. Prefer an explicit `@Transform` for booleans.

## Request lifecycle

Middleware, then guards, then interceptors (before), then pipes, then the handler, then interceptors (after), then exception filters on error. Put each concern in the matching layer: authentication and coarse role checks in guards, logging and response mapping in interceptors, validation and transformation in pipes, error shape in filters. Resource-specific authorisation (is this user the owner?) belongs in the service.

## Controllers, services, DTOs

- Controllers parse HTTP input (with `ParseUUIDPipe` and friends), call one service method, and return a response DTO; never return ORM entities with hidden fields.
- Services hold business logic and own transactions; controllers never coordinate multi-step writes.
- Every request DTO uses `class-validator` decorators; responses go through dedicated DTOs or `@Exclude` serialisation.
- One exception filter gives one error envelope; throw framework `HttpException` subclasses for expected client errors and let unexpected ones reach the filter, which logs them.
- Combine repeated decorators with `applyDecorators` (for example an `Auth(...roles)` decorator wrapping `UseGuards` and `Roles`).
- Injection tokens are symbols or classes, not bare strings.

## Configuration

`ConfigModule.forRoot({ isGlobal: true, load: [configuration], validate })` validates the environment at boot; access it through a typed config service. Modules that need configuration (`JwtModule.registerAsync`, database modules) use `useFactory` with `inject: [ConfigService]` so they load after the configuration.

## Dependency-injection error catalogue

| Symptom | Likely cause | Fix |
|---|---|---|
| `Nest can't resolve dependencies of X (?, ...)` | The `?` position names the missing provider: not in `providers`, not exported by its module, module not imported, or class lacks `@Injectable()` | Add the provider, export it, import the module, or decorate the class; check barrel-file import order |
| `Circular dependency detected` | Two modules or providers import each other | Extract the shared logic into a third module; `forwardRef()` on both sides only as a last resort, it hides a design problem |
| `Unknown authentication strategy "jwt"` | Strategy imported from the wrong package or not listed as a provider | Import `Strategy` from `passport-jwt`, register the strategy class in the module |
| `secretOrPrivateKey must have a value` | JWT module configured before configuration is loaded, or variable missing | `registerAsync` with `ConfigService`; set the variable |
| `Nest can't resolve dependencies of the ...Repository` in tests | Repository token not provided | Provide `getRepositoryToken(Entity)` with a mock |
| Module listed in its own `exports` | Exporting the module instead of the service | Export the service |
| TypeORM "Unable to connect to the database" on a reachable database | Entity mapping error reported as a connection error | Check entity decorators (`@Column()` usage) and registration in `forFeature` |
| Database outage crashes the whole app at boot | No retry or health handling | `retryAttempts` / `retryDelay`, health checks, fail readiness instead of crashing where appropriate |
| Memory grows in production | Listeners or intervals never removed | Clean up in `onModuleDestroy`, close connections |

## Testing

```typescript
const moduleRef = await Test.createTestingModule({
  providers: [UsersService, { provide: UsersRepository, useValue: repoMock }],
}).compile();
```

- Unit tests: one provider with mocked dependencies.
- End-to-end tests: build the app with the **same** global pipes, filters and interceptors as `main.ts` (extract a `configureApp(app)` function used by both), then exercise guards, validation and error shapes over HTTP with supertest.
- Order of verification: type check, unit tests, integration tests, end-to-end tests. Use one-shot commands only; do not start watch or serve processes.

## Closing chain

```bash
npx tsc --noEmit -p tsconfig.json     # or: npm run build
npm run lint
npm test -- --watch=false
npm run test:e2e                      # when present
```
