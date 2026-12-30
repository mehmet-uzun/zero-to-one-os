# Schema-file TypeScript ORM (Prisma-style)

Check the version first (`npx prisma --version`). Differences that matter:
- Relation loading by JOIN (`relationJoins`) exists in newer versions and can multiply rows on large one-to-many relations; benchmark `include` against separate-query loading.
- Newer installs may need a driver adapter in the client constructor, may name the package differently, and may keep the datasource URL in a config file instead of the schema. Let the compiler tell you which form your install needs.
- CLI migration commands are stable across versions.

## ID strategy

| Strategy | Use when | Avoid when |
|---|---|---|
| `@default(cuid())` | Default: URL-safe, roughly sortable, no collisions | Sequential IDs required by external systems |
| `@default(uuid())` | Interoperability with non-ORM systems | High-write tables (random UUIDs fragment B-tree indexes; prefer time-ordered IDs) |
| `@default(autoincrement())` | Internal join tables, audit logs | Public IDs (exposes record count) |

## Schema defaults

```prisma
model User {
  id        String    @id @default(cuid())
  email     String    @unique          // unique already indexes: no @@index needed
  name      String
  role      Role      @default(USER)
  posts     Post[]
  createdAt DateTime  @default(now())
  updatedAt DateTime  @updatedAt
  deletedAt DateTime?

  @@index([createdAt])
  @@index([deletedAt, createdAt])      // soft-delete + sort queries
}
```

- `@@index` every foreign key and every column used in `WHERE`/`ORDER BY`.
- Declare `deletedAt` up front when soft delete is foreseeable: adding it later is a migration on a live table.
- `@updatedAt` is set only by `update` and `upsert`, not by bulk writes.
- Use explicit relation names and explicit `onDelete`; use explicit join tables for many-to-many with extra data.
- Diagnose with `npx prisma validate`, `npx prisma format`.

## include vs select

| | include | select |
|---|---|---|
| Returns | all scalars plus listed relations | only listed fields |
| Use when | most fields plus a relation | hot paths, wide tables |

```ts
const user = await prisma.user.findUnique({
  where: { id },
  include: { posts: { select: { id: true, title: true } } },
});
const slim = await prisma.user.findUnique({ where: { id }, select: { id: true, email: true, name: true } });
```

Map entities to DTOs before returning from an API:
```ts
const user = await prisma.user.findUniqueOrThrow({ where: { id } });
return { id: user.id, name: user.name, email: user.email };   // not the whole entity (leaks hash, deletedAt)
```

## N+1

```ts
// bad: one query per user
for (const u of await prisma.user.findMany()) await prisma.post.findMany({ where: { authorId: u.id } });
// good
const users = await prisma.user.findMany({ include: { posts: true } });
// better: only what is needed
await prisma.user.findMany({ select: { id: true, email: true, posts: { select: { id: true, title: true } } } });
```
Complex aggregations: a parameterized raw query (`$queryRaw` tagged template), not string concatenation.

## Transactions

```ts
// array form: batched, independent operations
const [user, post] = await prisma.$transaction([
  prisma.user.update({ where: { id }, data: { name } }),
  prisma.post.create({ data: { title, authorId: id } }),
]);

// interactive form: later steps depend on earlier ones; use tx only
const post = await prisma.$transaction(async (tx) => {
  const user = await tx.user.findUniqueOrThrow({ where: { id } });
  if (user.role !== 'ADMIN') throw new Error('Forbidden');
  return tx.post.create({ data: { title, authorId: user.id } });
}, { maxWait: 5000, timeout: 10000 });   // default interactive timeout is 5 s
```
External calls (email, HTTP) go outside. Transaction conflict code `P2034`: retry. Optimistic concurrency: `update({ where: { id, version }, data: { version: { increment: 1 } } })`.

## Client singleton

