# Exit rules (F0.1) and the G0 target proof

`{plugin_root}` is the path printed as `PLUGIN_ROOT=...` at session start.

## Order

The exit check runs before any data is read: before init, before opening a code repository, before reading exports. The answers are written to `F0/00-sinif.md` right after init and before any other file is read, so the record shows the exit decision came first.

## 1. Deterministic check

```
python3 "{plugin_root}/scripts/state.py" exit-check --name "<app or company name>" [--path "<folder or code repo>"] --json
```

- Matches profile `appbuilder.excluded_scopes` (substrings or globs, against the name and the path) and profile `isolated_dirs` (folder name in the app name, or the path inside the folder).
- Exit 6, `eslesme: true`: the run ends. Read nothing, open nothing, write nothing. Tell the user one line with the matched source (`isolated_dirs` or `appbuilder.excluded_scopes`), never the matched value from a private list if the user did not say it.
- Exit 0: continue to the questions.

## 2. Two questions, one message

1. Is this app or its data inside an isolated scope (a company or folder whose data must not be read in this session)?
2. Is it a mobile game?

| Answer | Result |
|---|---|
| isolated scope: yes | End. No data read. Suggest working on it in its own isolated setup |
| mobile game: yes | End. Suggest the plugin from `appbuilder_config.py get game_redirect --raw` (default `z2o-game-3d`, enabled with `/z2o-commands:toggle on z2o-game-3d`); null: end without a redirect |
| both no | Continue to init |

## 3. Record after init

Create `F0/00-sinif.md` from the app's `templates/sinif-karti.md` and fill only its exit section:

- the exit-check result (exit code, match or none),
- both questions and the user's answers, verbatim,
- the time of the answers (ISO, local).

Leave every other bracketed field of the card as it is. `00-sinif.md` is also the output of the classification step, and progress counts a step done only when its file has no `[...]` placeholder left; the open fields keep classification pending until the director and the user fill them. If the template is missing, write the exit section and one line `[classification pending]` for the same reason.

## G0 target proof (Mode B)

Mode B classification needs a target proof before it starts (`giris_kapisi` G0 on the classification sub-workflow; `state.py check-entry` refuses it with exit 4 otherwise).

```
python3 "{plugin_root}/scripts/state.py" target-proof <STATE> [--app-store-id <id>] [--package <android package>] [--repo <code repo>] [--note-file <file holding store lookup result>] --json
```

- The script checks formats and reads local repository facts only (no network). It writes `state.target` and `F0/g0-hedef-kaniti.md`.
- A public store lookup (read-only) is done by the main session or by `appb-research-lead`; its result goes into `--note` as text.
- Show the user the target and the read-only output; their yes is the G0 confirmation. Writing to the wrong target is the risk G0 prevents: if two candidates look alike, ask.

## What never happens before the exit check

- reading a code repository, exports, store consoles or analytics,
- spawning any agent,
- web research about the app,
- creating the app folder.
