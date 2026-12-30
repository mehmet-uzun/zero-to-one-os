#!/usr/bin/env bash
#
# acme-setup: <one-line purpose of the script>
#
# Usage:    acme-setup [options] <target-dir>
# Requires: bash 3.2+ (4.4+ recommended), mktemp, grep
# Env:      ACME_OWNER  optional owner written to the config (default: current user)
# Exit:     0 ok, 1 runtime error, 2 usage error, 3 missing dependency
#
# Skeleton from the shell-scripting method. Keep the library section, replace
# the "Script logic" section. Every state-changing command goes through `run`
# (or an ensure_* helper) so --dry-run stays truthful.
#
# Strict mode and traps are installed by init_shell from the main guard at the
# bottom, so a test framework can source this file without losing its own traps.

readonly SCRIPT_NAME="${0##*/}"
readonly VERSION="0.1.0"

DRY_RUN=false
VERBOSE=false
TMP_DIR=""
UNDO=()     # human-readable undo commands for changes made in this run
TARGET=""

# ---------------------------------------------------------------------------
# Library: logging, traps, argument parsing, run wrapper, idempotent helpers
# ---------------------------------------------------------------------------

log() {
  local level=$1
  shift
  printf '%s %-5s %s\n' "$(date '+%Y-%m-%dT%H:%M:%S%z')" "$level" "$*" >&2
}
info() { log INFO "$@"; }
warn() { log WARN "$@"; }
error() { log ERROR "$@"; }
debug() { if [[ "$VERBOSE" == true ]]; then log DEBUG "$@"; fi; }
die() {
  error "$*"
  exit 1
}