```ts
// lib/prisma.ts
import { PrismaClient } from '@prisma/client';          // or the generated client path
const globalForPrisma = globalThis as unknown as { prisma?: PrismaClient };

function createClient() {
  // If your install requires an adapter: new PrismaClient({ adapter: new PrismaPg({ connectionString: process.env.DATABASE_URL! }) })
  return new PrismaClient({ log: process.env.NODE_ENV === 'development' ? ['query', 'error'] : ['error'] });
}
export const prisma = globalForPrisma.prisma ?? createClient();
if (process.env.NODE_ENV !== 'production') globalForPrisma.prisma = prisma;
process.on('beforeExit', async () => { await prisma.$disconnect(); });
```
Query timing during debugging: `new PrismaClient({ log: [{ emit: 'event', level: 'query' }] })` then `prisma.$on('query', e => console.log(e.query, e.duration))`.

## Pagination (cursor)

```ts
async function getPosts(cursor?: string, limit = 20) {
  const items = await prisma.post.findMany({
    where: { published: true },
    orderBy: [{ createdAt: 'desc' }, { id: 'desc' }],   // unique tiebreaker
    take: limit + 1,
    ...(cursor && { cursor: { id: cursor }, skip: 1 }),
  });
  const hasNextPage = items.length > limit;
  if (hasNextPage) items.pop();
  return { items, nextCursor: hasNextPage ? items[items.length - 1].id : null };
}
```

## Soft delete

```ts
await prisma.user.findMany({ where: { deletedAt: null } });                  // filter explicitly
await prisma.user.update({ where: { id }, data: { deletedAt: new Date() } }); // delete
await prisma.user.update({ where: { id }, data: { deletedAt: null } });       // restore
// unique lookup cannot take { id, deletedAt: null }; use:
await prisma.user.findFirstOrThrow({ where: { id, deletedAt: null } });
```
`findUniqueOrThrow` returns soft-deleted rows because they still exist.

## Errors

```ts
import { Prisma } from '@prisma/client';
try { await prisma.user.create({ data: { email } }); }
catch (e) {
  if (e instanceof Prisma.PrismaClientKnownRequestError) {
    if (e.code === 'P2002') throw new ConflictError('Email already exists');
    if (e.code === 'P2025') throw new NotFoundError('Record not found');
    if (e.code === 'P2003') throw new BadRequestError('Referenced record does not exist');
  }
  throw e;
}
```
Catch at the service boundary; never expose raw messages.

## Serverless and pooling

Put parameters in the URL:
```bash
DATABASE_URL="postgresql://user:pass@host/db?connection_limit=1&pool_timeout=20"
DATABASE_URL="postgresql://user:pass@host/db?pgbouncer=true&connection_limit=1"   # with an external pooler
```
(Use placeholders; keep real credentials in the environment or a secret manager.) One connection per instance plus an external pooler for Vercel/Lambda-style runtimes. Diagnose: `SELECT count(*) FROM pg_stat_activity WHERE datname = current_database();`

## Bulk traps

```ts
// updateMany/deleteMany return { count }, not rows
const ids = (await prisma.user.findMany({ where: { role: 'GUEST' }, select: { id: true } })).map(u => u.id);
await prisma.user.updateMany({ where: { id: { in: ids } }, data: { role: 'USER' } });
const updated = await prisma.user.findMany({ where: { id: { in: ids } } });

// @updatedAt does not fire on updateMany
await prisma.post.updateMany({ where: { authorId }, data: { published: true, updatedAt: new Date() } });

// deleteMany() without where deletes everything
await prisma.post.deleteMany({ where: { authorId: userId } });
```

## Implicit many-to-many

Implicit join tables hide the table and cannot carry extra columns; use an explicit join model for anything beyond a plain link.

## Migrations

See the `safe-schema-migrations` skill and its `references/araclar.md`: development migrate command can reset a database on drift; use the deploy command in CI; never edit an applied migration (checksum mismatch).

## Review checklist

- Every model has an id; relations use explicit `fields`/`references` and `onDelete`
- Indexes for FKs and filtered/sorted columns; composite order matches queries
- No relation access in loops; `select` on hot paths; pagination on list queries
- Errors translated at the service boundary; connection pool sized for the runtime
