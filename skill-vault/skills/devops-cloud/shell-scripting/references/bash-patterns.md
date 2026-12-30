# Bash patterns

Snippets assume `#!/usr/bin/env bash` and the strict-mode header below. Features that need a newer bash are marked; macOS ships bash 3.2 as `/bin/bash`.

## Strict mode

```bash
#!/usr/bin/env bash
set -Eeuo pipefail
if ((BASH_VERSINFO[0] > 4 || (BASH_VERSINFO[0] == 4 && BASH_VERSINFO[1] >= 4))); then
  shopt -s inherit_errexit   # command substitutions inherit set -e (4.4+)
fi
```

| Flag | Effect | Caveat |
|---|---|---|
| `-e` | exit when a command fails | ignored in `if`, `while`, `until`, `!`, left side of `&&`/`||`, and in functions called from those |
| `-E` | ERR trap is inherited by functions, substitutions and subshells | without it the ERR trap only fires at top level |
| `-u` | unset variable is an error | use `${VAR:-}` for optional variables; empty arrays fail before bash 4.4 |
| `-o pipefail` | a pipeline fails if any stage fails | early-exit readers (`head`, `grep -q`) can surface SIGPIPE as exit 141 |

`IFS=$'\n\t'` is a common addition. It stops splitting on spaces but makes `"$*"` join with newlines and changes `read` behavior; quoting every expansion is the actual fix, so prefer default IFS plus shellcheck.

## Masked failures

```bash
local out=$(cmd)          # status of cmd is lost (local returns 0)
local out; out=$(cmd)     # correct: failure propagates

if ! out=$(cmd 2>&1); then
  error "cmd failed: $out"
  return 1
fi

count=$(grep -c pattern file || true)   # grep exits 1 on zero matches
```

## Error trap and cleanup

```bash
on_error() {
  local rc=$1 line=$2 cmd=$3 i
  printf 'ERROR line %s: %s exited %s\n' "$line" "$cmd" "$rc" >&2
  for ((i = 1; i < ${#FUNCNAME[@]} - 1; i++)); do
    printf '  in %s() called from line %s\n' "${FUNCNAME[i]}" "${BASH_LINENO[i]}" >&2
  done
}
trap 'on_error "$?" "$LINENO" "$BASH_COMMAND"' ERR

TMP_DIR=""
cleanup() { [[ -z "$TMP_DIR" ]] || rm -rf -- "$TMP_DIR"; }
trap cleanup EXIT
trap 'exit 130' INT    # EXIT trap still runs
trap 'exit 143' TERM
```

Create temp resources after the trap is set and with an explicit template; recent macOS `mktemp -d` without a template can ignore `TMPDIR`:

```bash
TMP_DIR=$(mktemp -d "${TMPDIR:-/tmp}/${0##*/}.XXXXXX")
```

## Argument parsing

Long options with `--opt value` and `--opt=value`, `--` terminator, usage on stderr with exit 2 for usage errors:

```bash
OUTPUT=""; JOBS=4; DRY_RUN=false
while (($# > 0)); do
  case "$1" in
    -o | --output) OUTPUT=${2:?--output needs a value}; shift ;;
    --output=*) OUTPUT=${1#*=} ;;
    -j | --jobs) JOBS=${2:?--jobs needs a value}; shift ;;
    -n | --dry-run) DRY_RUN=true ;;
    -h | --help) usage; exit 0 ;;
    --) shift; break ;;
    -*) printf 'unknown option: %s\n' "$1" >&2; usage >&2; exit 2 ;;
    *) break ;;
  esac
  shift
done
[[ "$JOBS" =~ ^[1-9][0-9]*$ ]] || { printf 'jobs must be a positive integer\n' >&2; exit 2; }
```

Short-option-only scripts can use `getopts` (POSIX). Document exit codes in the header: `0` ok, `1` runtime error, `2` usage error, specific codes for specific failures (for example `3` missing dependency).

## Logging

Diagnostics go to stderr, data to stdout, so pipelines stay clean.

```bash
log() { local lvl=$1; shift; printf '%s %-5s %s\n' "$(date '+%Y-%m-%dT%H:%M:%S%z')" "$lvl" "$*" >&2; }
info() { log INFO "$@"; }
warn() { log WARN "$@"; }
error() { log ERROR "$@"; }
debug() { [[ "${VERBOSE:-false}" != true ]] || log DEBUG "$@"; }
```

Optional extras: JSON lines for log shippers (`jq -cn --arg msg "$*" --arg lvl "$lvl" '{ts: now|todate, level: $lvl, msg: $msg}'`), `logger -t "$SCRIPT_NAME" -p user.info "$*"` for syslog, a run ID (`RUN_ID=${RUN_ID:-$(date +%s)-$$}`) on every line to correlate multi-script workflows.

