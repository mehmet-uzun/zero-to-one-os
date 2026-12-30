# Setup wizard mode

A wizard is a bash script that walks a human, stage by stage, through a manual procedure that is tedious by hand and tedious to re-explain to an agent every time: opening a third-party dashboard, copying keys, creating CI secrets, running a one-off migration or cutover. It opens each URL, says exactly what to click and copy, captures the values, writes them where they belong (`.env`, CI secrets or variables), confirms before anything irreversible, shows progress, and ends with a summary of what is done and what is left.

Use it only for steps a human must do. If the agent can do a step itself (run a command, edit a file), do it directly instead of putting it in a wizard.

The UX is already solved by [../assets/wizard-template.sh](../assets/wizard-template.sh). The library above the `STAGES` marker is identical in every wizard; never hand-edit it. The job is to scope the procedure and author the stages.

A wizard is ephemeral by default: built for one run, saved to a scratch path or `scripts/`, deleted when done. Commit it only when the user wants a repeatable setup path, and then link it from the README.

## 1. Scope the procedure

Read the repo before asking anything:

- Setup: `.env.example` and other env templates, `README`, compose files, framework config, and CI workflow files. Every `secrets.*` and `vars.*` reference in CI is a value the wizard must produce. `python3 scripts/env_check.py scan --root .` lists code, compose and CI references in one pass.
- Migration or cutover: the current state, the target state, and the irreversible actions between them.

Show the user the ordered list of stages and the values each produces; they may add, drop or reorder stages.

Done when every stage is named in order and, for each captured value, you know:

- (a) where the human gets it,
- (b) where it is written: `.env`, a CI secret, a CI variable, several of these, or nowhere (some stages are pure actions),
- (c) whether it is secret (hidden entry) or public.

## 2. Map each stage's journey

Write the exact path a human follows: which URL to open, what to do there, where the value is shown, which variable it fills. Example: "Dashboard, Developers, API keys, Reveal test key, copy". Where you do not know the current UI or the exact command, say so and ask the user or check the provider's documentation; never invent steps that may not exist.

Done when every stage traces to instructions a stranger could follow.

## 3. Author the wizard

Copy the template to the target path, replace the example stage with one `stage` per step in dependency order, and set `TOTAL_STAGES` to the number of stages.

| Helper | Use |
|---|---|
| `banner "Title"` | opening frame; also warns when the env file is not git-ignored |
| `stage "Name"` | clears the screen, shows `Stage n/N` |
| `say`, `step`, `note`, `warn` | instruction, action, dim hint, warning |
| `open_url URL` | opens the browser (macOS, Linux, WSL), prints the URL as fallback |
| `ask KEY "Prompt"` | visible input into `$KEY`; Enter keeps the value already in the env file |
| `ask_secret KEY "Prompt"` | hidden input, same re-run behavior |
| `write_env KEY VALUE` | idempotent upsert into `$ENV_FILE` (mode 600, atomic rename, rejects newlines) |
| `set_secret NAME VALUE` | CI secret through `gh secret set`, value via stdin; skipped and listed if `gh` is not ready |
| `set_var NAME VALUE` | CI variable (non-secret) |
| `pause "msg"`, `confirm "question"` | wait for the human; y/N gate |
| `finish` | summary of values written, secrets set, steps still to do by hand, stage count check |

Rules:

- Open the URL before asking for its value.
- `ask_secret` for anything secret; never echo a secret back.
- `write_env` every value that must persist; `set_secret` only values CI actually needs.
- `confirm` before any irreversible action (deleting data, cutting traffic, rotating a key that is in use); exit or skip when the answer is no.
- One focused task per stage, because each stage clears the screen.
- Do not touch the library above the marker.

## 4. Verify and hand off

- `bash -n wizard.sh`; `shellcheck wizard.sh` if available; `chmod +x wizard.sh`.
- Do not run it end to end yourself: it opens browsers and blocks on human input. Trace it statically: every value from step 1 is captured and lands where step 1 said; every `set_secret` name exactly matches a `secrets.*` reference in CI; `TOTAL_STAGES` equals the number of `stage` calls.
- A non-interactive smoke run is possible when needed: stub `open`, `xdg-open` and `gh` in a temporary `PATH`, point `ENV_FILE` at a scratch file and pipe the answers through stdin.
- Tell the user how to run it (`./scripts/setup-wizard.sh`), that Ctrl-C is safe and a re-run keeps saved values, and where values end up.

## Safety

- The wizard writes the real `.env` on the human's machine; the agent never writes real secret values into files itself.
- `ENV_FILE` must be git-ignored; the banner warns when it is not.
- Secrets go to CI through stdin, never as command arguments.
- No `set -x` in a wizard.
