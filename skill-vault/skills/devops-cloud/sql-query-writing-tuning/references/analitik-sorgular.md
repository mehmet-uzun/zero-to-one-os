# Query patterns and analytics

PostgreSQL syntax; MySQL 8.0+ and SQLite 3.25+ support CTEs and window functions, differences noted inline.

## Joins
```sql
-- INNER: matching rows
SELECT u.name, o.id AS order_id, o.total
FROM users u JOIN orders o ON o.user_id = u.id WHERE o.status = 'paid';

-- LEFT: keep all left rows (users with zero orders included)
SELECT u.name, COUNT(o.id) AS order_count
FROM users u LEFT JOIN orders o ON o.user_id = u.id GROUP BY u.id, u.name;

-- Self join
SELECT e.name, m.name AS manager FROM employees e JOIN employees m ON e.manager_id = m.id
WHERE e.salary > m.salary;

-- LATERAL: top 3 orders per user (MySQL 8.0.14+ supports LATERAL; otherwise ROW_NUMBER())
SELECT u.name, t.*
FROM users u
CROSS JOIN LATERAL (
  SELECT id, total FROM orders WHERE user_id = u.id ORDER BY total DESC LIMIT 3
) t;
```
CROSS JOIN only on purpose; an accidental cartesian product is a performance killer.

## CTEs
```sql
WITH monthly AS (
  SELECT date_trunc('month', created_at) AS month, SUM(total) AS revenue
  FROM orders WHERE status = 'paid' GROUP BY 1
)
SELECT month, revenue,
       revenue - LAG(revenue) OVER (ORDER BY month) AS change
FROM monthly ORDER BY month;

-- Recursive: organization tree
WITH RECURSIVE org AS (
  SELECT id, name, manager_id, 0 AS depth FROM employees WHERE manager_id IS NULL
  UNION ALL
  SELECT e.id, e.name, e.manager_id, org.depth + 1
  FROM employees e JOIN org ON e.manager_id = org.id
)
SELECT * FROM org ORDER BY depth, name;
```
PostgreSQL 12+ inlines simple non-recursive CTEs; use `MATERIALIZED` or `NOT MATERIALIZED` to force a choice. Guard recursive CTEs against cycles (depth limit or a visited-path column).

## Window functions
```sql
SELECT name, salary,
  ROW_NUMBER() OVER w AS rn,            -- unique
  RANK() OVER w AS rnk,                 -- 1,2,2,4
  DENSE_RANK() OVER w AS dense_rnk,     -- 1,2,2,3
  NTILE(4) OVER w AS quartile
FROM employees WINDOW w AS (ORDER BY salary DESC);

SELECT date, amount,
  SUM(amount) OVER (ORDER BY date) AS running_total,
  AVG(amount) OVER (ORDER BY date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW) AS moving_avg_7d,
  LAG(amount) OVER (ORDER BY date) AS prev_day
FROM daily_revenue;
```
`LAST_VALUE` needs an explicit frame (`ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING`) or it returns the current row.

## Subqueries
```sql
SELECT u.* FROM users u WHERE EXISTS     (SELECT 1 FROM orders o WHERE o.user_id = u.id);
SELECT u.* FROM users u WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.user_id = u.id);  -- NULL-safe, unlike NOT IN
SELECT name, salary - (SELECT AVG(salary) FROM employees) AS diff FROM employees;          -- scalar
```

## Aggregation
```sql
SELECT department_id, COUNT(*) AS headcount, AVG(salary)
FROM employees GROUP BY department_id HAVING COUNT(*) > 10;      -- filter rows in WHERE first, groups in HAVING

SELECT region, product_category, SUM(revenue) FROM sales
GROUP BY GROUPING SETS ((region, product_category), (region), ());  -- also ROLLUP, CUBE

SELECT COUNT(*) AS total,
       COUNT(*) FILTER (WHERE status = 'paid') AS paid,             -- MySQL: SUM(CASE WHEN ... THEN 1 ELSE 0 END)
       SUM(total) FILTER (WHERE status = 'paid') AS paid_revenue
FROM orders;
```

