# Decorator-based TypeScript ORM (TypeORM-style)

## Entities

```ts
@Entity('users')
export class User {
  @PrimaryGeneratedColumn() id: number;
  @Column({ unique: true }) email: string;        // unique already indexes
  @Column({ type: 'enum', enum: Role, default: Role.USER }) role: Role;
  @OneToMany(() => Post, (p) => p.author) posts: Post[];
  @CreateDateColumn() createdAt: Date;
  @UpdateDateColumn() updatedAt: Date;
}

@Entity('posts')
@Index(['published', 'createdAt'])
export class Post {
  @PrimaryGeneratedColumn() id: number;
  @ManyToOne(() => User, (u) => u.posts, { onDelete: 'CASCADE' }) author: User;
  @Column() authorId: number;                      // index this FK column
}
```
Keep entity decorators and migrations in agreement: types, nullability, defaults, indexes. When the entity class name and table name differ, set the table name explicitly. Wrap relation types in the library's `Relation<T>` helper to avoid circular-import errors.

## Loading

```ts
await userRepo.find({ where: { email }, relations: ['posts'] });         // eager by relation list
await userRepo.createQueryBuilder('u')
  .leftJoinAndSelect('u.posts', 'p', 'p.published = :pub', { pub: true })  // named parameters, never string concat
  .where('u.id = :id', { id }).getOne();
```
Lazy relations (`lazy: true`) are an N+1 risk: loading inside a loop issues a query per row. Load relations before the loop.

## Writes and transactions

```ts
await dataSource.transaction(async (manager) => {
  const user = await manager.save(User, { email });
  await manager.save(Post, { title: 'Welcome', authorId: user.id });
});
```
Use the `manager` passed to the callback. `repository.update(criteria, ...)` is a bulk statement: no lifecycle hooks, no entity subscribers.

## Pooling

```ts
new DataSource({ type: 'postgres', url: process.env.DATABASE_URL, extra: { max: 20, idleTimeoutMillis: 30000 } });
```
Create one `DataSource` per process; initialize it once.

## Migrations

Auto-sync (`synchronize: true`) is for local development only. Use generated-then-reviewed migrations through `safe-schema-migrations`; do not import entity classes as values inside migration bodies.
