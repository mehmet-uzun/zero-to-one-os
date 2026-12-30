# POSIX sh

Use `#!/bin/sh` when the script must run where bash is missing or not the default: Alpine and BusyBox (`ash`), Debian and Ubuntu `/bin/sh` (`dash`), minimal containers, init and entrypoint scripts, embedded systems.

## Not available in POSIX sh

| Bash feature | POSIX replacement |
|---|---|
| Arrays, `+=`, associative arrays | positional parameters (`set -- a b c`), newline-delimited strings, `case` lookups |
| `[[ ... ]]`, `=~` | `[ ... ]` with quoted operands; `case` for pattern matching |
| `local` | not standardized, though dash, ash and bash accept it; otherwise prefix function variables (`_fn_var`) |
| `function name {` | `name() {` |
| `source file` | `. ./file` |
| `<(cmd)`, `>(cmd)` | temp file from `mktemp` or a pipe |
| `{1..10}` brace expansion | `i=1; while [ "$i" -le 10 ]; do ...; i=$((i + 1)); done` |
| `${var//a/b}`, `${var,,}`, `${var:0:3}` | `sed`, `tr`, `cut`; `${var#prefix}`, `${var%suffix}` are POSIX |
| `&>file` | `>file 2>&1` |
| `echo -e`, `echo -n` | `printf` |
| `$RANDOM`, `$EPOCHSECONDS` | `awk 'BEGIN{srand(); print int(rand()*32768)}'`, `date +%s` |
| `read -a`, `read -s`, `read -d` | `read -r`; hide input with `stty -echo` and restore it in a trap |
| `set -o pipefail` | only standardized in POSIX.1-2024 and missing in older dash and BusyBox; check each pipeline stage or write intermediate results to a file |
| `$'...'` quoting | `printf '\t'` into a variable |

`readonly`, `getopts`, `$(( ))`, `${var:-default}`, `${var:?msg}`, `${#var}`, `command -v`, `trap` and `printf` are POSIX.

## Header and error handling

```sh
#!/bin/sh
set -eu

tmp=""
cleanup() { [ -z "$tmp" ] || rm -f -- "$tmp"; }
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

tmp=$(mktemp) || exit 1

cd -- "$target" || exit 1
some_cmd || { printf 'some_cmd failed\n' >&2; exit 1; }
```

`set -e` has the same blind spots as in bash, and `$LINENO` is not guaranteed in every shell, so check critical commands explicitly.

## Working without arrays

```sh
# positional parameters as the list
set -- "alpha one" "beta" "gamma"
for item do
  printf '%s\n' "$item"
done

# newline-delimited list
items=$(printf '%s\n' "a b" "c")
printf '%s\n' "$items" | while IFS= read -r item; do
  printf '[%s]\n' "$item"      # note: runs in a subshell, variables set here are lost
done

# delimiter split, restoring IFS
old_ifs=$IFS
IFS=:
set -- $PATH                   # intentional splitting; disable globbing first with set -f
IFS=$old_ifs
```

## Conditionals and patterns

```sh
[ -f "$file" ] && [ -r "$file" ]
[ "$a" = "$b" ]                # = not ==
[ "$n" -lt 10 ]
[ -z "${VAR:-}" ]

case $value in
  *[!0-9]* | '') printf 'not a number\n' >&2; exit 2 ;;
esac

case $answer in
  [Yy] | [Yy][Ee][Ss]) proceed ;;
  *) exit 0 ;;
esac
```

## Option parsing

```sh
dry_run=false
verbose=false
while getopts 'nvo:h' opt; do
  case $opt in
    n) dry_run=true ;;
    v) verbose=true ;;
    o) output=$OPTARG ;;
    h) usage; exit 0 ;;
    *) usage >&2; exit 2 ;;
  esac
done
shift $((OPTIND - 1))
```

`getopts` has no long options; for `--dry-run` style flags use a `while [ $# -gt 0 ]; do case $1 in ...` loop as in bash.

## Dry-run without arrays

```sh
run() {
  if [ "$dry_run" = true ]; then
    printf '[dry-run]' >&2
    for arg do printf " '%s'" "$(printf '%s' "$arg" | sed "s/'/'\\\\''/g")" >&2; done
    printf '\n' >&2
    return 0
  fi
  "$@"
}
```

## Hidden input

```sh
printf 'Token: ' >&2
stty -echo
trap 'stty echo' EXIT INT TERM
IFS= read -r token
stty echo
printf '\n' >&2
```

## Testing portability

- Static: `shellcheck -s sh script.sh`, `checkbashisms script.sh` (from devscripts), `shfmt -ln posix -d script.sh`.
- Run the same tests under several shells: `dash`, `busybox sh` (Alpine image), `bash --posix`, optionally `yash` for strict conformance.
- Syntax only: `sh -n script.sh`, `dash -n script.sh`.
- In CI use two container images, one Debian-based (dash) and one Alpine-based (ash).

## Converting a bash script to POSIX sh

1. Run `checkbashisms` and `shellcheck -s sh`; list every finding.
2. Replace arrays with positional parameters or delimited strings, `[[` with `[` or `case`, `local` with prefixed names if the target shells lack it, `<()` with temp files.
3. Replace bash parameter expansions with `sed`, `tr`, `cut` or POSIX `#`/`%` expansions.
4. Convert one function at a time and run the test suite under `dash` after each step.
5. Document remaining limitations (no pipefail, subshell loops) in the script header.
