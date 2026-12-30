# JVM DSL / DAO ORM (Exposed-style)

Two styles that can coexist: DSL for SQL-like expressions, DAO for entity lifecycle. Use DSL for simple and reporting queries, DAO when you want entities with relations. All access runs inside a transaction block; in coroutine code use the suspending transaction variant so the block is coroutine-safe.

## Tables and DSL

```kotlin
object UsersTable : UUIDTable("users") {
    val name = varchar("name", 100)
    val email = varchar("email", 255).uniqueIndex()
    val createdAt = timestampWithTimeZone("created_at").defaultExpression(CurrentTimestampWithTimeZone)
}
object UserRolesTable : Table("user_roles") {          // composite key
    val userId = uuid("user_id").references(UsersTable.id, onDelete = ReferenceOption.CASCADE)
    val roleId = uuid("role_id").references(RolesTable.id, onDelete = ReferenceOption.CASCADE)
    override val primaryKey = PrimaryKey(userId, roleId)
}

suspend fun findUserById(id: UUID): UserRow? = newSuspendedTransaction {
    UsersTable.selectAll().where { UsersTable.id eq id }.map { it.toUser() }.singleOrNull()
}
```
Joins: `(OrdersTable innerJoin UsersTable).selectAll().where { ... }`. Aggregation: `.select(role, id.count()).groupBy(role)`. Subqueries: `inSubQuery`. Batch insert: `batchInsert(items) { ... }`. Upsert: `upsert(UsersTable.email) { ... }`.

Set `updated_at` explicitly in DSL `update` statements; DSL updates do not run entity hooks.

## DAO

```kotlin
class UserEntity(id: EntityID<UUID>) : UUIDEntity(id) {
    companion object : UUIDEntityClass<UserEntity>(UsersTable)
    var name by UsersTable.name
    var email by UsersTable.email
    val orders by OrderEntity referrersOn OrdersTable.userId     // lazy: access inside a loop is N+1
}
```
Preload relations (the `with(...)` / eager-load helper) before iterating. Map entities to models inside the transaction; entities must not escape it.

## Transactions

```kotlin
newSuspendedTransaction(db = database, transactionIsolation = Connection.TRANSACTION_SERIALIZABLE) { /* critical section */ }
```
Default to read committed; use stricter levels only where needed, and retry on serialization failure. Nested blocks join the outer transaction unless you ask for savepoint behavior explicitly.

## LIKE patterns from user input: escape wildcards

```kotlin
private fun escapeLikePattern(input: String) =
    input.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")

val sanitized = escapeLikePattern(query.lowercase())
UsersTable.selectAll().where { UsersTable.name.lowerCase() like "%${sanitized}%" }
```
The ORM parameterizes the value; only the wildcard characters inside it still need escaping (and the LIKE needs the matching escape character, which is the default backslash in most engines).

## JSON columns

Define a custom column type that serializes to and from the database's JSON type (for PostgreSQL JSONB via a `PGobject`), with a serializer you control. Keep foreign keys, ownership and lifecycle fields relational; index frequently filtered JSON paths through a generated or expression index.

## Pooling and migrations

HikariCP: set `maximumPoolSize`, `isAutoCommit = false`, an explicit isolation level; validate the config. Run schema changes through Flyway at startup or in CI (`safe-schema-migrations`), not `SchemaUtils.create` in production.

## Repository interface and tests

Wrap queries behind an interface (`findById`, `findAll(page, limit)`, `search`, `create`, `update`, `delete`) so business logic does not depend on the ORM. Tests: an in-memory database in the target engine's compatibility mode is acceptable for mapping and pagination; use a real-engine container for locking and JSON. Clear tables between tests.
