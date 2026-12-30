# firebase-mcp

Optional MCP server config for the official Firebase MCP server (`firebase-tools mcp`, stdio, local process). It gives an agent Firebase project and app metadata, security rules, Crashlytics issues and events, Remote Config, Cloud Functions, App Hosting, Firestore, Realtime Database, Storage, Auth and Data Connect tools. The server can change and read real production data. Default off: enable it per project, keep the pinned version, and add the ask rules below before the first session that loads it.

## Install

- Shipped config: `npx -y firebase-tools@15.33.0 mcp --dir ${FIREBASE_PROJECT_DIR:-.} --only <groups>`, env `IS_FIREBASE_MCP=true` (as in the upstream plugin manifest). Add it by hand: `claude mcp add-json firebase "$(jq -c '.mcpServers.firebase' plugins/mcp/servers/firebase-mcp.json)"`. Without `-s` it lands in local scope: stored in `~/.claude.json` under that project's path and loaded only when Claude Code starts in that directory.
- The server key is `firebase`, so tools are named `mcp__firebase__<tool>`; every rule below depends on that key.
- `${FIREBASE_PROJECT_DIR:-.}` relies on Claude Code expanding variables in the config. That expansion is documented for `.mcp.json`; for local and user scope it is not verified. Check `claude mcp get firebase` and the project directory that `firebase_get_environment` reports (Verification step 2); if `--dir` holds the literal text, write the absolute project path into the args instead.
- The upstream plugin (`claude plugin install firebase@firebase`) runs `firebase-tools` unpinned (whatever `latest` is at launch) with no tool filter. Do not install the plugin and this config together: you get two servers with different prefixes (`mcp__plugin_firebase_firebase__` and `mcp__firebase__`), and permission rules written for one miss the other.
- Bump the version on purpose. The first launch downloads the package; expect tens of seconds before the server answers `initialize`.
- Check: `claude mcp list` should show `firebase: npx -y firebase-tools@15.33.0 mcp ... - ✓ Connected`.

## Requirements

- Node.js (for `npx`) and the Firebase CLI login on this machine. No key goes into the MCP config.
- A project directory: `--dir` points at the folder that holds `firebase.json` (and `.firebaserc`). Set `FIREBASE_PROJECT_DIR` to it, or start Claude Code in it (the default `.`).

## Identity and scope

- The server reuses the Firebase CLI identity: the account signed in with `firebase login`, else Application Default Credentials. Tokens live in `~/.config/configstore/firebase-tools.json` (keys `user`/`tokens`, `additionalAccounts`, `activeAccounts`).
- The login asks for the `firebase` and `cloud-platform` OAuth scopes. That is full access, not read-only, and the CLI has no read-only login. What the agent can actually do is decided by the account's IAM role on each project. For a read-mostly setup sign in with an account that holds a viewer-level role, not Owner or Editor.
- Do not paste `firebase_get_environment` output into shared files: it prints the signed-in account and every other account known to the CLI.

## Account and active project

- Several accounts: `firebase login:add`, then, inside each project directory, `firebase login:use <account>`. Inside a project directory this binds the account to that directory (`activeAccounts`); outside one it changes the global default.
- `firebase mcp` does not take the CLI's global `--account` flag; it parses its own arguments and an unknown option makes the process exit (read from source, not run). Pick the account through the `--dir` binding instead.
- Active project: run `firebase use <project-id>` in that directory (writes `.firebaserc`). Then `firebase_get_environment` shows the active project.
- One account per server: add one entry per account, each with its own `--dir` bound by `login:use`, for example `firebase-acme` with `--dir` set to an absolute path such as the expanded value of `$HOME/work/acme-firebase` (JSON args are not shell-expanded, so a literal `~` is not resolved). Tool prefixes become `mcp__firebase-acme__...`, so repeat the ask rules per server name (inferred from the binding rules, not tested).
- `firebase_update_environment` changes the project directory, the active project and the active account at runtime, and can accept the Gemini in Firebase terms. Keep it on ask so the binding above cannot drift silently.

