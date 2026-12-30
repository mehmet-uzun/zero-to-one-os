---
name: shell-scripting
description: "Write or review bash and POSIX sh scripts: strict mode, traps, idempotent runs with dry-run, shellcheck lint, bats tests; interactive bash setup wizard for human-only steps; .env.example and env var validation. Türkçe: bash betiği, kabuk betiği sertleştirme, kurulum sihirbazı, env doğrulama."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Shell scripting

Write operational shell scripts (bash or POSIX sh) that fail loudly, clean up after themselves, are safe to re-run, can be previewed with `--dry-run`, pass static analysis and have tests; generate interactive bash wizards for steps only a human can do; inventory and validate the environment variables a codebase needs.

Bundled files (`references/...`, `scripts/...`, `assets/...`) are relative to the directory that contains this SKILL.md, not to the project being worked on. Run bundled scripts with that directory as prefix, for example `python3 <this directory>/scripts/env_check.py --help`.

## When to use

- Writing a new bash or POSIX sh script: ops task, CI step, install or setup script, backup, file shuffling, glue between CLIs.
- Reviewing or hardening an existing script: quoting, error handling, cleanup, portability, injection risks.
- Making a script idempotent and previewable, including a single-command install script with verification and an undo hint.
- Adding shellcheck, shfmt and bats tests to scripts, or converting a bash script to POSIX sh for dash, BusyBox or Alpine.
- Generating an executable bash wizard that walks a human through dashboards, credentials, CI secrets or a one-off cutover.
- Listing the env vars a codebase reads, writing `.env.example`, validating `.env` files against it, diffing environments, finding dead variables.

## When not to use

- The logic needs real data structures, more than about 200 lines of branching, JSON beyond simple `jq`, or typed errors: write it in Python or Go and keep shell as the thin launcher.
- Windows PowerShell scripts.
- CI workflow YAML itself (use the CI pipelines method), Dockerfiles (container images method), systemd units, SSH or firewall hardening (server administration method).
- A written runbook or SOP document: use the runbook method; this method produces the executable wizard script.
- A leaked secret, key rotation or a secrets manager rollout: use the secrets management method.
- Full local dev environment setup (version managers, devcontainer): use the dev environment setup method.

## Steps

