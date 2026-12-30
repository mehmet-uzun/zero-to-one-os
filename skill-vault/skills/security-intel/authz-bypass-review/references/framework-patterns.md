# Framework patterns for the authorization model

Find the enforcement layer first; bypasses are the places that skip it.

| Stack | Where authorization usually lives | Bypass-prone spots |
|---|---|---|
| Django / DRF | `permission_classes`, `get_queryset`, custom managers, mixins, `has_object_permission` | `get_object_or_404(Model, pk=...)` on the unscoped manager, `has_object_permission` not called by custom views, serializers exposing owner or role fields, `.objects.all()` in actions, `@action` routes with overridden permissions |
| Rails | policies (Pundit/CanCan), `current_user.things.find`, `default_scope` | `Thing.find(params[:id])`, `unscoped`, nested attributes, strong params permitting `user_id` |
| Express / Nest / Fastify | guards, middleware, decorators, ORM scopes | routes registered without the guard, `findById` without owner filter, role check on parent route only |
| Spring | `@PreAuthorize`, method security, repository filters | repository `findById` in service methods, SpEL checks on the wrong argument |
| Laravel | policies, gates, global scopes, `authorize()` | `Model::find($id)`, `withoutGlobalScopes()`, route model binding without scoping |
| GraphQL | resolver-level checks, directives | field resolvers reached through relations, node(id) lookups, batch loaders without tenant key |
| Row-level security (Postgres) | policies on tables, `current_setting` tenant | superuser or owner connections bypassing policies, `SECURITY DEFINER` functions, missing `FORCE ROW LEVEL SECURITY` |

Also trace: multi-tenant context source (subdomain, header, token claim; can the client override it), background jobs that run with no request principal, admin impersonation paths, file and object storage keys (guessable or unscoped paths).