## Dry-run

```bash
run() {
  if [[ "$DRY_RUN" == true ]]; then
    printf '[dry-run]' >&2; printf ' %q' "$@" >&2; printf '\n' >&2
    return 0
  fi
  "$@"
}
run cp -- "$src" "$dst"
run chown -- "$owner" "$dst"
```

`printf %q` shows exactly what would run, including spaces and quotes (bash 4.4+ also has `${var@Q}`). Steps that write through redirection (`>file`) cannot go through `run`; give them an explicit dry-run branch, as `ensure_line` and `atomic_write` do in the skeleton.

## Idempotent helpers

Each helper checks the desired state first and only acts when it does not hold:

```bash
ensure_dir() { [[ -d "$1" ]] || run mkdir -p -- "$1"; }

ensure_line() {   # append once
  local file=$1 line=$2
  [[ -f "$file" ]] && grep -qxF -- "$line" "$file" && return 0
  if [[ "$DRY_RUN" == true ]]; then printf '[dry-run] append to %q\n' "$file" >&2; return 0; fi
  printf '%s\n' "$line" >>"$file"
}

ensure_symlink() {  # link -> target, replace only our own stale link
  local target=$1 link=$2
  if [[ -L "$link" && "$(readlink -- "$link")" == "$target" ]]; then return 0; fi
  if [[ -e "$link" && ! -L "$link" ]]; then error "$link exists and is not a symlink"; return 1; fi
  run ln -sfn -- "$target" "$link"
}

ensure_cmd() {      # install only if missing; package manager varies per OS
  command -v "$1" >/dev/null 2>&1 && return 0
  run "${INSTALL_CMD[@]}" "$2"
}
```

Prefer declarative tools that are idempotent by design (`mkdir -p`, `ln -sfn`, `install -d -m 0750`, `useradd` guarded by `id -u`), and verify after acting.

## Atomic writes

```bash
atomic_write() {      # atomic_write TARGET < content
  local target=$1 tmp
  tmp=$(mktemp "${target}.tmp.XXXXXX")   # same directory: rename is atomic
  if ! cat >"$tmp"; then rm -f -- "$tmp"; return 1; fi
  chmod --reference="$target" "$tmp" 2>/dev/null || true   # GNU only; set mode explicitly on BSD
  mv -f -- "$tmp" "$target"
}
```

A temp file in `/tmp` followed by `mv` across filesystems is a copy, not an atomic rename.

## Files and NUL safety

```bash
while IFS= read -r -d '' f; do
  process "$f"
done < <(find "$dir" -type f -name '*.log' -print0)

readarray -d '' files < <(find . -type f -print0)        # bash 4.4+
find . -type f -print0 | xargs -0 -r -n 1 gzip           # -r is GNU; BSD xargs skips empty input by default

for f in "$dir"/*.txt; do [[ -e "$f" ]] || continue; done   # unmatched glob stays literal
```

Never parse `ls`. Use `${path##*/}` (basename), `${path%/*}` (dirname), `${file%.sh}` (strip suffix), `${text//old/new}` (replace) instead of external commands.

## Processes, signals and timeouts

```bash
PIDS=()
cleanup_children() {
  local pid
  for pid in "${PIDS[@]+"${PIDS[@]}"}"; do kill -TERM "$pid" 2>/dev/null || true; done
  wait 2>/dev/null || true
}
trap cleanup_children EXIT

worker a & PIDS+=("$!")
worker b & PIDS+=("$!")
for pid in "${PIDS[@]}"; do wait "$pid" || die "worker $pid failed"; done   # collect each status
```

- `wait` without arguments returns 0 even if jobs failed; wait per PID to collect status. `wait -n` (bash 4.3+) waits for the next job.
- Wrap network and external calls: `timeout 30 curl --fail --silent --show-error --max-time 25 "$url"`. `timeout` is GNU coreutils; on macOS it is `gtimeout` from coreutils or absent, so check with `command -v`.
- Bounded parallelism: `xargs -0 -P 4 -n 1 cmd` or `parallel`.

## Input validation and safety

```bash
: "${API_BASE:?API_BASE must be set}"
[[ "$count" =~ ^[0-9]+$ ]] || die "count must be numeric"
case "$env" in dev | staging | prod) ;; *) die "unknown env: $env" ;; esac

cmd=(rsync -a --delete -- "$src/" "$dst/")   # build commands as arrays
"${cmd[@]}"

rm -rf -- "${build_dir:?}/"*                  # refuses to run with empty build_dir
(umask 077 && printf '%s\n' "$token" >"$secret_file")
```