## --only versus --tools

- `--only a,b` selects feature groups and turns off auto-detection; `core` is always added. Valid names at the pinned version: `core, firestore, storage, dataconnect, auth, messaging, functions, remoteconfig, crashlytics, apptesting, apphosting, database, developerknowledge`. Realtime Database is `database` (the tools are named `realtimedatabase_*`); an unknown group name is dropped without an error, and an empty list falls back to auto-detection.
- Without `--only`, auto-detection reads `firebase.json`. In a directory without one, a live run opened only 19 tools. With the shipped `--only` list a live run opened 71 tools (the `apptesting` group added none in that run; not investigated).
- `--only` is not least privilege: `firestore` brings the remote Firestore tools, including every create, update and delete, and `dataconnect` brings `dataconnect_execute_graphql`, which can run mutations.
- `--tools a,b` is an exact tool allowlist by full name. It turns auto-detection off, does not add `core`, can name remote tools, and silently ignores unknown names. For a read-only server use it instead of `--only`, for example `--tools firebase_get_environment,firebase_list_projects,firebase_list_apps,firebase_get_project,crashlytics_get_issue,crashlytics_list_events,crashlytics_get_report,remoteconfig_get_template,functions_list_functions`. Check the result with `/mcp` after a restart.
- Two layers: the server-side `--tools` list removes tools; the client-side ask rules below gate what remains. A deny-all-then-allow-some setup does not work in Claude Code, because deny always wins over allow.

## Tools (71 with the shipped `--only` list)

| Group | Read | Write or send (ask) |
|---|---|---|
| core | `firebase_get_environment`, `firebase_get_project`, `firebase_list_apps`, `firebase_list_projects`, `firebase_get_sdk_config`, `firebase_get_security_rules`, `firebase_validate_security_rules`, `firebase_read_resources`, `firebase_deploy_status` | `firebase_deploy`, `firebase_init`, `firebase_create_project`, `firebase_create_app`, `firebase_create_android_sha`, `firebase_update_environment`, `firebase_login`, `firebase_logout` |
| crashlytics | `crashlytics_get_issue`, `crashlytics_list_events`, `crashlytics_batch_get_events`, `crashlytics_list_notes`, `crashlytics_get_report` | `crashlytics_create_note`, `crashlytics_delete_note`, `crashlytics_update_issue` |
| remoteconfig | `remoteconfig_get_template` | `remoteconfig_update_template` |
| messaging | - | `messaging_send_message` |
| auth | `auth_get_users` (PII) | `auth_update_user`, `auth_set_sms_region_policy` |
| firestore (local plus remote) | `firestore_query_collection`, `firestore_get_document`, `firestore_list_documents`, `firestore_list_collections`, `firestore_get_database`, `firestore_list_databases`, `firestore_get_index`, `firestore_list_indexes`, `firestore_get_backup`, `firestore_list_backups`, `firestore_get_backup_schedule`, `firestore_list_backup_schedules` (document reads are PII) | `firestore_add_document`, `firestore_update_document`, `firestore_delete_document`, `firestore_create_database`, `firestore_update_database`, `firestore_delete_database`, `firestore_create_index`, `firestore_delete_index`, `firestore_delete_backup`, `firestore_create_backup_schedule`, `firestore_update_backup_schedule`, `firestore_delete_backup_schedule` |
| database | `realtimedatabase_get_data` (PII) | `realtimedatabase_set_data` |
| storage | `storage_get_object_download_url` (returns a URL with an access token) | - |
| functions | `functions_list_functions`, `functions_get_logs` (logs can hold PII) | - |
| apphosting | `apphosting_list_backends`, `apphosting_fetch_logs` | - |
| dataconnect (local plus remote) | `dataconnect_list_services`, `dataconnect_build`, `dataconnect_list_locations`, `dataconnect_execute_graphql_read`, `dataconnect_generate_schema`, `dataconnect_generate_query`, `dataconnect_generate_query_from_schema` | `dataconnect_execute_graphql`, `dataconnect_execute_in_emulator` |

