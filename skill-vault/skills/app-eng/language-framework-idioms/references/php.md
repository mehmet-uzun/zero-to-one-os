# PHP and Laravel

Assumes PHP 8.2 or later and Laravel 10 or later; notes mark version-specific features. Read `require.php` and `laravel/framework` in `composer.json` first.

## Detect

- `composer.json` / `composer.lock`: PHP constraint, framework (`laravel/framework`, `symfony/*`), test stack (`pestphp/pest` or `phpunit/phpunit`), static analysis (`phpstan/phpstan`, `larastan/larastan`), formatter (`laravel/pint`, `friendsofphp/php-cs-fixer`).
- `artisan` means Laravel; `bootstrap/app.php` with `->withExceptions()` means the Laravel 11+ skeleton.
- `phpstan.neon` (level), `pint.json`, `phpunit.xml`.

## Idioms

- `declare(strict_types=1);` at the top of every file; typed properties, parameters and return types; union and nullable types instead of docblock-only types.
- `readonly` classes (8.2+) for DTOs and value objects; constructor property promotion; `final` by default for services and actions.
- Backed enums (`enum Status: string { case Active = 'active'; }`) for stored values, cast on the model.
- `match` instead of `switch` for value mapping (strict comparison, exhaustive with `default` or an exception).
- Named arguments for calls with several optional parameters; first-class callables (`array_map($this->transform(...), $items)`).
- Composer: commit `composer.lock` for applications, never `vendor/`; constraints with `^`; audit regularly.

## Laravel layering

Form request (authorise, validate, convert to DTO) to readonly DTO to action or service to model or repository. Controllers stay thin.

```php
final class StoreOrderRequest extends FormRequest
{
    public function authorize(): bool
    {
        return $this->user()?->can('create', Order::class) ?? false;
    }

    public function rules(): array
    {
        return [
            'customer_id' => ['required', 'integer', 'exists:customers,id'],
            'items' => ['required', 'array', 'min:1'],
            'items.*.sku' => ['required', 'string'],
            'items.*.quantity' => ['required', 'integer', 'min:1'],
        ];
    }

    public function toDto(): CreateOrderData
    {
        return new CreateOrderData(
            customerId: (int) $this->validated('customer_id'),
            items: $this->validated('items'),
        );
    }
}

final class OrdersController extends Controller
{
    public function __construct(private readonly CreateOrderAction $createOrder) {}

    public function store(StoreOrderRequest $request): JsonResponse
    {
        $order = $this->createOrder->handle($request->toDto());
        return OrderResource::make($order)->response()->setStatusCode(201);
    }
}
```

- Use `$request->validated()` (never `$request->all()`) when creating or updating models; keep `$fillable` explicit.
- Actions are single-purpose (`CreateOrderAction::handle`); services orchestrate several actions.
- Responses through API Resources with a consistent envelope and pagination meta.
- Scoped route model binding for nested resources; API versioning with route prefixes (`Route::prefix('v1')`).
- Authentication: Sanctum for first-party tokens and SPAs; Passport only when a full OAuth2 server is required.

## Eloquent

- Eager-load relations (`with(['posts', 'posts.comments'])`); turn lazy loading into an error outside production: `Model::preventLazyLoading(! app()->isProduction());` in a service provider.
- No queries inside loops; query scopes for reusable conditions; query objects for complex filters.
- `chunkById()` or `lazy()` for large datasets; `upsert()` for bulk insert-or-update.
- Multi-step writes in `DB::transaction(function (): void { ... });`.
- Casts for JSON, dates and enums; global scopes and soft deletes deliberately, never hiding rows from support queries by surprise.
- Migrations: anonymous classes, a working `down()`, foreign keys with `constrained()`, indexes on filtered columns; never edit a migration that already ran in production.

## Concurrency and jobs

- PHP requests share nothing; long or unreliable work goes to queued jobs.
- Every job sets `$tries`, `$backoff` and `$timeout`; jobs are idempotent and receive IDs, not models with stale state; `ShouldBeUnique` against duplicates; `Bus::batch()` for coordinated multi-step work.
- Listeners, mail and notifications implement `ShouldQueue` when they do I/O.
- Under long-running servers (Octane, Swoole, RoadRunner) never keep request state in static properties or singletons; it leaks between requests.

## Errors

- Domain exceptions with context; report and render them centrally (Laravel 11+: `->withExceptions(...)` in `bootstrap/app.php`; earlier: the exception handler class).
- Do not catch `\Throwable` to hide failures; validation errors come from form requests as 422 automatically.
- Do not leak exception messages or SQL to clients in production (`APP_DEBUG=false`).

## Testing

- Pest or PHPUnit as the project uses; `RefreshDatabase` (or `LazilyRefreshDatabase` for speed); model factories for data.
- Fakes for side effects: `Http::fake()`, `Queue::fake()`, `Event::fake()`, `Mail::fake()`, `Storage::fake()`.
- Test validation rules, policies (403), not-found paths and job retries, not only success.

## Anti-patterns

| Anti-pattern | Fix |
|---|---|
| Missing `strict_types` | Add it to every file |
| Validation and business logic in controllers | Form request plus action or service |
| `$request->all()` passed to `create()` | `validated()` or a DTO |
| Query inside a loop, lazy loading in views | Eager loading, `preventLazyLoading` |
| Returning models directly from APIs | API Resources |
| Jobs without timeout, tries or backoff | Set all three |
| Static state under Octane | Request-scoped services |
| Untyped arrays everywhere | DTOs and typed properties |

## Closing chain

```bash
vendor/bin/pint --test
vendor/bin/phpstan analyse                 # level from phpstan.neon; aim for 8+ on new code
php artisan test                           # or: vendor/bin/pest
php artisan route:list                     # routes registered as expected
php artisan migrate:status                 # no pending migrations on the dev database
composer validate --strict && composer audit
```