- No `eval` on anything derived from input; arrays and `case` cover dynamic commands.
- Resolve and check paths before destructive operations: refuse `/`, `$HOME` and paths outside the intended root.
- Verify downloaded scripts or binaries against a pinned checksum (`sha256sum -c` or `shasum -a 256 -c`) before running them.
- Run as the least-privileged user; call `sudo` only on the specific command that needs it.

## GNU vs BSD tools

| Task | GNU (Linux) | BSD (macOS) | Portable choice |
|---|---|---|---|
| In-place edit | `sed -i 's/a/b/' f` | `sed -i '' 's/a/b/' f` | `sed 's/a/b/' f >f.tmp && mv f.tmp f`, or `perl -pi -e` |
| Extended regex | `sed -E` (and `-r`) | `sed -E` | `sed -E` |
| Date from epoch | `date -d @1700000000` | `date -r 1700000000` | branch on `uname -s` |
| ISO timestamp | `date -Is` | `date +%Y-%m-%dT%H:%M:%S%z` | the explicit format |
| File mtime | `stat -c %Y f` | `stat -f %m f` | wrapper function |
| File mode | `stat -c %a f` | `stat -f %Lp f` | wrapper function |
| Canonical path | `readlink -f p` | `realpath p` (macOS 13+) | `cd -P -- "$(dirname -- "$p")" && pwd -P` |
| Perl regex in grep | `grep -P` | not available | `grep -E` |
| Empty-input xargs | `xargs -r` | default behavior | guard with a count check |
| Temp dir | `mktemp -d` uses `TMPDIR` | `mktemp -d` can ignore `TMPDIR` (seen on recent macOS) | `mktemp -d "${TMPDIR:-/tmp}/name.XXXXXX"` |
| Base64 decode | `base64 -d` | `base64 -d` (older: `-D`) | `base64 -d`, test on target |
| Timeout | `timeout 10 cmd` | needs coreutils (`gtimeout`) | detect with `command -v` |
| Number of CPUs | `nproc` | `sysctl -n hw.ncpu` | `getconf _NPROCESSORS_ONLN` |

```bash
case "$(uname -s)" in
  Linux*) file_mtime() { stat -c %Y -- "$1"; } ;;
  Darwin* | *BSD) file_mtime() { stat -f %m -- "$1"; } ;;
  *) die "unsupported OS: $(uname -s)" ;;
esac
```

## Script directory and sourcing

```bash
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
# shellcheck source=lib/common.sh
source "$SCRIPT_DIR/lib/common.sh"

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
  init_shell        # set -Eeuo pipefail and traps, only when executed
  main "$@"
fi                  # sourcing (tests) defines functions without side effects
```

## Single-command install pattern

For scripts that install or link a tool onto a machine:

1. One entry point (`./install.sh`), no prerequisites beyond what it checks itself with `command -v`.
2. `--dry-run` prints every change; the default run is safe to repeat (links with `ln -sfn`, config upserts, version checks before downloads).
3. Back up anything it replaces (`file.bak.<timestamp>`) and record every change in a manifest (`~/.local/state/<tool>/install-manifest`).
4. Post-install verification: run the installed command (`<tool> --version`), check links resolve, check permissions.
5. Print the undo commands at the end (or ship `./install.sh --uninstall` that replays the manifest in reverse).

The skeleton's `add_undo` and `print_summary` implement steps 2 and 5.

## Version-gated bash features

| Feature | Since | 3.2 fallback |
|---|---|---|
| Associative arrays `declare -A` | 4.0 | `case` lookup or parallel arrays |
| `mapfile` / `readarray` | 4.0 (`-d` in 4.4) | `while IFS= read -r line; do arr+=("$line"); done` |
| `${var,,}` / `${var^^}` | 4.0 | `tr '[:upper:]' '[:lower:]'` |
| `wait -n` | 4.3 | poll with `kill -0` |
| `declare -n` nameref | 4.3 | `printf -v "$name"` |
| `${var@Q}`, `inherit_errexit`, empty array under `set -u` | 4.4 | `printf %q`, explicit checks, `"${a[@]+"${a[@]}"}"` |
| `EPOCHSECONDS`, `EPOCHREALTIME` | 5.0 | `date +%s` |

Gate with `((BASH_VERSINFO[0] >= 5))` or fail early with a clear message when the script requires a newer bash.

## Performance

- Avoid subshells and external commands inside loops; use parameter expansion and `[[ ]]`.
- Read large files line by line with `while read`, not `for x in $(cat f)`.
- Batch: one `sed` with several `-e` expressions, one `find -exec ... +`.
- Store repeated command output in a variable once.
- `$(( ))` arithmetic instead of `expr`.
