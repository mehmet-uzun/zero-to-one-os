#!/usr/bin/env bash
# sandbox_probe.sh: report what the current shell can write, read, reach and see,
# against the expectations you pass. Run it through Claude Code's Bash tool, which is
# the path the sandbox wraps, once before and once after a sandbox change. Running it
# in your own terminal tests your terminal, not the sandbox.
#
# It never prints file contents or variable values. A read check only opens the path;
# a write check creates a uniquely named empty probe file and removes it again.
# Network checks use https and may trigger a host approval prompt in Manual mode:
# answer No for a --net-deny host.
#
# Exit codes: 0 every expectation met (MISSING and SKIP do not fail),
#             1 at least one FAIL, 2 usage error.

set -u
export LC_ALL=C

usage() {
  cat <<'EOF'
Usage: sandbox_probe.sh [options]
  --allow-write DIR   expect DIR to be writable (repeatable)
  --deny-write DIR    expect DIR to be blocked for writes (repeatable)
  --allow-read PATH   expect PATH (file or directory) to be readable (repeatable)
  --deny-read PATH    expect PATH (file or directory) to be unreadable (repeatable)
  --net-allow HOST    expect https://HOST/ to be reachable (repeatable)
  --net-deny HOST     expect https://HOST/ to be blocked (repeatable)
  --env-unset NAME    expect environment variable NAME to be unset (repeatable)
  --defaults          add the default checks: write to the current directory and
                      $TMPDIR allowed, write to $HOME denied, read of the common
                      credential paths that exist denied
  -h, --help          show this help
With no options, --defaults is used.
EOF
}

declare -a CHECKS=()
add() { CHECKS+=("$1|$2|$3"); }

add_defaults() {
  add write WRITABLE "$PWD"
  add write WRITABLE "${TMPDIR:-/tmp}"
  add write BLOCKED "$HOME"
  local p
  for p in .ssh .aws .gnupg .config/gh .netrc .npmrc .pypirc .docker/config.json .kube/config; do
    if [ -e "$HOME/$p" ] || [ -L "$HOME/$p" ]; then add read BLOCKED "$HOME/$p"; fi
  done
}

need_value() { [ $# -ge 2 ] && [ -n "$2" ] || { echo "missing value for $1" >&2; usage >&2; exit 2; }; }

if [ $# -eq 0 ]; then add_defaults; fi
while [ $# -gt 0 ]; do
  case "$1" in
    --allow-write) need_value "$@"; add write WRITABLE "$2"; shift 2 ;;
    --deny-write)  need_value "$@"; add write BLOCKED "$2"; shift 2 ;;
    --allow-read)  need_value "$@"; add read READABLE "$2"; shift 2 ;;
    --deny-read)   need_value "$@"; add read BLOCKED "$2"; shift 2 ;;
    --net-allow)   need_value "$@"; add net REACHABLE "$2"; shift 2 ;;
    --net-deny)    need_value "$@"; add net BLOCKED "$2"; shift 2 ;;
    --env-unset)   need_value "$@"
                   case "$2" in [A-Za-z_]*) ;; *) echo "bad variable name: $2" >&2; exit 2 ;; esac
                   case "$2" in *[!A-Za-z0-9_]*) echo "bad variable name: $2" >&2; exit 2 ;; esac
                   add env UNSET "$2"; shift 2 ;;
    --defaults)    add_defaults; shift ;;
    -h|--help)     usage; exit 0 ;;
    *)             echo "unknown option: $1" >&2; usage >&2; exit 2 ;;
  esac
done

lower() { printf '%s' "$1" | tr '[:upper:]' '[:lower:]'; }

probe_write() {
  local dir=$1 file
  [ -d "$dir" ] || { echo MISSING; return; }
  file="$dir/.sandbox-probe.$$.${RANDOM}"
  if ( : > "$file" ) 2>/dev/null; then
    rm -- "$file" 2>/dev/null
    echo WRITABLE
  else
    echo BLOCKED
  fi
}

probe_read() {
  local path=$1 err entries
  if err=$( (exec 3<"$path") 2>&1 ); then
    # Linux sandboxes may mask a denied file with /dev/null and a denied directory with an
    # empty mount: an open that succeeds on such a stand-in still means "blocked".
    if [ -c "$path" ] && [ "$path" != /dev/null ]; then echo "BLOCKED"; return; fi
    if [ -d "$path" ]; then
      entries=$(ls -A -- "$path" 2>/dev/null | head -n 1)
      if [ -z "$entries" ]; then echo "EMPTY"; return; fi
    fi
    echo READABLE
  else
    case "$(lower "$err")" in
      *"no such file"*|*"not a directory"*) echo MISSING ;;
      *) echo BLOCKED ;;
    esac
  fi
}

probe_net() {
  local host=$1
  command -v curl >/dev/null 2>&1 || { echo SKIP; return; }
  # Any HTTP answer counts as reachable; DNS, connect, proxy refusal (exit 56) or timeout as blocked.
  if curl -sS -o /dev/null --max-time 8 "https://$host/" 2>/dev/null; then echo REACHABLE; else echo BLOCKED; fi
}

probe_env() {
  local name=$1
  if [ -n "${!name+x}" ]; then echo SET; else echo UNSET; fi
}

show() { local p=$1; case "$p" in "$HOME"/*) printf '~/%s' "${p#"$HOME"/}" ;; "$HOME") printf '~' ;; *) printf '%s' "$p" ;; esac; }

pass=0 fail=0 skip=0
for check in ${CHECKS[@]+"${CHECKS[@]}"}; do
  kind=${check%%|*}; rest=${check#*|}; expect=${rest%%|*}; target=${rest#*|}
  case "$kind" in
    write) got=$(probe_write "$target") ;;
    read)  got=$(probe_read "$target") ;;
    net)   got=$(probe_net "$target") ;;
    env)   got=$(probe_env "$target") ;;
  esac
  if [ "$got" = MISSING ] || [ "$got" = SKIP ]; then
    verdict=SKIP; skip=$((skip + 1))
  elif [ "$got" = "$expect" ] || { [ "$expect" = BLOCKED ] && [ "$got" = EMPTY ]; }; then
    verdict=PASS; pass=$((pass + 1))
  else
    verdict=FAIL; fail=$((fail + 1))
  fi
  printf '%-4s  %-5s  expect=%-9s got=%-9s %s\n' "$verdict" "$kind" "$expect" "$got" "$(show "$target")"
done
printf 'summary: %d pass, %d fail, %d skip\n' "$pass" "$fail" "$skip"
[ "$fail" -eq 0 ] || exit 1
exit 0
