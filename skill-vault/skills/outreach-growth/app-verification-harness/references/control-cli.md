# The control CLI

The lever: a single tool that launches an isolated copy of the app and turns every user step into a command anyone can rerun. If a user path cannot be driven with it, that is a harness gap: add the verb, document it in `--help`, prove it live, then write the recipe. Never work around a gap with an untracked one-off script the next agent cannot rerun.

## Verbs

| Verb | Job |
|---|---|
| `launch` | Build if needed and start the real app in a per-run directory; print the run directory. `launch --new` starts a second independent run (a baseline, or two backends). |
| `doctor` | Read-only health check: processes and ports, served build revision, unauthenticated rejection, authenticated state, backend versions, a throwaway-tab probe. Must be green before driving; run it again after any surprise, before blaming the product. |
| `drive` | Real-UI steps against stable handles: goto, click, fill, wait-url, count, value, screenshot, snapshot, viewport, reload, errors, network. A click returns the URL from before client-side navigation, so follow navigating clicks with a URL wait. |
| `evidence` | Append a ledger row (see `scripts/evidence_ledger.py`), render the report. |
| `stop` | End only this run; keep evidence. `--purge-private` deletes keys and state after the evidence was checked. |
| state control | Reach states a happy path never shows without mocks: reset the browser profile (first run again), stop one backend service (backend-down screen), restart (persistence), rotate the session key (stale key). |

Conventions: every command prints one JSON object; exit 0 ok, 1 action failed, 2 usage, 3 environment. Failures return a hint and a screenshot path; read the screenshot before retrying. Commands are non-interactive, idempotent where possible, and print actionable errors.

## Isolation

- Per run: private HOME, state directory, session key and a free port block. Never the user's real profile.
- Refuse to launch when free memory is below the stack's need (browser plus services); stop runs you are done with.
- Bind to 127.0.0.1 only. Send the session key only to the run's own origin; refuse any other origin.
- Cleanup signals only the process group the CLI started and verifies the ports closed. Never `pkill` or `killall` by pattern.
- Remove private folders only after checking they are real directories inside the run (no symlinks).
- Which run: explicit `--run DIR`, else an environment variable, else the only live run. With several, refuse to guess.

## Selectors

Prefer a stable test id, then role plus accessible name, then label, then text; chain scopes (`testid=form >> testid=submit`). Avoid CSS and coordinates. A command to list the ids on the current page makes discovery cheap.

## Redaction

Mask password and secret-looking fields (names matching key, token, secret, pass, auth, credential) in snapshots, values and storage dumps. Redaction goes by name only: a secret in free text or a screenshot of a visible field still leaks. Review every artifact before publishing.

## Model-backed features

Treat them as optional: configure the model profile from an environment variable (never a key in argv or in the UI log), validate it with a one-token call, keep prompts small and confined to the run's workspace, stop agent conversations when their recipe ends, and count the spend against the budget. Without a key, record the recipe `blocked` with the missing prerequisite.
