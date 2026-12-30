# config-change-guard

ConfigChange hook of z2o-guards. It looks at the state the changed settings file now holds and blocks a
state that switches the guards off, for the running session (exit 2). The file stays changed on disk, so every
block and warning is also written as an open line to the alerts file, where the next session brief shows it.

| Rule | Default sources | Outcome |
|---|---|---|
| `bypassPermissions` (`permissions.defaultMode`) | user, project, local | block |
| `sandbox_disable` (`sandbox.enabled: false`) | user | block |
| `disableAllHooks: true` | all | block |
| `sandbox_disable_project` | project, local | warning |
| `invalid_json` | all | warning |
| `KEY.PATH=JSON` (profile `config_guard.block[]`) | all | block |

`policy_settings` and `skills` are only recorded. Profile keys: `config_guard.block[]` (can only add),
`config_guard.warn[]`, `config_guard.block_sources` (`[]` switches a rule off), `queues.alerts_file`,
`isolated_dirs[]` (no path in the alert, log in the directory's own `.claude/ops/config-changes.jsonl`) and
`gates.disabled[]` with `config-change-guard` when a personal ConfigChange hook already does this.

Record: one decision line in the tamper-evident audit log (sha256 and metadata, never content), nothing when
`MASTER_AUDIT_OFF=1`. Switch off: `MASTER_CONFIG_GUARD_OFF=1`.

Dry check without writing: `python3 scripts/config-change-guard.py check user_settings ~/.claude/settings.json`.
Tests: `python3 -m unittest tests.test_config_change_guard` from the repository root.
