# C# and .NET

Assumes .NET 8 or later with nullable reference types enabled. Copyable service and repository templates: `assets/dotnet/ProductService.cs`, `assets/dotnet/ProductRepository.cs` (rename the namespace and entity before use).

## Detect

- `*.sln`, `*.csproj` (`TargetFramework`, `Nullable`, `TreatWarningsAsErrors`), `Directory.Build.props`, `global.json` (SDK pin), `.editorconfig` (analyzer severities).
- Packages: EF Core, Dapper, FluentValidation, MediatR, Polly / `Microsoft.Extensions.Http.Resilience`; tests: xUnit, NUnit or MSTest with Moq or NSubstitute.
- API style: controllers or minimal APIs (`app.MapGet`) in `Program.cs`.

## Idioms

- `<Nullable>enable</Nullable>`; fix warnings instead of sprinkling `!`.
- Records for DTOs and immutable data; `init` / `required` members; guard clauses at the top (`ArgumentNullException.ThrowIfNull(request)`), then the unindented happy path.
- Clean architecture when the solution is large: `Domain` (no dependencies), `Application` (use cases, DTOs, validators), `Infrastructure` (EF Core, Dapper, caches, HTTP clients), `Api` (endpoints, middleware). Small services can stay in one project.
- **Dependency injection lifetimes:** scoped per request (services, `DbContext`), singleton for thread-safe shared objects (caches, connection multiplexers), transient for light stateless helpers. Never inject a scoped service into a singleton (captive dependency).
- Keyed services (.NET 8) choose between implementations by key:

  ```csharp
  services.AddKeyedScoped<IPaymentProcessor, CardProcessor>("card");
  services.AddKeyedScoped<IPaymentProcessor, InvoiceProcessor>("invoice");

  public sealed class CheckoutService([FromKeyedServices("card")] IPaymentProcessor processor) { ... }
  ```

- **Options pattern** for configuration, validated at start-up:

  ```csharp
  services.AddOptions<CatalogOptions>()
      .Bind(configuration.GetSection(CatalogOptions.SectionName))
      .ValidateDataAnnotations()
      .ValidateOnStart();
  ```

  | Interface | Lifetime | Re-reads configuration |
  |---|---|---|
  | `IOptions<T>` | Singleton | No, read once |
  | `IOptionsSnapshot<T>` | Scoped | Per request |
  | `IOptionsMonitor<T>` | Singleton | On change, with `OnChange` |

- HTTP clients through `IHttpClientFactory` or typed clients with timeouts and resilience handlers; never `new HttpClient()` per call.
- Minimal APIs: group routes and return `TypedResults`. A lambda that returns two different result types needs an explicit `Results<...>` return type or it will not compile:

  ```csharp
  var orders = app.MapGroup("/api/orders").RequireAuthorization().WithTags("Orders");

  orders.MapGet("/{id:guid}", async Task<Results<Ok<OrderDto>, NotFound>> (
      Guid id, IOrderRepository repo, CancellationToken ct) =>
  {
      var order = await repo.FindByIdAsync(id, ct);
      return order is not null ? TypedResults.Ok(order) : TypedResults.NotFound();
  });
  ```

## Concurrency (async)

- Async all the way down; every async method takes and forwards a `CancellationToken`.
- Never block on async (`.Result`, `.Wait()`, `.GetAwaiter().GetResult()`) in request code: deadlocks and thread-pool starvation.
- No `async void` except event handlers; exceptions from it are lost.
- Independent calls: start both, then `await Task.WhenAll(a, b)`.
- `ConfigureAwait(false)` in library code; not needed in ASP.NET Core application code.
- `ValueTask` for hot paths that usually complete synchronously (cached results); await it exactly once.
- No `Task.Run` around code that is already asynchronous I/O.

## Errors

- Expected business failures (validation, insufficient stock, not found) return a `Result<T>` with an error code; exceptions are for the exceptional.
- One global handler: `builder.Services.AddProblemDetails()` plus an `IExceptionHandler` (.NET 8) that logs and returns problem details without internals.
- When catching broadly in a service, let cancellation through: `catch (Exception ex) when (ex is not OperationCanceledException)`.
- Structured logging with message templates (`_logger.LogWarning("Product not found: {ProductId}", id)`), never string interpolation in log calls.

## Data access

**EF Core**

- `AsNoTracking()` for read-only queries; project to DTOs with `Select` to avoid over-fetching; `Include` (or split queries) to avoid N+1.
- Configuration classes (`IEntityTypeConfiguration<T>`) applied with `ApplyConfigurationsFromAssembly`; `HasPrecision(18, 2)` for money; unique indexes for natural keys; global query filters for soft delete.
- The `DbContext` is the unit of work: one `SaveChangesAsync` per business operation; explicit transactions only for multi-step operations that span several saves.
- Rely on unique indexes for duplicates and translate the violation into a domain error; a "check then insert" pre-query races.

**Dapper**

- Always `CommandDefinition` with parameters and the `CancellationToken`; build dynamic `WHERE` clauses only from fixed fragments plus parameters, never from user text.
- `QueryMultipleAsync` for count plus page in one round trip; multi-mapping with `splitOn` for joins.
- Prefer Dapper for read-heavy hot paths, EF Core for rich domain models with change tracking.

## Testing

- xUnit with Arrange-Act-Assert and a `_sut` field; mock interfaces with Moq or NSubstitute; one behaviour per test (`CreateOrderAsync_WithInsufficientStock_ReturnsFailure`).
- API integration tests with `WebApplicationFactory<Program>`; a real database in a container for anything relying on SQL behaviour.
- Test cancellation and validation paths, not only success.

## Anti-patterns

| Anti-pattern | Fix |
|---|---|
| `async void` | Return `Task` (event handlers excepted) |
| `.Result` / `.Wait()` | `await` |
| `catch (Exception) { }` | Handle, or rethrow with context |
| `new HttpClient()` per call | `IHttpClientFactory` |
| `new Service()` inside a constructor | Constructor injection |
| Scoped service injected into a singleton | Fix lifetimes, or create a scope explicitly |
| EF entities exposed by the API | DTOs |
| Missing `AsNoTracking()` on read paths | Add it |
| Ignored `CancellationToken` | Accept and forward it |
| Mutable `static` state, `public` fields, `dynamic` in business logic | DI scoping, properties, explicit types |
| String concatenation in loops | `StringBuilder` or interpolated string handlers |
| SQL built by interpolating user input | Parameters |

## Closing chain

```bash
dotnet format --verify-no-changes
dotnet build -warnaserror            # or rely on TreatWarningsAsErrors in the project
dotnet test --no-build
dotnet ef migrations has-pending-model-changes   # EF Core 8+, when EF migrations exist
dotnet list package --vulnerable
```
