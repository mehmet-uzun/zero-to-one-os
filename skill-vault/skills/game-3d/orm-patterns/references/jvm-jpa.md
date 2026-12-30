# JVM standard ORM (JPA / Hibernate)

## Entities

```java
@Entity
@Table(name = "markets", indexes = { @Index(name = "idx_markets_slug", columnList = "slug", unique = true) })
@EntityListeners(AuditingEntityListener.class)
public class MarketEntity {
  @Id @GeneratedValue(strategy = GenerationType.IDENTITY) private Long id;
  @Column(nullable = false, length = 200) private String name;
  @Column(nullable = false, unique = true, length = 120) private String slug;
  @Enumerated(EnumType.STRING) private MarketStatus status = MarketStatus.ACTIVE;   // STRING, not ORDINAL
  @CreatedDate private Instant createdAt;
  @LastModifiedDate private Instant updatedAt;
}
```
Enable auditing with `@EnableJpaAuditing` on a configuration class.

## Fetching and N+1

- Associations are lazy by default; keep them lazy. Avoid `EAGER` on collections.
- Fetch what a use case needs with `JOIN FETCH` in the query, or read via projections:

```java
@Query("select m from MarketEntity m left join fetch m.positions where m.id = :id")
Optional<MarketEntity> findWithPositions(@Param("id") Long id);

public interface MarketSummary { Long getId(); String getName(); MarketStatus getStatus(); }
Page<MarketSummary> findAllBy(Pageable pageable);          // interface projection: only these columns
```
- Do not `JOIN FETCH` multiple collections in one query (cartesian product); fetch one and batch the rest (`@BatchSize` or `hibernate.default_batch_fetch_size`).
- `@OneToMany(mappedBy=..., cascade=ALL, orphanRemoval=true)` for owned children only.

## Transactions

- `@Transactional` on service methods; `@Transactional(readOnly = true)` on read paths; keep them short; no external calls inside; choose propagation deliberately.
- Entities loaded in a transaction are managed: changing them flushes at commit. Do not keep them across transactions or return them from controllers; map to DTOs.

## Pagination and batch

- `PageRequest.of(page, size, Sort.by("createdAt").descending())`; for cursor style add `id > :lastId` with ordering.
- Batch writes: `saveAll` plus `hibernate.jdbc.batch_size`; IDENTITY ids disable JDBC insert batching, so consider a sequence for bulk inserts.
- Bulk JPQL `update`/`delete` bypass the persistence context and auditing; clear the context after.

## Pooling (HikariCP)

```
spring.datasource.hikari.maximum-pool-size=20
spring.datasource.hikari.minimum-idle=5
spring.datasource.hikari.connection-timeout=30000
spring.datasource.hikari.validation-timeout=5000
```
Size the pool from database capacity divided by instance count, not "bigger is better".

## Caching

First-level cache is per EntityManager. Second-level cache only for read-heavy entities with a defined eviction strategy.

## Schema

Never rely on Hibernate auto DDL in production: use Flyway or Liquibase migrations (`safe-schema-migrations`). Keep them additive and idempotent.

## Testing data access

- `@DataJpaTest` with a container of the real engine.
- Verify SQL efficiency from logs: `logging.level.org.hibernate.SQL=DEBUG` and `logging.level.org.hibernate.orm.jdbc.bind=TRACE` for bind parameters; count statements per use case.
