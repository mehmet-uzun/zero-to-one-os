# Setup wizard (executable runbook)

A wizard is a bash script that walks a human, one stage at a time, through a manual procedure only a human can do: clicking through a third-party dashboard, creating credentials, setting CI secrets, or a one-off cutover with irreversible human-gated steps. It opens each URL, says exactly what to click and copy, captures the values, writes them where they belong, confirms before anything irreversible, and shows progress.

Do not build a wizard for steps the agent can perform itself; do those directly.

## 1. Scope from the repository

Read before asking:

- Setup: `.env.example`, README, compose files, framework config, and CI workflow files. Every `secrets.NAME` and `vars.NAME` reference is a value the wizard must produce.
- Migration or cutover: the current state, the target state and the irreversible actions between them.

Show the user the ordered stage list and, for every captured value:

| Value | Where the human gets it | Written to | Secret? |
|---|---|---|---|
| `ACME_CLIENT_ID` | dashboard, API keys page | `.env` | no |
| `ACME_SECRET_KEY` | dashboard, API keys page, Reveal | `.env` and CI secret | yes |

Proceed when the user confirms the list.

## 2. Map each stage's journey

Write the exact path the human follows: which URL, what to click, where the value appears ("Dashboard, Developers, API keys, Reveal test key, copy"). If you do not know the current UI or command, check the provider's docs or mark the step as approximate. Never invent click paths.

## 3. Author

Copy [templates/wizard.sh](../templates/wizard.sh) to the target path (a scratch path, or `scripts/` if the user wants a repeatable setup). Replace the example stage with one `stage` per task, in dependency order, and set `TOTAL_STAGES`.

| Helper | Use |
|---|---|
| `banner "Title"` | opening frame; also warns when the env file is not git-ignored |
| `stage "Name"` | clears the screen, shows "Stage i/N" |
| `say`, `step`, `note`, `warn` | instruction, action, hint, caution |
| `open_url URL` | open the page before asking for its value |
| `ask KEY "Prompt"` | visible input; re-runs offer the saved value |
| `ask_secret KEY "Prompt"` | hidden input for anything secret |
| `write_env KEY VALUE` | idempotent upsert into `$ENV_FILE` (default `.env`), private file permissions, rejects multi-line values |
| `set_secret NAME VALUE` | CI secret through the code-hosting CLI, value passed on stdin; recorded as a manual task when the CLI is missing or signed out |
| `set_var NAME VALUE` | non-secret CI variable |
| `pause "msg"`, `confirm "question"` | wait for the human; y/N gate before anything irreversible |
| `finish` | summary of values written and tasks left by hand |

Rules:

- Never edit the library above the `STAGES` marker; identical libraries make wizards predictable and reviewable.
- `ask_secret` for every secret; `write_env` every value that must persist; `set_secret` only for names a CI workflow actually references.
- `confirm` before every irreversible action, and tell the human what cannot be undone.
- One focused task per stage: each stage clears the screen, so a long stage scrolls instructions away.
- The wizard is ephemeral by default; delete it when the job is done unless the user wants it committed and linked from the README.

## 4. Verify statically

```bash
bash -n scripts/setup-acme.sh
shellcheck scripts/setup-acme.sh            # if installed
chmod +x scripts/setup-acme.sh
git check-ignore -q .env && echo ".env ignored"
# every set_secret name must appear as secrets.NAME in a workflow:
for n in $(grep -oE 'set_secret [A-Z_][A-Z0-9_]*' scripts/setup-acme.sh | cut -d' ' -f2); do
  grep -rqs "secrets\.$n" .github/workflows || echo "not referenced by CI: $n"
done
```

Do not run the wizard yourself: it opens browsers and blocks on human input. Trace it statically instead: every value from step 1 is captured and lands where step 1 said.

## 5. Hand off

Tell the user the command to run, what it will ask for, and how long it takes. If it is meant to be repeatable, commit it and link it from the README.

## Pitfalls

1. Editing the library section.
2. Inventing dashboard paths; third-party interfaces drift.
3. `set_secret` for values CI does not use.
4. Running the wizard yourself.
5. One mega-stage.
6. Writing secrets into a file that is not git-ignored.

## Checklist

- [ ] Stage list and value table confirmed with the user before authoring
- [ ] `bash -n` passes; `shellcheck` clean or warnings explained; script executable
- [ ] Every captured value traced to its declared destination
- [ ] Every `set_secret` name matches a CI `secrets.NAME` reference
- [ ] Library section unchanged from the template
