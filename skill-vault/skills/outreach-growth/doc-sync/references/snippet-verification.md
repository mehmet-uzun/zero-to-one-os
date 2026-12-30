# Snippet verification

Run procedural doc content to prove it works, without touching the host's real environment or any live system.

## Scope

- Tier A (required): one copy-pasteable end-to-end path from each touched page.
- Tier B: every new or changed block classified `runnable-*`. Not every fence on every page.
- Skip generated reference output and diagrams.

## Classes

| Class | Meaning | Run? |
|---|---|---|
| `runnable-local` | complete command, script or query that works in a temp dir | yes |
| `runnable-with-setup` | needs migrations, seed data, an env file, installed packages or earlier steps from the same page | yes, after the documented setup |
| `example-app` | a path to an example project | build it (install and build commands) in the sandbox |
| `illustrative-only` | intentionally incomplete, placeholders, conceptual, data or output | no |
| `deferred` | needs production, a paid or hosted feature, a destructive or privileged operation, or a missing prerequisite | no; reason required |

`docsync.py snippets list` guesses the class from the language and content. Override in the fence info string with `norun` (for example ` ```bash norun `) for blocks that must never run. Confirm the guess before running.

`example-app` is assigned by hand. Copy the example directory to a temp dir and build it in a container with the commands the page documents, for example `docker run --rm -v "$tmp":/work -w /work node:22 sh -c 'npm install && npm run build'`; record the result in the same report.

Language heuristics:

| Fence | Typical class |
|---|---|
| `bash`, `sh` | `runnable-local` when self-contained; `runnable-with-setup` when it relies on `cd`, `source`, exported variables or installed tools; `deferred` for deploys, `sudo`, remote URLs |
| `console` | commands are the `$ ` lines; output lines are ignored |
| `python`, `js` | `runnable-local` with standard library only; `runnable-with-setup` with third-party imports |
| `sql` | `runnable-with-setup` (needs a local database) |
| `ts`, `tsx`, `jsx` | `runnable-with-setup` unless a full script with a toolchain |
| `mermaid`, `json`, `yaml`, output | not executable |

## Safety rules

- Never run against production, hosted or shared environments. Local temp dir or disposable container only.
- Never as root.
- Prefer a disposable container (`--image <image>`): it runs with `--network none` unless `--network` is passed, and the temp dir is the only mount.
- Host mode uses a fresh temp dir, `HOME` pointed at it and a minimal environment. It is not isolation: use it only for blocks you have read and judged harmless.
- Network calls only to local endpoints the page itself documents; anything else is `deferred`.
- Package installs only for `example-app` builds or documented setup inside the sandbox.
- Prefer read-only queries and non-destructive flags.
- Missing prerequisite (runtime, container engine, database): mark that block `deferred` with the reason; do not defer unrelated blocks and never skip silently.
- Never paste secrets into the report, the PR body or logs. The script redacts key-like values and long tokens in its notes; check before sharing.

## Execution

- Run blocks in document order in one shared working directory: the reader pastes top to bottom, so the sequence is the claim. Blocks that work alone can fail together (re-creating something an earlier block made, depending on something no block creates).
- Each block runs in its own process; shell state such as `cd` or `export` does not carry over, files do. If the page relies on carried shell state, run the page's blocks as one script and say so in the notes.
- Time-box every block: 60 s default for shell, SQL and scripts; about 5 min for installs and builds (`--timeout 300`). On timeout the whole process group is killed and the block is recorded as `fail` with the reason.
- Capture exit code, observed versus expected behavior, and the last error line.

## Results

| Result | Meaning |
|---|---|
| `pass` | exit 0 and the expected behavior |
| `fail` | wrong output or non-zero exit: the doc is wrong or the product is |
| `deferred` | not run; reason in Notes |
| `skipped` | out of scope (`illustrative-only`) |

## Product bugs

If the snippet matches the code and still fails:

1. Link an existing issue or note the reproduction for the owner.
2. Report it separately from doc fixes.
3. Do not change the docs to hide a real product bug without saying so.

## Report

Paste under a **Verification** heading in the report or PR description:

```markdown
## Verification (snippets)

| Snippet | Lang | Class | Sandbox | Result | Notes |
|---|---|---|---|---|---|
| docs/quickstart.md:14 | bash | runnable-local | container python:3.12-slim, no network | pass | exit 0 |
| docs/quickstart.md:31 | sql | runnable-with-setup | - | deferred | needs local Postgres; not available |
| docs/deploy.md:8 | bash | deferred | - | deferred | deploy command |

Tier A path: <one line describing the end-to-end path that was run>
Environment: <runtime and container engine versions if known>; blocks run off-host or in a temp dir only
```
