# FastAPI

Thin routes, typed request and response schemas, dependencies declared once as `Annotated` aliases, business logic and transactions in a service layer, tests through the ASGI app with dependency overrides.

## Layout

```
app/
├── main.py          # app factory, lifespan, middleware, routers
├── config.py        # pydantic-settings (see configuration.md)
├── dependencies.py  # get_db, get_current_user, Annotated aliases
├── database.py      # async engine and session factory
├── routers/         # one module per resource
├── schemas/         # Pydantic request and response models
├── models/          # ORM models
└── services/        # business logic and transactions
tests/
└── conftest.py      # client fixture with dependency overrides
```

## App factory and lifespan

```python
from contextlib import asynccontextmanager
from fastapi import FastAPI


@asynccontextmanager
async def lifespan(app: FastAPI):
    # start-up: create pools and clients here
    yield
    await engine.dispose()          # shutdown: release pooled resources


def create_app() -> FastAPI:
    app = FastAPI(title=settings.app_name, lifespan=lifespan)
    app.add_middleware(CORSMiddleware, allow_origins=settings.allowed_origins,
                       allow_methods=["GET", "POST", "PATCH", "DELETE"],
                       allow_headers=["Authorization", "Content-Type"])
    app.include_router(users.router, prefix="/users", tags=["users"])
    return app
```

- `lifespan` replaces the deprecated `on_event("startup")` hooks.
- Schema changes go through Alembic migrations; `Base.metadata.create_all` at start-up is for throwaway demos only.
- A factory makes tests build a fresh app with their own overrides.

## Schemas

Separate models per direction: `UserCreate` (input, with validators), `UserUpdate` (all optional), `UserResponse` (`model_config = {"from_attributes": True}`), list envelopes with `total` and `items`. Cross-field checks use `@model_validator(mode="after")`. Always declare `response_model` (or a return annotation) so internal fields such as password hashes can never leak.

## Dependencies

```python
from typing import Annotated, AsyncIterator
from fastapi import Depends, HTTPException, status


async def get_db() -> AsyncIterator[AsyncSession]:
    async with SessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise


async def get_current_user(token: Annotated[str, Depends(oauth2_scheme)], db: DbDep) -> User:
    ...  # decode defensively: a missing or non-numeric "sub" claim is a 401, not a 500


async def get_active_user(user: Annotated[User, Depends(get_current_user)]) -> User:
    if not user.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Inactive user")
    return user


DbDep = Annotated[AsyncSession, Depends(get_db)]
ActiveUserDep = Annotated[User, Depends(get_active_user)]
```

- Authentication failure is 401 with `WWW-Authenticate`; an authenticated user without permission is 403. Keep the two checks in separate dependencies.
- Use the JWT and password-hashing libraries the project already has; for new code prefer actively maintained ones and Argon2id or bcrypt hashing.

## Routes and services

```python
@router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(payload: UserCreate, db: DbDep) -> UserResponse:
    try:
        return await UserService(db).create(payload)
    except DuplicateUserError:
        raise HTTPException(status.HTTP_409_CONFLICT, "Email already registered")


@router.get("/", response_model=UserListResponse)
async def list_users(db: DbDep, _: ActiveUserDep,
                     skip: Annotated[int, Query(ge=0)] = 0,
                     limit: Annotated[int, Query(ge=1, le=100)] = 20) -> UserListResponse:
    items, total = await UserService(db).list(skip=skip, limit=limit)
    return UserListResponse(total=total, items=items)
```

Service rules:

- The service owns the transaction: add, `commit`, and on `IntegrityError` roll back and raise a domain error. Rely on a unique index rather than a "check then insert" pre-query, which races.
- Partial updates use `payload.model_dump(exclude_unset=True)`.
- Every offset or limit query has a deterministic `order_by` (for example the primary key), or pages skip and repeat rows.
- Bound every list endpoint (`le=100`) so a client cannot request the whole table.

## Sync versus async routes

- An `async def` route must only await async I/O. A blocking call (sync ORM session, `requests`, `time.sleep`) inside it stalls every request on that worker.
- If the code is blocking, declare the route with plain `def`: FastAPI runs it in a thread pool.

## Testing

```python
@pytest_asyncio.fixture
async def client(db_session):
    app = create_app()

    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac
```

Chain fixtures for authenticated calls (`registered_user` then `auth_token` then `auth_client`), test 401 versus 403, validation errors (422), conflicts and pagination bounds, not only success. Prefer the production database engine in integration tests (a container) when the code relies on engine-specific behaviour; in-memory SQLite misses it.

## Anti-patterns

| Anti-pattern | Fix |
|---|---|
| Business logic and commits inside the route | Service method owns the transaction |
| Returning ORM objects without `response_model` | Declare the response schema |
| Sync DB session used in `async def` | Async session, or a plain `def` route |
| `create_all` in production start-up | Alembic migrations |
| Unbounded `limit` or no `order_by` on paginated queries | `Query(le=...)` and a deterministic order |
| Settings read with `os.getenv` inside routes | Settings dependency |

## Closing chain additions

```bash
alembic check            # models and migrations agree (Alembic 1.9+)
alembic heads            # exactly one head
pytest -x -q
```
