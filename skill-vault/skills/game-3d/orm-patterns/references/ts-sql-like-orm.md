# SQL-like TypeScript ORM (Drizzle-style)

Schema is TypeScript, queries read like SQL, and the library compiles to plain SQL with no engine binary, so it suits edge and serverless runtimes.

## Types come from the schema

```ts
import type { InferSelectModel, InferInsertModel } from 'drizzle-orm';
export type User = InferSelectModel<typeof users>;
export type NewUser = InferInsertModel<typeof users>;
```
No separate hand-written type files.

## Schema and relations

```ts
export const users = pgTable('users', {
  id: uuid('id').defaultRandom().primaryKey(),
  email: text('email').notNull().unique(),
  createdAt: timestamp('created_at', { withTimezone: true }).defaultNow().notNull(),
});
export const posts = pgTable('posts', {
  id: uuid('id').defaultRandom().primaryKey(),
  authorId: uuid('author_id').references(() => users.id, { onDelete: 'cascade' }).notNull(),
  createdAt: timestamp('created_at', { withTimezone: true }).defaultNow().notNull(),
}, (t) => [index('posts_author_idx').on(t.authorId)]);   // index every FK

export const usersRelations = relations(users, ({ many }) => ({ posts: many(posts) }));
export const postsRelations = relations(posts, ({ one }) => ({
  author: one(users, { fields: [posts.authorId], references: [users.id] }),
}));
```
Use `timestamptz`-style (time zone aware) columns. Relations are required for the relational query API.

## Relational query API (no N+1)

```ts
const usersWithPosts = await db.query.users.findMany({
  with: { posts: { where: eq(posts.published, true), orderBy: [desc(posts.createdAt)], limit: 5 } },
});
```
It resolves nested data in a single statement. If `db.query.users` is undefined, pass the whole schema (tables and relations) to the client constructor: `drizzle(client, { schema })`.

## SQL-like API

```ts
await db.select({ title: posts.title, authorName: users.name })
  .from(posts).innerJoin(users, eq(posts.authorId, users.id))
  .where(eq(posts.published, true)).orderBy(desc(posts.createdAt)).limit(10);
await db.select({ authorId: posts.authorId, n: count(posts.id) }).from(posts).groupBy(posts.authorId);
const [row] = await db.insert(users).values({ email, name }).returning();
```
MySQL has no `RETURNING`: read `insertId` from the result instead.

## Transactions and batching

```ts
await db.transaction(async (tx) => {
  const [u] = await tx.insert(users).values({ email, name }).returning();
  await tx.insert(posts).values({ title: 'Welcome', authorId: u.id });
});
// independent reads in one round trip
const [allUsers, recent] = await db.batch([db.select().from(users), db.select().from(posts).limit(10)]);
```
Batch support depends on the driver.

## Prepared statements

```ts
const getUser = db.query.users.findFirst({ where: eq(users.id, sql.placeholder('id')) }).prepare('get_user_by_id');
await getUser.execute({ id });
```

## Client setup

Create the client once from a generic driver and a pooled connection string supplied by the environment (`process.env.DATABASE_URL`); in serverless runtimes use the driver's pooled or HTTP mode and never open a connection per request. Provider-specific serverless drivers are interchangeable with the generic form.

## Migrations

`generate` then `migrate` in production; `push` only in development. See `safe-schema-migrations` (`references/araclar.md`).

## Don'ts

- Do not hand-write raw SQL when the builder supports it; when you must, use the parameterized `sql` template.
- Do not forget `relations()` if you use `with`.
