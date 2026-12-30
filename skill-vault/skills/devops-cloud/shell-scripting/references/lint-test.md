# Lint, format and test

## Quality chain

```bash
bash -n script.sh                          # syntax (sh -n for POSIX)
shellcheck -x script.sh                    # static analysis, follow sourced files
shfmt -d -i 2 -ci -bn script.sh            # formatting diff (-w to write)
bats test/                                 # tests
# POSIX scripts additionally:
shellcheck -s sh script.sh && checkbashisms script.sh && dash -n script.sh
```

Order matters: syntax, then lint, then format, then tests. Run the same commands locally, in a pre-commit hook and in CI. When a tool is missing, report that check as not verified.

Install (open source): `shellcheck` and `shfmt` from the OS package manager or their release binaries, `bats-core` from the package manager or its git repository (`./install.sh /usr/local`), `checkbashisms` from the `devscripts` package.

## shellcheck

### Configuration

`.shellcheckrc` at the repo root (also read from parent directories):

```
# Target dialect when the shebang is missing or ambiguous
shell=bash
# Follow `source` statements; resolve paths relative to the script
external-sources=true
source-path=SCRIPTDIR
# Optional checks worth enabling
enable=require-variable-braces
enable=check-unassigned-uppercase
enable=avoid-nullary-conditions
# Project-wide disables need a reason
# SC1091: generated file not present at lint time
disable=SC1091
```

`SHELLCHECK_OPTS` passes default flags through the environment (for example `SHELLCHECK_OPTS='-S warning'`). Useful flags: `-x` (follow sources), `-s sh|bash|dash|ksh`, `-S error|warning|info|style` (minimum severity), `-f gcc|json|checkstyle|diff|quiet`, `-e SC2086` (exclude), `-o all` (enable all optional checks).

### Suppressions

```bash
# shellcheck disable=SC2034  # read by the sourcing script
CONFIG_VERSION=3

# shellcheck source=lib/common.sh
source "$SCRIPT_DIR/lib/common.sh"
```

A directive applies to the next command (or the whole file when placed before the first command). Every suppression carries a reason; fix the code instead when the warning is valid.

### Codes seen most often

| Code | Problem | Fix |
|---|---|---|
| SC2086 | unquoted variable, splits and globs | `"$var"` |
| SC2046 | unquoted command substitution | `"$(cmd)"` or read into an array |
| SC2068 | unquoted array expansion | `"${arr[@]}"` |
| SC2128 | array referenced without index | `"${arr[@]}"` or `"${arr[0]}"` |
| SC2155 | declare and assign together masks the exit code | `local x; x=$(cmd)` |
| SC2164 | `cd` without failure handling | `cd -- "$d" || exit` |
| SC2181 | checking `$?` after the fact | `if cmd; then` |
| SC2015 | `a && b || c` is not if-then-else | use `if` |
| SC2016 | expansion inside single quotes | double quotes, or intentional (suppress with reason) |
| SC2034 | variable assigned but unused | remove, export, or suppress for sourced config |
| SC2044 / SC2045 | looping over `find` or `ls` output | `find -print0` with `read -d ''`, or globs |
| SC2002 | useless `cat` | redirect the file |
| SC2009 | `ps | grep` | `pgrep` |
| SC1091 | sourced file not followed | `-x` and `source-path`, or a `# shellcheck source=` directive |
| SC3xxx | bash feature in a `sh` script (for example SC3043 `local`, SC3010 `[[`) | POSIX replacement, or switch the shebang to bash |

### Linting many files

```bash
# NUL-safe, parallel, fails if any file fails
find . -type f \( -name '*.sh' -o -name '*.bash' \) -not -path './node_modules/*' -print0 \
  | xargs -0 -P 4 -n 20 shellcheck -x
# Scripts without an extension: select by shebang
grep -rlE '^#!(/usr/bin/env |/bin/)(ba)?sh' --include='*' bin/ | xargs shellcheck -x
```

## shfmt

`shfmt -i 2 -ci -bn -sr` is a common style: 2-space indent, indented `case` items, binary operators at line start, space after redirects. `-d` shows a diff (CI), `-w` writes, `-ln posix` parses as POSIX sh, `-s` simplifies. An `.editorconfig` section can hold the same settings so editors and shfmt agree.

## Pre-commit and CI

Pre-commit hook (any framework) runs on staged shell files only:

```bash
#!/usr/bin/env bash
set -euo pipefail
files=()
while IFS= read -r -d '' f; do files+=("$f"); done \
  < <(git diff --cached --name-only --diff-filter=ACMR -z -- '*.sh' '*.bash')
((${#files[@]})) || exit 0
shellcheck -x "${files[@]}"
shfmt -d -i 2 -ci -bn "${files[@]}"
```

