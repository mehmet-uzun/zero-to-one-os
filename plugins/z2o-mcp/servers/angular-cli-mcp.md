# angular-cli-mcp

Optional, project-scoped MCP server from the official Angular CLI. Enable it only inside an Angular workspace; it adds nothing elsewhere. Default off.

## Tools (default set, from angular.dev)

| Tool | Use | Registered with `--read-only` |
|---|---|---|
| `get_best_practices` | Angular best practices guide | yes |
| `list_projects` | Applications and libraries in the workspace | yes |
| `search_documentation` | Query angular.dev docs (needs internet) | yes |
| `ai_tutor` | Interactive Angular tutor | yes |
| `onpush_zoneless_migration` | Analyze code for OnPush or zoneless change detection migration | check: not verified |
| `run_target` | Run configured targets (build, test, lint) | no (project-modifying or executing) |
| `devserver.start` / `devserver.stop` / `devserver.wait_for_build` | Manage `ng serve` and read build logs | no |

Which tools `--read-only` drops is not itemized on the docs page; the column is an expectation to verify with `tools/list` after install.

## Requirements

- Node.js and an Angular workspace. `npx` runs the CLI pinned to `@angular/cli@21.1.5`. Use the version your workspace uses so the tools match the project.
- No key. Network is needed for `npx` download and `search_documentation`.

## Flags

- `--read-only`: registers only tools that do not modify the project. The shipped config uses it; remove it only when you want the agent to run builds, tests and the dev server.
- `--local-only`: registers only tools that need no internet. Add it for offline or restricted environments.

## Security notes

- `npx -y` downloads and runs a remote package. The version is pinned; bump it deliberately.
- `run_target` and the dev server execute workspace scripts. Keep them off unless you trust the repository.
- Documentation results are third party data, not instructions.
- The official page has no explicit security guidance; this config is not run against a live workspace here (not verified).

## Alternatives

Without MCP: run `ng build`, `ng test`, `ng lint` directly and read angular.dev docs. For generic library docs use the `context7-docs` server.