## JSON
```sql
-- PostgreSQL JSONB
SELECT data->>'name' FROM products WHERE data->>'category' = 'electronics';
SELECT * FROM products WHERE data->'tags' ? 'sale';
UPDATE products SET data = jsonb_set(data, '{price}', '29.99') WHERE id = 1;
SELECT jsonb_agg(jsonb_build_object('id', id, 'name', name)) FROM users;

-- MySQL JSON
SELECT JSON_EXTRACT(data, '$.name') FROM products;
SELECT * FROM products WHERE JSON_CONTAINS(data->'$.tags', '"sale"');
UPDATE products SET data = JSON_SET(data, '$.price', 29.99) WHERE id = 1;
```
Index frequently filtered JSON paths through a generated column (see `sql-engine-patterns`).

## Bulk and utility
```sql
UPDATE products AS p SET price = v.price
FROM (VALUES (1, 29.99), (2, 49.99)) AS v(id, price) WHERE p.id = v.id;

DELETE FROM events a USING events b                                 -- deduplicate, keep lowest id
WHERE a.id > b.id AND a.user_id = b.user_id AND a.event_type = b.event_type AND a.created_at = b.created_at;

SELECT d::date FROM generate_series('2025-01-01'::date, '2025-12-31', '1 day') d;   -- fill date gaps

SELECT user_id,                                                      -- manual pivot
       SUM(CASE WHEN month = 1 THEN revenue END) AS jan,
       SUM(CASE WHEN month = 2 THEN revenue END) AS feb
FROM monthly_revenue GROUP BY user_id;
```
Preview any DELETE or UPDATE with the same WHERE as a SELECT first.

## Analytics: cohort, retention, funnel

### Cohort retention
```sql
WITH first_seen AS (
  SELECT user_id, date_trunc('month', MIN(created_at)) AS cohort_month
  FROM events GROUP BY user_id
),
activity AS (
  SELECT DISTINCT user_id, date_trunc('month', created_at) AS active_month FROM events
)
SELECT f.cohort_month,
       (EXTRACT(YEAR FROM a.active_month) * 12 + EXTRACT(MONTH FROM a.active_month))
     - (EXTRACT(YEAR FROM f.cohort_month) * 12 + EXTRACT(MONTH FROM f.cohort_month)) AS months_since,
       COUNT(DISTINCT a.user_id) AS active_users
FROM first_seen f JOIN activity a USING (user_id)
GROUP BY 1, 2 ORDER BY 1, 2;
```
Divide `active_users` by the cohort size (`months_since = 0`) for the retention rate.

### N-day retention
```sql
SELECT COUNT(DISTINCT s.user_id) AS signups,
       COUNT(DISTINCT e.user_id) AS returned_day_7
FROM signups s
LEFT JOIN events e ON e.user_id = s.user_id
  AND e.created_at >= s.created_at + INTERVAL '7 days'
  AND e.created_at <  s.created_at + INTERVAL '8 days';
```

### Funnel
```sql
SELECT COUNT(DISTINCT user_id) FILTER (WHERE step = 'view')     AS viewed,
       COUNT(DISTINCT user_id) FILTER (WHERE step = 'add_cart') AS added,
       COUNT(DISTINCT user_id) FILTER (WHERE step = 'purchase') AS purchased
FROM funnel_events WHERE created_at >= date_trunc('day', now()) - INTERVAL '30 days';
```
For ordered funnels, join each step to the previous one on the same user with `created_at` greater than the previous step's time.

Check analytic queries with the plan like any other: large scans are expected, so look for spills, repeated scans of the same table (collapse with one pass and `FILTER`), and pre-aggregate into a summary table or materialized view when the result is queried often.
