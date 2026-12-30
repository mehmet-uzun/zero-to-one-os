---
name: app-builder-init
description: "Set up one app folder under artifact_root (pinned spec, templates, first state.json): dry run, approval, apply, rollback command. TR: app klasörü kur, app başlat, init"
metadata:
  source: "z2o-vault:appbuilder"
  runtime: "antigravity"
---

# App builder init

Create the working folder of one app, `<artifact_root>/<slug>/`, with the pinned spec copy, the artifact templates and the first `state.json`, only after the user approved the dry-run file list, without overwriting anything.

## When to use

- The `app-builder` entry skill reached its init step for a new app (Mode A) or an existing app (Mode B), after the exit check.
- The user asks to set up the app folder for an app that has no `state.json` yet.

## When not to use

- The app already has a `state.json`: continue with `/z2o-startup-founder:app-builder` ("app'e devam"). The tool never overwrites it.
- Before the exit check (F0.1): an isolated scope or a mobile game ends the run without reading data, so no folder is created.
- Writing into a code repository: the app folder is separate; init refuses a target that overlaps `--repo`.
- Upgrading the pinned `.appbuilder/` copy of an existing app: not supported; it stays as installed.

## What gets installed

All from `${CLAUDE_PLUGIN_ROOT}/project-template/` into the app folder:

| Path | What |
|---|---|
| `.appbuilder/` | Pinned spec: workflow catalog, 12 gate files (yaml, json, md), state schema, metrics, tool map |
| `templates/` | Artifact templates of all phases |
| `progress.md`, `README.md`, `.gitignore` | Progress file (generated block between markers), folder guide, ignore rules for raw exports and key files |
| `F1/raw/`, `F9/raw/` | Manual export folders (`data_mode: manuel`) |
| `state.json` | Generated: phase F0, mode, rigor, automation, data_mode from the profile; `product`, `markets`, `brand` stay empty until F0 fills them |
| `.z2o-startup-founder.json` | Marker: plugin version, catalog sha256, state sha256, files created (used for rollback) |

## Steps

1. **Plugin root.** If this skill was not reached from `app-builder` (which already printed it), print `PLUGIN_ROOT=${CLAUDE_PLUGIN_ROOT}` and use that absolute path in every command below. Bash has no `CLAUDE_PLUGIN_ROOT` variable.
2. **Exit check first.** If the entry skill did not already do it: run `python3 "<PLUGIN_ROOT>/scripts/state.py" exit-check --name "<app name>" [--path "<code repo>"] --json` and ask the two exit questions (isolated scope, mobile game) before reading any data. Exit 6 or a yes ends the run; for a game suggest the plugin from `appbuilder_config.py get game_redirect --raw`. The first `state.json` records that the exit questions were answered before any data was read, so never run init before this step.
3. **Inputs.** Slug (lowercase letters, digits and `-`, 2 to 41 characters), mode `A` (new) or `B` (existing), optional code repository path (Mode B, or a later F5 repo), optional rigor (`minimal`, `standard`, `full`; default `appbuilder.default_rigor`).
4. **Dry run.**
   ```bash
   python3 "<PLUGIN_ROOT>/scripts/appbuilder_init.py" --slug <slug> --mode A|B [--repo "<code repo>"] [--rigor <r>] --json
   ```
   Nothing is written. Exit codes:
   - 5 `needs-input`: `appbuilder.artifact_root` is not set. Ask the user for the folder that holds app folders. Either they add `{"appbuilder": {"artifact_root": "<folder>"}}` to their profile themselves, or you pass `--target "<folder>/<slug>"` for this run. Never default to the home directory or the plugin directory.
   - 3 `refused`: report the reason line from stderr and stop (home or root, the plugin or its source repository, `artifact_root` itself, a symlink, a missing parent folder, an overlap with the code repository).
   - 2: fix the arguments.
   - 1: the first state does not match the pinned schema (plugin defect); report the stderr lines and stop.
5. **Approval package.** Show in one message: the target folder; `new`, `identical` and `existing and different` counts; every `conflict` path (skipped, never overwritten); rigor, `data_mode` and mode; the code repository (read only, never written); the `state.pending` keys (`product`, `markets`, `brand`, filled in F0); the rollback line from the `rollback` field. Pass on any `warning:` line from stderr (isolated directory: local copy only, nothing is sent out). Wait for an explicit yes.
6. **Apply.**
   ```bash
   python3 "<PLUGIN_ROOT>/scripts/appbuilder_init.py" --slug <slug> --mode A|B [--repo "<code repo>"] [--rigor <r>] --apply --json
   ```
   Pass the same `--target` as in the dry run if you used one. Exit 1 during apply is a write error part way through: the files written so far are in the marker; report the error and give the rollback command (step 8).
7. **Conflicts.** Each skipped file stays as it is; show a short summary and leave the merge to the user. `state.json` existing means the app was set up before: stop and hand over to `app-builder` (`devam`). An existing `.appbuilder/` that differs from the plugin template stays the app's pinned copy (`notes` says so).
8. **Rollback command.** `python3 "<PLUGIN_ROOT>/scripts/appbuilder_init.py" --target "<app folder>" --rollback-cmd` prints a `trash ...` command for the files this tool created that are still unchanged (`state.json` only while its sha256 equals the marker's). Give it to the user; do not run it unless asked.
9. **Hand back.** Return to `app-builder`: it writes the exit answers into `F0/00-sinif.md`, starts F0 with `state.py start-phase <app>/state.json F0` and runs the F0 steps. The code repository path goes to `state.py target-proof --repo` in F0.4 (Mode B), not into `state.json` here.

## Verification

- A rerun of the dry run reports every template file `identical`; only `state.json`, `progress.md` (after a progress write) and the marker are `existing and different`.
- `state.py validate <app>/state.json` lists exactly the three pending keys (`product`, `markets`, `brand`) until F0 fills them, and nothing else.
- `state.py next <app>/state.json --json` shows phase F0 and next step F0.2.

## Pitfalls

- Applying before the user saw the conflict list and the rollback line. Always dry-run first.
- Passing `artifact_root` itself or the code repository as `--target`: refused. The target is the app folder `<artifact_root>/<slug>`.
- Expecting init to fill `state.target`: the G0 target proof (F0.4, `state.py target-proof`) writes it.
- Editing files under `.appbuilder/`: gate hashes compare against the pinned copy; a change shows up as a hash mismatch.
- Treating `existing and different` as an error: it is the no-overwrite rule. A path marked `(symlink; not followed)` or `(not a directory; not followed)` is skipped the same way.
