# API design anti-patterns

Condensed catalog for reviews. Each row names the smell, how it shows up in a spec or PR, and the fix.

| # | Anti-pattern | Symptom | Fix |
|---|---|---|---|
| 1 | Verb-based URLs (RPC trap) | `POST /getUsers`, `GET /deleteUser/123` | Nouns plus methods: `GET /users`, `DELETE /users/123`; rare actions as `POST /orders/{id}/cancel` |
| 2 | Mixed naming | `user_id`, `firstName`, `last-name`, `IsActive` in one payload | One casing for the whole API, the repo's existing one |
| 3 | 200 for errors | `200 OK` with `{"status":"error"}` | Semantic status code plus Problem Details body |
| 4 | Deep nesting | `/companies/1/departments/2/teams/3/members/4/tasks/5` | Address resources directly (`/tasks/5`), nest one level, filter with query parameters |
| 5 | Inconsistent error shapes | `{"error": "..."}`, `{"msg": ...}`, `{"errors": [...]}` across endpoints | RFC 9457 Problem Details everywhere, `code` plus `errors[]` for field detail |
| 6 | Missing or inconsistent pagination | Unbounded lists; `page/size` here, `offset/limit` there, `start/count` elsewhere | Paginate every collection with one parameter set, default and maximum page size |
| 7 | Leaking internals | `/user_table/123`, `user_id_pk`, `db_created_timestamp` | Domain names (`/users/123`, `id`, `createdAt`); map at the boundary |
| 8 | Overloaded endpoint | `POST /user-actions` with `{"action": "create_user"}` | One resource and method per operation |
| 9 | No versioning strategy | Fields renamed in place, clients break | Versioning and deprecation policy from day one; additive changes only within a version |
| 10 | Vague or leaky messages | `"Something went wrong"`, `"NullPointerException at line 247"`, raw SQL constraint names | Actionable `detail`, stable `code`, field-level `errors[]`, no internals |
| 11 | Ignoring content negotiation | JSON returned whatever `Accept` says | Honor `Accept`; return 406 for representations not served |
| 12 | Stateful multi-step calls | `POST /session/init`, then `/session/set-user/123`, then `GET /session/user-data` | Self-contained requests: `GET /users/123/data` with credentials on each call |
| 13 | Method misuse | `GET /users/123/delete`, `PUT /users` to create, GET with side effects | GET safe, DELETE to remove, POST to create on the collection |
| 14 | Silent rate limiting | `429` with no hint when to retry | `Retry-After` plus `RateLimit` / `RateLimit-Policy` headers and a Problem body |
| 15 | Chatty API | Four calls to render one profile | `include=` expansion, a task-oriented composite resource, or batch endpoints |
| 16 | No input validation | Invalid values accepted and fail later | Schema validation at the boundary, all field errors returned at once |
| 17 | Synchronous long-running work | Client blocks 30 s on `POST /reports/generate` | `202 Accepted` with `Location` to a status resource; poll or notify on completion |
| 18 | Database row as contract | Response shape follows table columns | Design from consumer jobs; serializer maps storage to the contract |

## Prevention

- Review every contract diff against this table and the ship checklist in [rest-conventions.md](rest-conventions.md).
- Encode the recurring ones as lint rules ([lint-rules.md](lint-rules.md)) so the review gate catches them, not people.
- Feed consumer feedback and usage data (unused fields, chatty call sequences, frequent 4xx codes) back into the next design.
