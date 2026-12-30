# Python ORMs

## SQLAlchemy-style

Open a session with a context manager so it always closes and rolls back on error:

```python
from sqlalchemy.orm import Session, joinedload, selectinload

with Session(engine) as session, session.begin():          # commits on success, rolls back on exception
    user = session.get(User, user_id)
```

Loader strategies (default `lazy='select'` is the N+1 risk):

```python
# one JOIN: good for to-one relations
user = session.query(User).options(joinedload(User.profile)).filter(User.id == 1).first()
# separate IN query: better for collections (avoids row multiplication)
users = session.query(User).options(selectinload(User.posts)).all()
```
Rule of thumb: touching a relation inside a loop means N+1; load before the loop.

Transaction with a generated id:
```python
with Session(engine) as session:
    try:
        user = User(email=email); session.add(user)
        session.flush()                                    # assigns user.id without committing
        session.add(Post(title='Welcome', author_id=user.id))
        session.commit()
    except Exception:
        session.rollback(); raise
```

Bulk `query(...).update(...)` and `.delete()` bypass `onupdate` and ORM events and return a row count; set timestamps explicitly and always pass a filter.

Pool: `create_engine(url, pool_size=10, max_overflow=5, pool_timeout=30, pool_recycle=240, pool_pre_ping=True)`; keep `pool_recycle` below the server's idle timeout.

Raw SQL: `session.execute(text('SELECT * FROM users WHERE id = :id'), {'id': id})`.

Migrations: Alembic, see `safe-schema-migrations`.

## Django ORM

```python
Author.objects.select_related('profile')           # to-one: JOIN
Author.objects.prefetch_related('posts')           # to-many: second query with IN
Post.objects.filter(published=True).only('id', 'title')
Post.objects.filter(author=a).update(published=True, updated_at=timezone.now())  # update() skips save() and auto_now
```
- Wrap multi-step writes in `transaction.atomic()`; no network calls inside.
- `bulk_create`/`bulk_update` skip `save()` and signals; give `batch_size`.
- Count queries in tests with `assertNumQueries`.
- Backfills in migrations: `RunPython` with historical models, batched, see `safe-schema-migrations`.

## Session and test hygiene

- One session per unit of work (request or job), never a module-level global session.
- Test queries against the real engine for locking and JSON behavior; use an in-memory engine only for mapping logic.