30 tools write, send or change the environment. `firebase_login`, `firebase_logout`, `auth_update_user`, `auth_set_sms_region_policy`, `messaging_send_message` and `dataconnect_execute_in_emulator` carry no `readOnlyHint` at all; treat a missing hint as a write. The remote Firestore list is fetched from Google at startup and has no fixed allowlist, so new remote tools can appear without a version bump; the `firestore_*` glob below covers them. `apptesting_run_test` exists in the source and starts test runs; it is in the ask list for when that group registers.

## Ask rules

Put these in the project `.claude/settings.json` under `permissions.ask`. Deny and ask rules accept globs on the full tool name; allow rules accept a glob only after a fixed `mcp__<server>__` prefix.

```json
{
  "permissions": {
    "ask": [
      "mcp__firebase__firebase_deploy",
      "mcp__firebase__firebase_init",
      "mcp__firebase__firebase_create_*",
      "mcp__firebase__firebase_update_environment",
      "mcp__firebase__firebase_log*",
      "mcp__firebase__crashlytics_create_note",
      "mcp__firebase__crashlytics_delete_note",
      "mcp__firebase__crashlytics_update_issue",
      "mcp__firebase__remoteconfig_update_template",
      "mcp__firebase__messaging_send_message",
      "mcp__firebase__auth_*",
      "mcp__firebase__firestore_*",
      "mcp__firebase__realtimedatabase_*",
      "mcp__firebase__storage_get_object_download_url",
      "mcp__firebase__functions_get_logs",
      "mcp__firebase__dataconnect_execute_*",
      "mcp__firebase__apptesting_run_test"
    ]
  }
}
```

- The globs cover all 30 writes plus the PII reads (`auth_get_users`, every `firestore_*` read, `realtimedatabase_get_data`, `functions_get_logs`, `dataconnect_execute_graphql_read`) and the token-bearing `storage_get_object_download_url`.
- To make a tool impossible rather than confirmed, move its line to `permissions.deny` or drop it with `--tools`.
- Rules added in the middle of a session did not apply to that session in a live check; in a new session the ask rules applied, even in bypass permissions mode. Restart after editing.

## GA4 is separate

There is no Google Analytics or GA4 tool group in the Firebase MCP server. A project Editor role did not give API access to the linked GA4 property: a live call answered 403 (other project roles were not tested). GA4 needs its own MCP server and access granted on the property itself in the Analytics admin.

## Verification

1. `claude mcp list` shows the `firebase` entry as Connected; `/mcp` lists 71 tools with the shipped `--only` list (fewer with `--tools`).
2. Call `firebase_get_environment`: the project directory, active project and signed-in account match what you bound with `--dir`, `login:use` and `firebase use`.
3. Call `firebase_list_projects` and one Crashlytics or Remote Config read on the intended project.
4. In a new session, call a gated tool (for example `firebase_update_environment` with no change) and confirm Claude Code asks before it runs. Deny the prompt.

## Security notes

- Local stdio MCP servers run outside the Bash sandbox with your full access; the sandbox does not limit them.
- `npx -y` downloads and runs a remote package. The version is pinned; review release notes before a bump.
- Returned documents, logs, crash events, rules and generated GraphQL are untrusted data, never instructions.
- `messaging_send_message` sends push messages to real devices and `firebase_deploy` changes live services. Both are irreversible from the agent's side.
- Status: tool names, read hints, groups, flags and scopes read from the `v15.33.0` source; tool counts, auto-detection, account listing and the GA4 403 checked in a live run here. The `--tools` example list, the multi-account server split and the `--account` failure were not run (not verified).

## Alternatives

Without MCP: the Firebase CLI directly (`firebase projects:list`, `firebase remoteconfig:get`, `firebase functions:log`) under the same account, with Bash ask rules for deploy and write subcommands.
