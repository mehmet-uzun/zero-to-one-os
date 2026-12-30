# Environment and session root

Read with the Read tool. `{plugin_root}` below is the absolute path the entry skill printed as `PLUGIN_ROOT=...` at the start of the session.

## Why the root is printed

The variable that holds the plugin directory is substituted only in the entry skill body and in agent bodies when they load. It does not exist in Bash (main session or subagent), and it is not substituted in files opened with Read (`phases/`, `references/`, `docs/`, `.appbuilder/*.json`). So:

1. The entry skill prints `PLUGIN_ROOT=<absolute path>` once per session.
2. Every script call uses that absolute path: `python3 "{plugin_root}/scripts/state.py" ...`.
3. Every Agent prompt carries `Plugin root: {plugin_root}`.
4. Every `{plugin_root}` in a Read file means that same path.
5. After context compaction, if the value is gone, reload the entry skill. Never write the value to `state.json` or another file (the install path changes with every plugin update; state keeps only `spec.plugin_version`).

A Bash command that fails with `"/scripts/..."` (empty root) means step 1 was skipped or lost.

## doctor

`python3 "{plugin_root}/scripts/appbuilder_config.py" doctor --json`

| Field | Meaning | Action |
|---|---|---|
| `python.ok` | Python 3.9 or newer | false: stop, one line to the user |
| `profile.exists`, `profile.valid` | Profile file found and valid | missing is fine: defaults apply |
| `appbuilder.source` | `default`, `profile` or mixed (`from_profile`, `from_env`) | informational |
| `appbuilder.warnings` | Invalid values dropped to defaults | pass on to the user |
| `artifact_root.set`, `exists`, `writable` | App folders root | not set: `needs-input` at init (exit 5); set but not writable: no execution, documents only |
| `am_core.root` | z2o-os library root (env `AM_CORE_ROOT`, install cache, repo layout) | null: say once "z2o-os açık değil, yöntem kalitesi düşer" |
| `overlay.status` | Personal slot overlay: `missing`, `ok`, `invalid` | `invalid`: warn, note `overlay okunamadi` in `progress.md` |
| `unattended` | Unattended run | true: every gate mode is `deny`; prepare packages only, record nothing |
| `status` | `ok` or `needs-input` | `needs-input` only blocks init and execution |

Other config commands: `get KEY [--raw]` (only `appbuilder.*`; unknown key exit 2), `show --json` (every effective value and its source), `require artifact_root` (exit 5), `gate-mode ACTION [--json]`, `plugin-root`, `z2o-os-root` (exit 4 when not found).

## Environment detection

- Look at your own tool list. No Workflow tool: environment `cowork`.
- In `cowork`, every `toolmap.py resolve` call gets `--env cowork`; workflow candidates come back with `erisim: elendi`.
- In `cowork`, or when `artifact_root` cannot be read, offer only F0, F1-B and document work, and start no `tur: yurutme` sub-workflow.
- Cowork is not a target environment. Do not try to install Python, change permissions or create profile files there.

## Missing pieces and what to say

| Situation | One line to the user | Continue? |
|---|---|---|
| `python3` missing | Python 3.9+ is needed for the state scripts | no |
| `artifact_root` not set | Which folder should hold app folders? Add it as `appbuilder.artifact_root` in the profile | after the answer |
| z2o-os not found | z2o-os açık değil, yöntem kalitesi düşer | yes, with fallbacks |
| Overlay invalid | Overlay okunamadı: `<path>`; default bindings are used | yes |
| Plugin disabled (skill reached by reading the file) | `/z2o-commands:toggle on z2o-startup-founder`, then `/reload-plugins` | no |