on_error() {
  local rc=$1 line=$2 cmd=$3 i
  error "line ${line}: '${cmd}' exited with ${rc}"
  # Call chain, innermost first: function name and the line it was called from.
  for ((i = 1; i < ${#FUNCNAME[@]} - 1; i++)); do
    error "  in ${FUNCNAME[i]}() called from line ${BASH_LINENO[i]}"
  done
}

# changed TEXT: log a state change, worded as "would change" in dry-run.
changed() {
  if [[ "$DRY_RUN" == true ]]; then
    info "would change: $*"
  else
    info "changed: $*"
  fi
}

cleanup() {
  if [[ -n "$TMP_DIR" && -d "$TMP_DIR" ]]; then
    rm -rf -- "$TMP_DIR"
  fi
}

init_shell() {
  set -Eeuo pipefail
  if ((BASH_VERSINFO[0] > 4 || (BASH_VERSINFO[0] == 4 && BASH_VERSINFO[1] >= 4))); then
    shopt -s inherit_errexit
  fi
  trap 'on_error "$?" "$LINENO" "$BASH_COMMAND"' ERR
  trap cleanup EXIT
  trap 'exit 130' INT
  trap 'exit 143' TERM
}

usage() {
  cat <<EOF
Usage: ${SCRIPT_NAME} [options] <target-dir>

Prepare <target-dir> for Acme: create the cache directory and ensure the
config file contains the default settings. Safe to run repeatedly.

Options:
  -n, --dry-run   Print the commands that would change state; change nothing
  -v, --verbose   Debug logging
      --trace     Shell trace (set -x); do not use while handling secrets
  -h, --help      Show this help and exit
      --version   Show version and exit

Examples:
  ${SCRIPT_NAME} --dry-run ./data
  ACME_OWNER=ops ${SCRIPT_NAME} ./data
EOF
}

usage_error() {
  error "$*"
  usage >&2
  exit 2
}

parse_args() {
  while (($# > 0)); do
    case "$1" in
      -n | --dry-run) DRY_RUN=true ;;
      -v | --verbose) VERBOSE=true ;;
      --trace)
        export PS4='+ ${BASH_SOURCE##*/}:${LINENO}: '
        set -x
        ;;
      -h | --help)
        usage
        exit 0
        ;;
      --version)
        printf '%s %s\n' "$SCRIPT_NAME" "$VERSION"
        exit 0
        ;;
      --)
        shift
        break
        ;;
      -*) usage_error "unknown option: $1" ;;
      *) break ;;
    esac
    shift
  done
  (($# == 1)) || usage_error "expected exactly one <target-dir>, got $#"
  TARGET=$1
}

require_cmds() {
  local missing=() c
  for c in "$@"; do
    command -v "$c" >/dev/null 2>&1 || missing+=("$c")
  done
  if ((${#missing[@]} > 0)); then
    error "missing required commands: ${missing[*]}"
    exit 3
  fi
}

# run CMD [ARGS...]: execute, or print the shell-quoted command in dry-run.
run() {
  if [[ "$DRY_RUN" == true ]]; then
    printf '[dry-run]' >&2
    printf ' %q' "$@" >&2
    printf '\n' >&2
    return 0
  fi
  debug "exec: $*"
  "$@"
}

# add_undo CMD [ARGS...]: remember a shell-quoted undo command for the summary.
add_undo() {
  local quoted
  quoted=$(printf ' %q' "$@")
  UNDO+=("${quoted# }")
}

# add_undo_note TEXT: remember a manual undo step that is not a single command.
add_undo_note() { UNDO+=("# $*"); }

ensure_dir() {
  local dir=${1:?ensure_dir: path required}
  if [[ -d "$dir" ]]; then
    info "already: directory $dir"
    return 0
  fi
  run mkdir -p -- "$dir"
  [[ "$DRY_RUN" == true ]] || add_undo rmdir -- "$dir"
  changed "create directory $dir"
}

# ensure_line FILE LINE: append LINE to FILE unless an identical line exists.
ensure_line() {
  local file=${1:?ensure_line: file required} line=${2:?ensure_line: line required}
  if [[ -f "$file" ]] && grep -qxF -- "$line" "$file"; then
    info "already: '$line' in $file"
    return 0
  fi
  if [[ "$DRY_RUN" == true ]]; then
    printf '[dry-run] append to %q: %q\n' "$file" "$line" >&2
  else
    if [[ -e "$file" ]]; then
      add_undo_note "remove the line '$line' from $file"
    else
      add_undo rm -f -- "$file"
    fi
    printf '%s\n' "$line" >>"$file"
  fi
  changed "append '$line' to $file"
}

# atomic_write TARGET < content: replace TARGET in one rename (same directory).
atomic_write() {
  local target=${1:?atomic_write: target required} tmp
  if [[ "$DRY_RUN" == true ]]; then
    cat >/dev/null
    printf '[dry-run] write %q\n' "$target" >&2
    return 0
  fi
  tmp=$(mktemp "${target}.tmp.XXXXXX")
  if ! cat >"$tmp"; then
    rm -f -- "$tmp"
    return 1
  fi
  mv -f -- "$tmp" "$target"
}

print_summary() {
  if [[ "$DRY_RUN" == true ]]; then
    info "dry-run finished: nothing was changed"
    return 0
  fi
  if ((${#UNDO[@]} == 0)); then
    info "nothing to change: target already in the desired state"
    return 0
  fi
  info "done; to undo this run (newest first):"
  local i
  for ((i = ${#UNDO[@]} - 1; i >= 0; i--)); do
    printf '  %s\n' "${UNDO[i]}" >&2
  done
}

# ---------------------------------------------------------------------------
# Script logic: replace with the real steps (check, act, verify)
# ---------------------------------------------------------------------------

verify() {
  [[ "$DRY_RUN" == true ]] && return 0
  [[ -d "$TARGET/cache" ]] || die "verify: $TARGET/cache missing"
  grep -qxF -- "debug=false" "$TARGET/config" || die "verify: config line missing"
  info "verified: target is in the desired state"
}

main() {
  parse_args "$@"
  require_cmds mktemp grep
  TMP_DIR=$(mktemp -d "${TMPDIR:-/tmp}/${SCRIPT_NAME}.XXXXXX")
  local owner=${ACME_OWNER:-${USER:-unknown}}
  [[ "$owner" =~ ^[A-Za-z0-9._-]+$ ]] || usage_error "ACME_OWNER has invalid characters"

  ensure_dir "$TARGET"
  ensure_dir "$TARGET/cache"
  ensure_line "$TARGET/config" "debug=false"
  ensure_line "$TARGET/config" "owner=${owner}"

  verify
  print_summary
}

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
  init_shell
  main "$@"
fi