1. **Fix dialect and targets first.** Choose `#!/usr/bin/env bash` (bash 4.4+ recommended) or `#!/bin/sh` (POSIX: Alpine, BusyBox, minimal containers, init scripts). Write down target OSes, because GNU and BSD tools differ (`sed -i`, `date`, `stat`, `readlink -f`). macOS ships bash 3.2 as `/bin/bash`: either check the version at start or stay in the 3.2-compatible subset noted in the skeleton.
2. **Start from the skeleton.** Copy [assets/script-template.sh](assets/script-template.sh): strict mode, ERR and EXIT traps, `--help`, `--dry-run`, `--verbose`, `--trace`, stderr logging, a `run` wrapper for every state-changing command, dependency check, `ensure_*` helpers, undo hints, and a `main` guard that also installs strict mode and traps, so tests can source the file safely. For POSIX sh follow [references/posix-sh.md](references/posix-sh.md).
3. **Apply the defensive rules.** Quote every expansion. Build commands in arrays, never with `eval`. Put `--` before path arguments. Require inputs with `: "${VAR:?message}"` and guard deletes with `${dir:?}`. Create temp files with `mktemp` and remove them in an EXIT trap. Iterate files NUL-safely (`find -print0` with `read -r -d ''`). Use `printf` instead of `echo`, `local` and `readonly`, `command -v` for dependencies, `timeout` around network calls, an allowlist or regex for every external input, and `umask 077` before writing secrets. Declare and assign separately (`local out; out=$(cmd)`) so failures are not masked. Details and snippets: [references/bash-patterns.md](references/bash-patterns.md).
4. **Make it idempotent and previewable.** Every mutating step is check, act, verify: skip when the target state already holds, log "already" or "changed". Route every mutation through `run` so `--dry-run` prints the exact shell-quoted command and changes nothing. Write files atomically (temp file in the same directory, then `mv`). For install scripts follow the single-command pattern: one entry point, `--dry-run`, post-install verification, and a printed undo command per change.
5. **Handle portability explicitly.** Branch on `uname -s` only where tools differ; keep a small wrapper per difference (`sed_inplace`, `file_mtime`). Check the GNU and BSD table in [references/bash-patterns.md](references/bash-patterns.md#gnu-vs-bsd-tools).
6. **Lint and format.** `shellcheck -x script.sh` (`-s sh` for POSIX) with zero findings, or each suppression inline with a reason. `shfmt -d -i 2 -ci -bn script.sh`. For POSIX also `checkbashisms` and a run under `dash`. Config and code table: [references/lint-test.md](references/lint-test.md).
7. **Test with bats.** Source the script (the `main` guard keeps it from running), unit-test functions, stub external commands through a `PATH` directory, use `BATS_TEST_TMPDIR`, and cover error paths, `--dry-run` output and a second (idempotent) run. Patterns: [references/lint-test.md](references/lint-test.md#bats).
8. **Wizard mode, for steps only a human can do.** Scope stages and captured values from the repo (env templates, compose files, CI `secrets.*` and `vars.*` references), confirm the stage list with the user, map each stage to concrete clicks or commands, then copy [assets/wizard-template.sh](assets/wizard-template.sh) and author only the stages below the marker. Do not run it end to end yourself. Full procedure: [references/setup-wizard.md](references/setup-wizard.md).
9. **Env inventory and validation.** `python3 scripts/env_check.py scan --root .` lists every variable the code and CI reference. Write `.env.example` grouped by purpose with annotation comments and placeholders, never real values. Validate each env file with `env_check.py validate`, diff environments with `env_check.py diff`, find dead or undefined variables with `env_check.py unused`, and add fail-fast validation at application startup. Format, rules and per-environment matrix: [references/env-inventory.md](references/env-inventory.md).

## Verification

- `bash -n script.sh` (or `sh -n`) passes; `shellcheck` is clean or every suppression has a reason. If a tool is not installed, report that check as "not verified" instead of skipping silently.
- `script.sh --help` exits 0; an unknown option exits 2 with usage on stderr.
- `script.sh --dry-run ...` against a scratch target changes nothing (compare a file listing or `git status` before and after) and prints every command it would run.
- Two real runs on a scratch target: the second reports only "already" and exits 0.
- Failure injection: stub one dependency to exit 1; the script exits non-zero, the ERR trap names the line and command, and the temp directory is gone.
- `bats test/` is green; for POSIX scripts `dash script.sh ...` behaves the same as `bash script.sh ...`.
- Wizard: `bash -n`, shellcheck, `TOTAL_STAGES` equals the number of `stage` calls, every captured value lands where the scope said, and every `set_secret` name matches a `secrets.*` reference in CI.
- Env: `python3 scripts/env_check.py validate --example .env.example .env` exits 0, and its output contains no secret value (grep the output for one known value).
- Support script: `python3 scripts/env_check.py --self-test` passes.

## Pitfalls

- **`set -e` is not error handling.** It is ignored inside `if`, `while`, `&&`, `||` and in functions called from those contexts; `local x=$(cmd)` hides the failure of `cmd`. Check critical commands explicitly.
- **`pipefail` with early-exit readers** (`head`, `grep -q`) can turn SIGPIPE into exit 141; read into a variable first or tolerate 141 deliberately.
- **`IFS=$'\n\t'`** stops space splitting but makes `"$*"` join with newlines; quoting is the real fix, so the skeleton keeps the default IFS.
- **Empty variables in destructive paths:** `rm -rf "$dir/"*` with an empty `dir` hits `/`. Use `"${dir:?}"`.
- **bash 3.2 (macOS default):** no `mapfile`, associative arrays, `${var@Q}`, `inherit_errexit` or `wait -n`; expanding an empty array under `set -u` fails before bash 4.4 (`"${arr[@]+"${arr[@]}"}"` works everywhere).
- **Secrets:** `read -r` echoes input (use `read -rs`); secrets passed as arguments show up in `ps` and shell history (pipe them through stdin); `set -x` prints them (disable tracing around secret handling).
- **`.env` files are not shell.** `source .env` executes code and quoting rules differ between loaders; parse instead of sourcing, keep comments on their own lines, quote values containing spaces or `#`.
- **Agent writes to env files:** a protected-path guard may deny writes to `.env`, and it should. The agent writes `.env.example`, `.env.sample` or `.env.template`; the real `.env` is written by the human running the wizard. If the guard also blocks the templates, ask the user to exempt those three names.
- **Running a wizard yourself** blocks on input and opens browsers; trace it statically.
- **`curl ... | sh`, `eval` on input, `sudo` inside scripts without need:** download to a file, verify a checksum, then run; request privileges only for the step that needs them.

## Requirements

- bash 4.4+ recommended (a 3.2-compatible subset is marked in the skeleton) or any POSIX sh.
- Optional, open source: `shellcheck`, `shfmt`, `bats-core` (with `bats-support` and `bats-assert`), `checkbashisms`, `dash`.
- Wizard mode: optional authenticated `gh` CLI to write CI secrets and variables; without it those steps are skipped and listed in the closing summary.
- `scripts/env_check.py`: Python 3.8+, standard library only. Run `python3 scripts/env_check.py --help`.

## References

- [references/bash-patterns.md](references/bash-patterns.md): strict mode, traps, temp files, argument parsing, logging, dry-run, idempotent helpers, atomic writes, NUL-safe loops, signals and background jobs, timeouts, input validation, GNU vs BSD table, single-command install pattern, version-gated bash features.
- [references/posix-sh.md](references/posix-sh.md): POSIX constraints, working without arrays, portable conditionals, `getopts`, traps, test shells, bash to sh migration.
- [references/lint-test.md](references/lint-test.md): shellcheck config and common codes, shfmt, pre-commit and CI commands, bats layout, stubbing, testing dry-run and idempotency.
- [references/setup-wizard.md](references/setup-wizard.md): wizard scoping, stage mapping, helper API, verification and hand-off.
- [references/env-inventory.md](references/env-inventory.md): access patterns per language, `.env.example` format and annotations, validation rules, environment diff, dead variables, per-environment rule matrix, startup validation.
- [assets/script-template.sh](assets/script-template.sh), [assets/wizard-template.sh](assets/wizard-template.sh), [scripts/env_check.py](scripts/env_check.py).
