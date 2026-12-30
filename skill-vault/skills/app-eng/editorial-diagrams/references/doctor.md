# Environment doctor

Load this file when the user asks for diagnostics, a health check or first-run troubleshooting of this skill. The goal is a one-shot, read-only report on whether the local machine can run the skill's checks and produce the deliverables. It never installs anything and never changes files.

Resolve the skill directory from the location of this reference (`<skill-dir>/references/doctor.md`), not from the user's working directory.

## Inputs

- `--strict` — treat warnings as failures in the summary.
- `--json` — append a machine-readable report after the human summary.

## Checks

Run all checks in order and report each as `pass`, `warn` or `fail`.

1. **Python runtime.** Resolve `python3`, then `python`. A name that is on PATH but cannot print its own version does not win; fall through to the next candidate. Require 3.10 or newer. `fail` when none is found or the version is older.
2. **Bundled scripts.** `scripts/self_check.py`, `scripts/verify-geometry.py` and `assets/template-motion.html` exist under the skill directory (the self-check reads the canonical motion controller from that template). Missing files are `fail`; suggest reinstalling the skill.
3. **Script self-tests.** Run, from the skill directory:

   ```bash
   python3 tests/test_self_check.py
   python3 tests/test_verify_geometry.py
   ```

   A non-zero exit is `fail`; quote the first failing line.
4. **Browser for visual review and PNG export.** Check whether a headless browser automation library is importable in the active interpreter, or whether a browser tool is available in the session. Missing is `warn`: diagrams still build and self-check, but visual review must be done by the user and PNG export (through `diagram-convert`) is unavailable. Never install it.
5. **Fonts.** The templates load Instrument Serif, Geist and Geist Mono from Google Fonts. Offline, the system font stack takes over. Report `warn` only when the user asked for exact brand fonts and the network is unavailable.
6. **Profiles.** Report whether `~/.editorial-diagrams/profiles/` exists and how many valid profiles it holds (informational; see [profiles.md](profiles.md)). Report a project `.editorial-diagrams` marker if one is present and whether its slug resolves.
7. **Path quoting.** If any reported path contains spaces, show quoted command examples.

## Output contract

1. One summary line: `Doctor summary: <PASS|WARN|FAIL> (<pass> pass, <warn> warn, <fail> fail)`
2. One line per check: `[PASS] Python 3.12.4 found at …`, `[WARN] No headless browser library …`
3. A `Next actions` section only when something is `warn` or `fail`, with copy-pastable commands.
4. With `--json`: an object with `status`, `counts`, `checks[]` (`name`, `status`, `message`, optional `fix`) and `timestamp`.

## Rules

- Read-only: no file changes, no package installs, no network calls beyond what a check strictly needs.
- If a command fails unexpectedly, capture stderr and continue with the remaining checks.
- Never mark a check `pass` unless it was verified in this run.
