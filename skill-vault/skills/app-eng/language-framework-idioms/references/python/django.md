# Django and Django REST Framework

Use the framework's conventions; optimise every queryset that feeds a template or serializer; keep views thin and put multi-model operations in service functions; treat migrations as reviewed code.

## Layout and split settings

```
config/
├── settings/
│   ├── base.py         # shared; secrets from the environment, DEBUG = False
│   ├── development.py  # from .base import *; DEBUG = True, local database, debug toolbar
│   └── production.py   # from .base import *; security settings below
├── urls.py
└── asgi.py / wsgi.py
apps/
└── orders/
    ├── models.py
    ├── querysets.py    # optional, when the model file grows
    ├── services.py     # multi-step business operations
    ├── serializers.py
    ├── views.py
    └── tests/
manage.py
```

Production settings at minimum:

```python
DEBUG = False
ALLOWED_HOSTS = env.list("ALLOWED_HOSTS")
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
```

Select the module with `DJANGO_SETTINGS_MODULE`. Set `AUTH_USER_MODEL` to a custom user model (subclass `AbstractUser`) before the first migration; changing it later is painful.

## Models and querysets

- Chainable custom `QuerySet` exposed as the manager:

  ```python
  class ProductQuerySet(models.QuerySet):
      def active(self):
          return self.filter(is_active=True)

      def with_category(self):
          return self.select_related("category")

      def in_stock(self):
          return self.filter(stock__gt=0)


  class Product(models.Model):
      ...
      objects = ProductQuerySet.as_manager()

  # Product.objects.active().with_category().in_stock()
  ```

- `select_related` for foreign keys and one-to-one (JOIN); `prefetch_related` for many-to-many and reverse relations; `.only()` / `.defer()` for wide models.
- Database-side updates with `F()` (`update(stock=F("stock") - 1)`) to avoid read-modify-write races; `Q()` for complex conditions.
- `bulk_create`, `bulk_update` and queryset `update()` for many rows; `.explain()` during development to check index use.
- Business logic that touches one model can live on the model; anything that coordinates several models, sends notifications or calls external services goes to `services.py`.
- Signals only for genuinely decoupled side effects; hidden signal chains are hard to debug.

## Django REST Framework

- `ModelSerializer` with an explicit `fields` list, never `"__all__"`.
- Object-level permissions in `permissions.py` (`has_object_permission`); filtering through `django-filter` `FilterSet` with explicit fields.
- `CursorPagination` as the default for large or append-heavy datasets; offset pagination degrades and shifts under writes.
- Custom endpoints with `@action(detail=True)`.

## Async

- Django 4.1+ has async queryset methods (`aget`, `acreate`, `afirst`, `acount`, `async for` over a queryset). Use them in `async def` views.
- Transactions (`transaction.atomic`) do not work in async context yet: put the transactional block in a sync function and call it with `sync_to_async`.
- Async views need an ASGI server (uvicorn, daphne); under WSGI they run, but without the concurrency benefit.
- Outbound HTTP from async views uses `httpx.AsyncClient`.

## Security

- CSRF protection stays on; `@csrf_exempt` only for webhook endpoints that verify a signature.
- `python manage.py check --deploy` with production settings before release.

## Testing

- `pytest-django` with `@pytest.mark.django_db`; `factory_boy` factories, one per model; DRF `APIClient` with `force_authenticate(user)`.
- Assert query counts on hot endpoints (`django_assert_num_queries`) to catch N+1 regressions.
- Test permissions, validation errors and edge cases.

## Anti-patterns

| Anti-pattern | Fix |
|---|---|
| Queryset used in a loop that touches relations | `select_related` / `prefetch_related` |
| `fields = "__all__"` | Explicit field list |
| Fat views with business logic | Service functions, model methods |
| Editing an applied migration | New migration |
| Built-in user model kept, swapped later | Custom user model from day one |
| Offset pagination on a huge table | Cursor pagination |
| `transaction.atomic` inside an async view | Sync function via `sync_to_async` |

## Closing chain additions

```bash
python manage.py makemigrations --check --dry-run      # no missing migrations
! python manage.py showmigrations | grep -F '[ ]'      # prints and fails on unapplied migrations
DJANGO_SETTINGS_MODULE=config.settings.production python manage.py check --deploy
pytest --tb=short
```