CI job (whatever the CI system): install pinned versions of shellcheck, shfmt and bats, then run `shellcheck -x`, `shfmt -d` and `bats --formatter tap test/`. For POSIX scripts, run the test suite in a Debian-based (dash) and an Alpine-based (ash) container. Writing the CI workflow file itself belongs to the CI pipelines method.

## bats

### Layout

```
bin/acme-setup               # script under test, ends with the main guard
test/
  acme-setup.bats
  test_helper/
    common.bash              # shared setup, stubs
    bats-support/            # optional helper libraries (git submodule or package)
    bats-assert/
  fixtures/
    config.expected
```

### Test file

```bash
#!/usr/bin/env bats

setup() {
  load 'test_helper/common'
  SCRIPT="$BATS_TEST_DIRNAME/../bin/acme-setup"
  # Source to unit-test functions; the main guard keeps init_shell (strict mode,
  # traps) and main from running, so bats keeps its own traps.
  source "$SCRIPT"
  TARGET="$BATS_TEST_TMPDIR/target"     # per-test temp dir, removed by bats
}

@test "--help exits 0 and prints usage" {
  run "$SCRIPT" --help
  [ "$status" -eq 0 ]
  [[ "$output" == *"Usage:"* ]]
}

@test "unknown option is a usage error (exit 2)" {
  run "$SCRIPT" --bogus
  [ "$status" -eq 2 ]
}

@test "dry-run changes nothing" {
  run "$SCRIPT" --dry-run "$TARGET"
  [ "$status" -eq 0 ]
  [[ "$output" == *"[dry-run] mkdir"* ]]
  [ ! -e "$TARGET" ]
}

@test "second run is a no-op" {
  "$SCRIPT" "$TARGET"
  run "$SCRIPT" "$TARGET"
  [ "$status" -eq 0 ]
  [[ "$output" != *"changed:"* ]]
}

@test "ensure_line appends once" {
  DRY_RUN=false
  ensure_line "$BATS_TEST_TMPDIR/f" "a=1"
  ensure_line "$BATS_TEST_TMPDIR/f" "a=1"
  [ "$(grep -c '^a=1$' "$BATS_TEST_TMPDIR/f")" -eq 1 ]
}

@test "fails cleanly when a dependency fails" {
  stub mkdir 1
  run "$SCRIPT" "$TARGET"
  [ "$status" -ne 0 ]
  [[ "$output" == *"exited with"* ]]
}
```

`run` captures `$status`, `$output` (stdout and stderr merged) and `${lines[@]}`. Since bats-core 1.5, `run --separate-stderr` fills `$stderr` separately and `run -1 cmd` asserts the exit status inline. Use `skip "reason"` inside a test when a tool is missing.

### Stubs through PATH

```bash
# test_helper/common.bash
stub() {          # stub NAME EXIT_CODE [OUTPUT]
  local name=$1 code=$2 out=${3:-}
  mkdir -p "$BATS_TEST_TMPDIR/stubs"
  printf '#!/usr/bin/env bash\nprintf "%%s\\n" %q\nexit %d\n' "$out" "$code" >"$BATS_TEST_TMPDIR/stubs/$name"
  chmod +x "$BATS_TEST_TMPDIR/stubs/$name"
  export PATH="$BATS_TEST_TMPDIR/stubs:$PATH"
}

record_calls() {  # record_calls NAME: stub that logs its arguments
  mkdir -p "$BATS_TEST_TMPDIR/stubs"
  printf '#!/usr/bin/env bash\nprintf "%%s\\n" "$*" >>"%s/%s.calls"\n' "$BATS_TEST_TMPDIR" "$1" >"$BATS_TEST_TMPDIR/stubs/$1"
  chmod +x "$BATS_TEST_TMPDIR/stubs/$1"
  export PATH="$BATS_TEST_TMPDIR/stubs:$PATH"
}
```

Stub network and destructive commands (`curl`, `ssh`, `kubectl`, `rm` on real paths) in every test; assert on the recorded calls instead of on real side effects.

### Practices

- One behavior per test, named as a sentence.
- Never let a sourced script install `set -e`, `set -u` or EXIT/ERR traps at file level: they replace the bats traps and break failure reporting. Install them from the main guard (the skeleton's `init_shell`).
- Cover success, each documented failure exit code, `--dry-run`, and a second run (idempotency).
- Use `BATS_TEST_TMPDIR` (per test) or `BATS_FILE_TMPDIR` (per file) instead of overriding `TMPDIR`.
- `setup_file` and `teardown_file` for expensive shared fixtures; keep tests independent of order.
- Fixtures under `test/fixtures/`, compared with `diff -u` so failures show the difference.
- Portability: run the suite with the script invoked through `bash`, `dash` (POSIX scripts) and on macOS when it is a target.
- `bats --formatter tap` for CI, `bats --jobs N` for parallel runs (needs GNU parallel).
