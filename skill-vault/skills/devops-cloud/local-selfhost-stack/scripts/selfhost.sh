#!/bin/bash
# selfhost.sh - manage the self-hosted Docker Compose services under $SELFHOST_DIR.
#
# Runs on macOS and Linux with bash 3.2+ (BSD or GNU userland; no GNU-only flags, no bash 4 features).
# Runtime: any docker CLI with the compose plugin (Docker Desktop, Colima, native dockerd, rootless);
# platform notes in ../references/troubleshooting.md.
#
# Layout, one directory per service:
#   $SELFHOST_DIR/<service>/docker-compose.yml           required
#   $SELFHOST_DIR/<service>/.env.example                 optional template with __GENERATE_*__ placeholders
#                                                        (also accepted: env.example, .env.template, .env.sample)
#   $SELFHOST_DIR/<service>/.env                         created on first `up`/`secrets`, chmod 600,
#                                                        existing values are never overwritten
#   $SELFHOST_DIR/<service>/docker-compose.override.yml  optional, added as a second -f when present
#   COMPOSE_FILE=a.yml:b.yml in the service .env         optional; replaces the two files above (compose itself
#                                                        ignores COMPOSE_FILE once -f is used, so this script
#                                                        applies it; entries are relative to the service dir)
#
# Every compose call has the form:
#   docker [--context colima] compose -f <dir>/docker-compose.yml [-f <dir>/docker-compose.override.yml] \
#          --env-file <dir>/.env <args>
# Note: --env-file only feeds ${VAR} interpolation in the compose file. A container sees a variable only
# through its `environment:` or `env_file:` keys.
#
# Commands:
#   up      [service...]   fill secrets, validate (loopback-only ports), docker compose up -d
#   down    [service...]   docker compose down   (named volumes are KEPT; this never passes -v)
#   status  [service...]   docker compose ps -a per service + audit of host listeners
#   logs    <service> [docker compose logs args...]   default args: --tail=200
#   secrets [service...]   only create/fill .env files
#   check   [service...]   only validate: compose config + port/network audit (no containers touched)
#   list                   list service directories
#   doctor                 check docker, compose/buildx plugins, context, runtime, tools, .env modes, listeners
#   help
# With no service arguments, commands act on every service directory, in alphabetical order.
#
# Environment (each one wins over the profile key in brackets, read once through the zero-to-one-os
# profile reader ../../../../scripts/profile.py when python3 is available):
#   SELFHOST_DIR             [selfhost.dir] no default: without it every command but doctor and help
#                            exits 2 with "needs-input: selfhost.dir"
#   SELFHOST_DOCKER_CONTEXT  [selfhost.docker_context] default: "colima" when selfhost.runtime is colima,
#                            otherwise the current docker context; an empty string forces the current one
#   SELFHOST_FORWARDERS      [selfhost.forwarders] process names whose listeners the audit checks; default
#                            darwin "ssh limactl" (Colima/Lima) or "com.docker.backend ssh limactl",
#                            linux "docker-proxy rootlesskit"
#   SELFHOST_WAIT            1 = run `up` with --wait --wait-timeout $SELFHOST_WAIT_TIMEOUT
#   SELFHOST_WAIT_TIMEOUT    default 300 (seconds)
#   SELFHOST_ENV_NAME        per-service env file name, default .env (tests use another name because some
#                            agent sandboxes deny every file called .env)
#   SELFHOST_NO_PROFILE      1 = do not read the profile (tests)
#
# Secret placeholders (env template / .env only; they may sit inside a value, e.g. pk-__GEN_HEX16_PK__):
#   Canonical family:
#   __GENERATE_<N>B_HEX__     openssl rand -hex N                   e.g. __GENERATE_32B_HEX__ (64 hex chars)
#   __GENERATE_<N>B_B64__     openssl rand -base64 N, one line      (contains + / = ; never inside a URL)
#   __GENERATE_<N>B_B64URL__  URL-safe base64 of N bytes, no padding
#   __GENERATE_<N>C_ALNUM__   N characters from [A-Za-z0-9]         (safe inside connection URLs)
#   __GENERATE_PASSWORD__     same as __GENERATE_32C_ALNUM__
#   __GENERATE_FERNET__       URL-safe base64 of 32 bytes WITH padding (Fernet key)
#   __GENERATE_UUID__         lowercase random UUID (uuidgen, else /proc/sys/kernel/random/uuid, else python3)
#   Each of the above may carry a label: __GENERATE_32B_HEX_APP_DB__, __GENERATE_PASSWORD_ADMIN__, ...
#   Also accepted (used by some staged services):
#   __GEN_HEX<N>_<LABEL>__    openssl rand -hex N                   e.g. __GEN_HEX32_SALT__
#   __<LABEL>_<N>B_HEX__      openssl rand -hex N                   e.g. __APP_ENCRYPTION_KEY_32B_HEX__
#   Values: an UNLABELLED token gets a fresh value at every occurrence; a LABELLED token gets one value per
#   distinct token within the same .env (same token twice = same value). N ranges from 1 to 1024.
#   A malformed __GENERATE_*__ / __GEN_HEX*__ token is a hard error and nothing is written.
#   Comment lines are left alone. Placeholders belong in the env template only, never in compose files.
#   Derived values (bcrypt hashes, signed JWTs such as API keys minted from a JWT secret) are NOT generated here.
# Any other __UPPER_CASE__ token left in a value (for example __PASTE_API_KEY_FROM_UI__) is reported by key
# name as a value you must fill in by hand. Secret values are never printed.
# Exit codes: 0 ok, 1 error or failed check, 2 needs-input (selfhost.dir missing) or usage.

set -eu
set -o pipefail

export LC_ALL=C
PROG=${0##*/}
HERE=$(cd "$(dirname "$0")" && pwd)
PROFILE_PY="$HERE/../../../../scripts/profile.py"
OS=$(uname -s 2>/dev/null || echo unknown)
SELFHOST_WAIT=${SELFHOST_WAIT:-0}
ENVF=${SELFHOST_ENV_NAME:-.env}
case "$ENVF" in
  ''|*/*|.|..) printf '%s: error: SELFHOST_ENV_NAME must be a plain file name\n' "$PROG" >&2; exit 2 ;;
esac
SELFHOST_WAIT_TIMEOUT=${SELFHOST_WAIT_TIMEOUT:-300}
TOK_RE='__[A-Z][A-Z0-9]*(_[A-Z0-9]+)*__'
NL='
'
TAB=$(printf '\t')
TMPF=""
CTX_ARG_OK=0

# launchd/cron start with a minimal PATH; make Homebrew (macOS, Linux) binaries visible.
for _d in /usr/local/bin /opt/homebrew/bin /home/linuxbrew/.linuxbrew/bin; do
  if [ -d "$_d" ]; then
    case ":$PATH:" in
      *":$_d:"*) ;;
      *) PATH="$_d:$PATH" ;;
    esac
  fi
done
export PATH

# Profile values for the variables that are not set. One python3 call; a missing reader or python3
# leaves them unset (then SELFHOST_DIR is needs-input and the context is the current one).
PROF_DIR=""; PROF_CTX=""; PROF_CTX_SET=0; PROF_FWD=""
PROFILE_CODE='import importlib.util, sys
spec = importlib.util.spec_from_file_location("am_profile", sys.argv[1])
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
s = m.load().get("selfhost") or {}
ctx = s.get("docker_context")
if ctx is None and s.get("runtime") == "colima":
    ctx = "colima"
clean = lambda v: " ".join(str(v).split())
print("dir\t" + clean(s.get("dir") or ""))
print("ctx\t" + clean(ctx or ""))
print("ctxset\t" + ("1" if ctx is not None else "0"))
print("fwd\t" + " ".join(clean(x) for x in (s.get("forwarders") or [])))'
prof_field() { printf '%s\n' "$1" | awk -F '\t' -v k="$2" '$1 == k { print $2 }'; }
if [ "${SELFHOST_NO_PROFILE:-0}" != "1" ] && [ -f "$PROFILE_PY" ] && command -v python3 >/dev/null 2>&1; then
  _prof=$(python3 -c "$PROFILE_CODE" "$PROFILE_PY" 2>/dev/null || true)
  PROF_DIR=$(prof_field "$_prof" dir)
  PROF_CTX=$(prof_field "$_prof" ctx)
  [ "$(prof_field "$_prof" ctxset)" = "1" ] && PROF_CTX_SET=1
  PROF_FWD=$(prof_field "$_prof" fwd)
  unset _prof
fi
SELFHOST_DIR=${SELFHOST_DIR:-$PROF_DIR}
if [ -z "${SELFHOST_DOCKER_CONTEXT+x}" ]; then
  SELFHOST_DOCKER_CONTEXT=""
  [ "$PROF_CTX_SET" -eq 1 ] && SELFHOST_DOCKER_CONTEXT=$PROF_CTX
fi
if [ -z "${SELFHOST_FORWARDERS:-}" ]; then
  if [ -n "$PROF_FWD" ]; then
    SELFHOST_FORWARDERS=$PROF_FWD
  elif [ "$OS" = Darwin ]; then
    if [ "$SELFHOST_DOCKER_CONTEXT" = colima ]; then SELFHOST_FORWARDERS="ssh limactl"; else SELFHOST_FORWARDERS="com.docker.backend ssh limactl"; fi
  else
    SELFHOST_FORWARDERS="docker-proxy rootlesskit"
  fi
fi

cleanup() {
  if [ -n "$TMPF" ] && [ -f "$TMPF" ]; then
    rm -- "$TMPF"
  fi
}
trap cleanup EXIT
trap 'exit 130' INT TERM

say()  { printf '%s\n' "$*"; }
warn() { printf '%s: warning: %s\n' "$PROG" "$*" >&2; }
die()  { printf '%s: error: %s\n' "$PROG" "$*" >&2; exit 1; }

need_dir() {
  if [ -z "$SELFHOST_DIR" ]; then
    printf '%s: needs-input: selfhost.dir (set SELFHOST_DIR or selfhost.dir in the profile)\n' "$PROG" >&2
    exit 2
  fi
}

runtime_hint() {
  if [ "$OS" = Darwin ]; then
    printf 'start your container runtime (Docker Desktop, or colima start)'
  else
    printf 'start your container runtime (sudo systemctl start docker, or systemctl --user start docker for rootless)'
  fi
}

usage() {
  awk 'NR == 1 { next } /^#/ { sub(/^# ?/, ""); print; next } { exit }' "$0"
}

# ---------------------------------------------------------------- services

valid_name() {
  case "$1" in
    ''|.|..|-*) return 1 ;;
    *[!A-Za-z0-9._-]*) return 1 ;;
  esac
  return 0
}

compose_file() {
  local d=$1 f
  for f in docker-compose.yml docker-compose.yaml compose.yaml compose.yml; do
    if [ -f "$d/$f" ]; then
      printf '%s\n' "$d/$f"
      return 0
    fi
  done
  return 1
}

all_services() {
  local p n
  [ -d "$SELFHOST_DIR" ] || die "SELFHOST_DIR does not exist: $SELFHOST_DIR"
  for p in "$SELFHOST_DIR"/*; do
    [ -d "$p" ] || continue
    n=${p##*/}
    valid_name "$n" || continue
    if compose_file "$p" >/dev/null; then
      printf '%s\n' "$n"
    fi
  done
}

resolve_services() {
  local s out=""
  if [ $# -eq 0 ]; then
    out=$(all_services)
    [ -n "$out" ] || die "no service directories with a compose file under $SELFHOST_DIR"
    printf '%s\n' "$out"
    return 0
  fi
  for s in "$@"; do
    valid_name "$s" || die "invalid service name: '$s' (allowed: A-Z a-z 0-9 . _ -)"
    [ -d "$SELFHOST_DIR/$s" ] || die "unknown service '$s' (no directory $SELFHOST_DIR/$s)"
    compose_file "$SELFHOST_DIR/$s" >/dev/null || die "no docker-compose.yml in $SELFHOST_DIR/$s"
    printf '%s\n' "$s"
  done
}

# ---------------------------------------------------------------- docker

have() { command -v "$1" >/dev/null 2>&1; }

context_exists() {
  [ -n "$SELFHOST_DOCKER_CONTEXT" ] || return 1
  docker context inspect "$SELFHOST_DOCKER_CONTEXT" >/dev/null 2>&1
}

# docker_config_unreadable: true when the docker CLI config exists but cannot be opened. Typical cause: the
# Claude Code Bash sandbox denies ~/.docker/config.json, so the CLI loses cliPluginsExtraDirs and reports
# "unknown command: docker compose" although the plugin is installed. The sandbox denies stat() as well,
# so [ -e ] and [ -r ] both report "missing"; existence is taken from the directory listing (glob) instead.
docker_config_unreadable() {
  local dir=${DOCKER_CONFIG:-$HOME/.docker}
  set -- "$dir"/config.jso[n]
  [ "$1" != "$dir/config.jso[n]" ] || return 1
  ! { : < "$1"; } 2>/dev/null
}

need_docker_cli() {
  have docker || die "docker CLI not found (install a docker CLI with the compose plugin; see references/troubleshooting.md)"
  if ! docker compose version >/dev/null 2>&1; then
    if docker_config_unreadable; then
      die "docker config ${DOCKER_CONFIG:-$HOME/.docker}/config.json exists but is unreadable (most likely the Claude Code Bash sandbox):" \
          "run $PROG outside the sandbox, or check the HTTP health endpoints with selfhost_probe.py status"
    fi
    die "docker compose plugin not found (install it, or point cliPluginsExtraDirs in the docker CLI config at it; see references/troubleshooting.md)"
  fi
  CTX_ARG_OK=0
  if [ -n "$SELFHOST_DOCKER_CONTEXT" ]; then
    if context_exists; then
      CTX_ARG_OK=1
    else
      warn "docker context '$SELFHOST_DOCKER_CONTEXT' not found; using the current context"
    fi
  fi
}

need_daemon() {
  need_docker_cli
  if [ -n "$SELFHOST_DOCKER_CONTEXT" ] && [ "$CTX_ARG_OK" -ne 1 ]; then
    die "docker context '$SELFHOST_DOCKER_CONTEXT' does not exist yet: $(runtime_hint), or set SELFHOST_DOCKER_CONTEXT=''"
  fi
  if [ "$CTX_ARG_OK" -eq 1 ]; then
    docker --context "$SELFHOST_DOCKER_CONTEXT" info >/dev/null 2>&1 \
      || die "docker daemon not reachable via context '$SELFHOST_DOCKER_CONTEXT' ($(runtime_hint))"
  else
    docker info >/dev/null 2>&1 || die "docker daemon not reachable ($(runtime_hint))"
  fi
}

# compose_file_env <service-dir>: prints COMPOSE_FILE from the service .env (last definition), if any.
# Compose ignores COMPOSE_FILE once -f is given, so dc() applies it itself.
compose_file_env() {
  [ -f "$1/$ENVF" ] || return 0
  sed -n -E "s/^[[:space:]]*(export[[:space:]]+)?COMPOSE_FILE=[\"']?([^\"']*)[\"']?[[:space:]]*$/\\2/p" "$1/$ENVF" \
    | tail -n 1
}

# dc <service-dir> <docker compose args...>
#   files: COMPOSE_FILE from .env (':'-separated, relative to the service dir) if set, otherwise
#          docker-compose.yml (or compose.yaml ...) plus docker-compose.override.yml when present.
dc() {
  local d=$1 f ov cf item rev
  shift
  set -- --env-file "$d/$ENVF" "$@"
  cf=$(compose_file_env "$d")
  if [ -n "$cf" ]; then
    rev=$(printf '%s\n' "$cf" | tr ':' '\n' | awk 'NF { a[++n] = $0 } END { for (i = n; i > 0; i--) print a[i] }')
    for item in $rev; do
      case "$item" in
        /*|*..*|*[!A-Za-z0-9._/-]*) die "COMPOSE_FILE entry '$item' in $d/$ENVF must be a plain relative path" ;;
      esac
      [ -f "$d/$item" ] || die "COMPOSE_FILE entry '$item' not found in $d"
      set -- -f "$d/$item" "$@"
    done
  else
    f=$(compose_file "$d") || die "no compose file in $d"
    ov="$d/docker-compose.override.yml"
    if [ -f "$ov" ]; then
      set -- -f "$ov" "$@"
    fi
    set -- -f "$f" "$@"
  fi
  set -- compose "$@"
  if [ "$CTX_ARG_OK" -eq 1 ]; then
    set -- --context "$SELFHOST_DOCKER_CONTEXT" "$@"
  fi
  docker "$@"
}

# ---------------------------------------------------------------- secrets

rand_alnum() {
  local n=$1 out=""
  while [ ${#out} -lt "$n" ]; do
    out="$out$(openssl rand -base64 $((n * 2 + 16)) | tr -dc 'A-Za-z0-9')"
  done
  printf '%s' "${out:0:$n}"
}

gen_uuid() {
  if have uuidgen; then
    uuidgen | tr 'A-Z' 'a-z'
  elif [ -r /proc/sys/kernel/random/uuid ]; then
    tr 'A-Z' 'a-z' < /proc/sys/kernel/random/uuid
  elif have python3; then
    python3 -c 'import uuid; print(uuid.uuid4())'
  else
    return 1
  fi
}

# gen_kind <kind> <n>: print one fresh value. kind: hex | b64 | b64url | alnum | fernet | uuid
gen_kind() {
  case "$1" in
    hex)    openssl rand -hex "$2" ;;
    b64)    openssl rand -base64 "$2" | tr -d '\n' ;;
    b64url) openssl rand -base64 "$2" | tr -d '\n=' | tr '+/' '-_' ;;
    alnum)  rand_alnum "$2" ;;
    fernet) openssl rand -base64 32 | tr -d '\n' | tr '+/' '-_' ;;
    uuid)   gen_uuid ;;
    *) return 1 ;;
  esac
}

# classify <token>: sets TK_KIND, TK_N, TK_LABELLED.
# Returns 0 = a secret placeholder we generate, 1 = some other token (manual value), 2 = malformed placeholder.
classify() {
  local t=$1 spec rest n=""
  TK_KIND=""; TK_N=0; TK_LABELLED=0
  case "$t" in
    __GENERATE_*__)
      spec=${t#__GENERATE_}
      spec=${spec%__}
      case "$spec" in
        PASSWORD|PASSWORD_*) TK_KIND=alnum;  TK_N=32; [ "$spec" = PASSWORD ] || TK_LABELLED=1; return 0 ;;
        FERNET|FERNET_*)     TK_KIND=fernet; TK_N=32; [ "$spec" = FERNET ] || TK_LABELLED=1; return 0 ;;
        UUID|UUID_*)         TK_KIND=uuid;   TK_N=16; [ "$spec" = UUID ] || TK_LABELLED=1; return 0 ;;
      esac
      n=${spec%%[!0-9]*}
      rest=${spec#"$n"}
      case "$rest" in
        B_HEX)      TK_KIND=hex ;;
        B_HEX_*)    TK_KIND=hex;    TK_LABELLED=1 ;;
        B_B64URL)   TK_KIND=b64url ;;
        B_B64URL_*) TK_KIND=b64url; TK_LABELLED=1 ;;
        B_B64)      TK_KIND=b64 ;;
        B_B64_*)    TK_KIND=b64;    TK_LABELLED=1 ;;
        C_ALNUM)    TK_KIND=alnum ;;
        C_ALNUM_*)  TK_KIND=alnum;  TK_LABELLED=1 ;;
        *) return 2 ;;
      esac
      ;;
    __GEN_HEX*__)                       # __GEN_HEX<N>_<LABEL>__
      spec=${t#__GEN_HEX}
      n=${spec%%[!0-9]*}
      rest=${spec#"$n"}
      case "$rest" in
        _?*__) ;;
        *) return 2 ;;
      esac
      TK_KIND=hex; TK_LABELLED=1
      ;;
    __*_[0-9]*B_HEX__)                  # __<LABEL>_<N>B_HEX__
      spec=${t%B_HEX__}
      n=${spec##*_}
      TK_KIND=hex; TK_LABELLED=1
      ;;
    *) return 1 ;;
  esac
  case "$n" in
    ''|*[!0-9]*) return 2 ;;
  esac
  if [ "$n" -lt 1 ] || [ "$n" -gt 1024 ]; then
    return 2
  fi
  TK_N=$n
  return 0
}

# fill_env <service-dir>: create .env from a template if missing, replace every secret placeholder, chmod 600.
# Existing values are never touched; the file is rewritten only when something was generated.
fill_env() {
  local d=$1 env rel tpl f line rest out tok val key rc count=0 keys="" manual="" memo="$NL"
  env="$d/$ENVF"
  rel=${env#"$SELFHOST_DIR"/}
  if [ ! -f "$env" ]; then
    tpl=""
    for f in .env.example env.example .env.template .env.sample; do
      if [ -f "$d/$f" ]; then
        tpl="$d/$f"
        break
      fi
    done
    if [ -n "$tpl" ]; then
      (umask 077 && cp "$tpl" "$env")
      say "  created $rel from ${tpl##*/}"
    else
      (umask 077 && : > "$env")
      say "  created empty $rel (no template found)"
    fi
  fi
  chmod 600 "$env"

  TMPF=$(mktemp "$d/$ENVF.tmp.XXXXXX")
  while IFS= read -r line || [ -n "$line" ]; do
    case "${line#"${line%%[![:space:]]*}"}" in
      '#'*|'') printf '%s\n' "$line" >> "$TMPF"; continue ;;   # comments and blank lines stay untouched
    esac
    key=${line%%=*}
    key=${key#export }
    out=""
    rest=$line
    while [[ $rest =~ $TOK_RE ]]; do
      tok=${BASH_REMATCH[0]}
      out="$out${rest%%"$tok"*}"
      rest=${rest#*"$tok"}
      rc=0
      classify "$tok" || rc=$?
      if [ "$rc" -eq 1 ]; then
        out="$out$tok"
        case " $manual " in
          *" $key "*) ;;
          *) manual="$manual $key" ;;
        esac
        continue
      fi
      [ "$rc" -eq 0 ] \
        || die "malformed placeholder $tok in $rel (fix it there and in the template, then re-run; nothing was written)"
      val=""
      if [ "$TK_LABELLED" -eq 1 ]; then
        case "$memo" in
          *"$NL$tok$TAB"*) val=${memo#*"$NL$tok$TAB"}; val=${val%%"$NL"*} ;;
        esac
      fi
      if [ -z "$val" ]; then
        have openssl || die "openssl not found"
        val=$(gen_kind "$TK_KIND" "$TK_N") || die "could not generate a value for $tok in $rel"
        [ -n "$val" ] || die "empty value generated for $tok in $rel"
        if [ "$TK_LABELLED" -eq 1 ]; then
          memo="$memo$tok$TAB$val$NL"
        fi
        count=$((count + 1))
        keys="$keys $key"
      fi
      out="$out$val"
    done
    printf '%s\n' "$out$rest" >> "$TMPF"
  done < "$env"
  memo=""

  if [ "$count" -gt 0 ]; then
    chmod 600 "$TMPF"
    mv -f "$TMPF" "$env"
    say "  generated $count secret(s) in $rel for:$keys"
  else
    rm -- "$TMPF"
  fi
  TMPF=""
  if [ -n "$manual" ]; then
    warn "$rel: fill these by hand before relying on the service:$manual"
  fi
}

# ---------------------------------------------------------------- audit

# Reads `docker compose config --format json` (Go json.MarshalIndent, 2-space indent) on stdin.
# Prints one line per finding: "FAIL<TAB>service<TAB>text" or "WARN<TAB>service<TAB>text".
audit_json() {
  awk '
    function flush() {
      if (pub != "" && hip != "127.0.0.1") {
        printf "FAIL\t%s\tport %s is published on %s; use \"127.0.0.1:%s:<container-port>\"\n", \
               svc, pub, (hip == "" ? "0.0.0.0 (all interfaces, reachable from the LAN)" : hip), pub
      }
    }
    /^  "services": \{/        { insvc = 1; next }
    /^  "[^"]+": /             { insvc = 0 }
    !insvc                      { next }
    /^    "[^"]+": \{$/        { s = $0; sub(/^    "/, "", s); sub(/": \{$/, "", s); svc = s; next }
    /"network_mode": "host"/   { printf "FAIL\t%s\tnetwork_mode: host forwards every listening port to 0.0.0.0 on the host\n", svc }
    /"privileged": true/       { printf "WARN\t%s\tprivileged: true\n", svc }
    /"source": "\/var\/run\/docker\.sock"/ { printf "WARN\t%s\tmounts the Docker socket (full control of every container)\n", svc }
    /"ports": \[$/             { inports = 1; next }
    inports && /^ *\{$/        { inport = 1; hip = ""; pub = ""; next }
    inports && inport && /"host_ip": / {
      v = $0; sub(/^[^:]*: *"/, "", v); sub(/".*$/, "", v); hip = v; next }
    inports && inport && /"published": / {
      v = $0; sub(/^[^:]*: */, "", v); gsub(/[",]/, "", v); pub = v; next }
    inports && inport && /^ *\},?$/ { flush(); inport = 0; next }
    inports && /^ *\],?$/      { inports = 0; next }
  '
}

# check_service <name>: returns 0 if the service passes, 1 otherwise. Never prints resolved config.
check_service() {
  local s=$1 d json findings
  d="$SELFHOST_DIR/$s"
  [ -f "$d/$ENVF" ] || fill_env "$d"
  if ! dc "$d" config -q; then
    warn "$s: docker compose config failed"
    return 1
  fi
  json=$(dc "$d" config --format json --no-env-resolution 2>/dev/null) || { warn "$s: cannot render config"; return 1; }
  findings=$(printf '%s\n' "$json" | audit_json)
  json=""
  if [ -n "$findings" ]; then
    printf '%s\n' "$findings" | while IFS="$(printf '\t')" read -r lvl svc text; do
      printf '  %s  %s/%s: %s\n' "$lvl" "$s" "$svc" "$text" >&2
    done
  fi
  case "$findings" in
    FAIL*|*"
FAIL"*) return 1 ;;
  esac
  say "  ok  $s: config valid, published ports are 127.0.0.1-only"
  return 0
}

# Host-side check: listeners opened by the runtime's port forwarders ($SELFHOST_FORWARDERS) off loopback.
# lsof when present (macOS, most Linux); else `ss -ltnp` (Linux). Neither: skipped with a warning.
# Linux without root: a rootful docker-proxy is a root process that neither lsof nor ss attributes, so when no
# forwarder process is visible at all the audit says "not measured" instead of passing.
audit_listeners() {
  local out exposed names p seen cargs=""
  names=$(printf '%s' "$SELFHOST_FORWARDERS" | tr ' ' '/')
  if have lsof; then
    for p in $SELFHOST_FORWARDERS; do cargs="$cargs -c $p"; done
    # shellcheck disable=SC2086  # word splitting of the -c list is intended
    out=$(lsof -nP -a -iTCP -sTCP:LISTEN $cargs 2>/dev/null || true)
    seen=$(printf '%s\n' "$out" | awk 'NR > 1 && NF { print; exit }')
    exposed=$(printf '%s\n' "$out" | awk 'NR > 1 {
        for (i = 1; i <= NF; i++) if ($i ~ /:[0-9]+$/) {
          if ($i !~ /^127\.0\.0\.1:/ && $i !~ /^\[::1\]:/) print "  " $1 " (pid " $2 ") listens on " $i
        } }')
  elif have ss; then
    out=$(ss -ltnpH 2>/dev/null || true)
    case "$out" in
      *users:*) ;;
      *) if [ -n "$out" ]; then
           warn "ss shows no process names (run as root to see root-owned forwarders); skipping listener audit"
         else
           warn "ss returned nothing; skipping listener audit"
         fi
         return 0 ;;
    esac
    seen=$(printf '%s\n' "$out" | awk -v names="$SELFHOST_FORWARDERS" '
      BEGIN { n = split(names, want, " ") }
      { for (i = 1; i <= n; i++) if (index($0, "((\"" want[i] "\"") > 0) { print; exit } }')
    exposed=$(printf '%s\n' "$out" | awk -v names="$SELFHOST_FORWARDERS" '
      BEGIN { n = split(names, want, " ") }
      { addr = $4; if (addr ~ /^127\.0\.0\.1:/ || addr ~ /^\[::1\]:/) next
        for (i = 1; i <= n; i++) if (index($0, "((\"" want[i] "\"") > 0) { print "  " want[i] " listens on " addr; break } }')
  else
    warn "neither lsof nor ss found; skipping listener audit"
    return 0
  fi
  if [ -z "$seen" ] && [ "$OS" = Linux ] && [ "$(id -u 2>/dev/null || echo 0)" != 0 ]; then
    warn "listener audit not measured: no $names process is visible to this user (a rootful docker-proxy is root-owned; run as root to measure)"
    return 0
  fi
  if [ -n "$exposed" ]; then
    warn "forwarded ports reachable beyond loopback:"
    printf '%s\n' "$exposed" >&2
    return 1
  fi
  say "listener audit: every $names listener is on 127.0.0.1 or ::1"
  return 0
}

# ---------------------------------------------------------------- commands

cmd_list() {
  local svcs s d
  need_dir
  svcs=$(all_services)
  for s in $svcs; do
    d="$SELFHOST_DIR/$s"
    if [ -f "$d/$ENVF" ]; then
      say "$s	(initialised)"
    else
      say "$s	(no $ENVF yet)"
    fi
  done
}

cmd_secrets() {
  local svcs s
  need_dir
  svcs=$(resolve_services "$@")
  for s in $svcs; do
    say "[$s]"
    fill_env "$SELFHOST_DIR/$s"
  done
}

cmd_check() {
  local svcs s rc=0
  need_dir
  svcs=$(resolve_services "$@")
  need_docker_cli
  for s in $svcs; do
    say "[$s]"
    fill_env "$SELFHOST_DIR/$s"
    check_service "$s" || rc=1
  done
  return $rc
}

cmd_up() {
  local svcs s bad=""
  need_dir
  svcs=$(resolve_services "$@")
  need_daemon
  for s in $svcs; do
    say "[$s] prepare"
    fill_env "$SELFHOST_DIR/$s"
    check_service "$s" || bad="$bad $s"
  done
  [ -z "$bad" ] || die "refusing to start; fix the findings above for:$bad"
  for s in $svcs; do
    say "[$s] up"
    if [ "$SELFHOST_WAIT" = "1" ]; then
      dc "$SELFHOST_DIR/$s" up -d --wait --wait-timeout "$SELFHOST_WAIT_TIMEOUT"
    else
      dc "$SELFHOST_DIR/$s" up -d
    fi
  done
  audit_listeners || true
}

cmd_down() {
  local svcs s
  need_dir
  svcs=$(resolve_services "$@")
  need_daemon
  for s in $svcs; do
    if [ ! -f "$SELFHOST_DIR/$s/$ENVF" ]; then
      say "[$s] not initialised (no $ENVF); skipping"
      continue
    fi
    say "[$s] down (volumes kept)"
    dc "$SELFHOST_DIR/$s" down || warn "$s: docker compose down failed"
  done
}

cmd_status() {
  local svcs s
  need_dir
  svcs=$(resolve_services "$@")
  need_daemon
  for s in $svcs; do
    say "== $s"
    if [ ! -f "$SELFHOST_DIR/$s/$ENVF" ]; then
      say "   not initialised (no $ENVF); run: $PROG up $s"
      continue
    fi
    dc "$SELFHOST_DIR/$s" ps -a || warn "$s: docker compose ps failed"
  done
  audit_listeners || true
}

cmd_logs() {
  local s
  need_dir
  [ $# -ge 1 ] || die "usage: $PROG logs <service> [docker compose logs args...]"
  s=$(resolve_services "$1")
  shift
  need_daemon
  [ -f "$SELFHOST_DIR/$s/$ENVF" ] || die "$s is not initialised (no $ENVF)"
  if [ $# -eq 0 ]; then
    set -- --tail=200
  fi
  dc "$SELFHOST_DIR/$s" logs "$@"
}

cmd_doctor() {
  local ok=0 s env perm blocked=0
  say "bash:     $BASH_VERSION"
  if [ "$OS" = Darwin ]; then
    say "macOS:    $(sw_vers -productVersion 2>/dev/null || echo '?') ($(uname -m))"
  else
    say "os:       $(uname -sr 2>/dev/null || echo '?') ($(uname -m))"
  fi
  if docker_config_unreadable; then
    blocked=1; ok=1
    warn "docker config ${DOCKER_CONFIG:-$HOME/.docker}/config.json exists but is unreadable (most likely the Claude Code Bash sandbox):" \
         "runtime, compose, buildx and context results below are unreliable; run $PROG doctor outside the sandbox"
  fi
  # required: openssl, docker; optional with a fallback: uuidgen, lsof (ss); colima only for a colima context
  for t in openssl uuidgen lsof colima docker; do
    case "$t" in
      colima) [ "$SELFHOST_DOCKER_CONTEXT" = colima ] || continue ;;
    esac
    if have "$t"; then
      say "found:    $t -> $(command -v "$t")"
    else
      case "$t" in
        uuidgen) warn "missing: uuidgen (optional; /proc or python3 fallback)" ;;
        lsof) if have ss; then warn "missing: lsof (optional; ss is used)"; else warn "missing: lsof (listener audit skipped)"; fi ;;
        *) warn "missing: $t"; ok=1 ;;
      esac
    fi
  done
  if [ "$SELFHOST_DOCKER_CONTEXT" = colima ] && have colima; then
    say "colima:   $(colima version 2>/dev/null | head -n 1)"
    if colima status >/dev/null 2>&1; then say "colima:   running"; else warn "colima is not running"; ok=1; fi
  fi
  if have docker; then
    say "docker:   $(docker --version 2>/dev/null || echo '?')"
    if docker compose version >/dev/null 2>&1; then
      say "compose:  $(docker compose version --short 2>/dev/null)"
    elif [ "$blocked" -eq 1 ]; then
      warn "compose:  not checked (docker config unreadable, see above)"
    else
      warn "docker compose plugin not found (install it or set cliPluginsExtraDirs; references/troubleshooting.md)"; ok=1
    fi
    if docker buildx version >/dev/null 2>&1; then
      say "buildx:   $(docker buildx version 2>/dev/null | head -n 1)"
    else
      warn "docker buildx plugin not found (optional)"
    fi
    say "context:  current=$(docker context show 2>/dev/null || echo '?') selfhost=${SELFHOST_DOCKER_CONTEXT:-<current>}"
    if [ -n "$SELFHOST_DOCKER_CONTEXT" ] && ! context_exists; then
      warn "docker context '$SELFHOST_DOCKER_CONTEXT' does not exist"; ok=1
    fi
  fi
  if [ "$blocked" -eq 1 ]; then
    warn "config:   cliPluginsExtraDirs not checked (docker config unreadable, see above)"
  elif [ -f "$HOME/.docker/config.json" ] && grep -q 'cliPluginsExtraDirs' "$HOME/.docker/config.json"; then
    say "config:   ~/.docker/config.json has cliPluginsExtraDirs"
  elif have docker && docker compose version >/dev/null 2>&1; then
    say "config:   compose plugin found without cliPluginsExtraDirs"
  else
    warn "~/.docker/config.json has no cliPluginsExtraDirs"
  fi
  if [ -z "$SELFHOST_DIR" ]; then
    warn "needs-input: selfhost.dir (set SELFHOST_DIR or selfhost.dir in the profile)"; ok=1
  elif [ -d "$SELFHOST_DIR" ]; then
    say "services: $SELFHOST_DIR"
    for s in $(all_services); do
      env="$SELFHOST_DIR/$s/$ENVF"
      if [ -f "$env" ]; then
        perm=$(ls -l "$env" | awk '{print $1}')
        case "$perm" in
          -rw-------*) say "  $s: $ENVF $perm" ;;
          *) warn "$s: $ENVF mode is $perm (expected -rw-------)"; ok=1 ;;
        esac
      else
        say "  $s: no .env yet"
      fi
    done
  else
    warn "SELFHOST_DIR does not exist: $SELFHOST_DIR"; ok=1
  fi
  audit_listeners || ok=1
  return $ok
}

# ---------------------------------------------------------------- main

main() {
  local cmd=${1:-help}
  if [ $# -gt 0 ]; then
    shift
  fi
  case "$cmd" in
    up)       cmd_up "$@" ;;
    down)     cmd_down "$@" ;;
    status|ps) cmd_status "$@" ;;
    logs)     cmd_logs "$@" ;;
    secrets)  cmd_secrets "$@" ;;
    check)    cmd_check "$@" ;;
    list|ls)  cmd_list ;;
    doctor)   cmd_doctor ;;
    _audit-json) audit_json ;;   # internal: read compose JSON on stdin (used by tests)
    _listeners) audit_listeners ;;  # internal: the host listener audit alone (used by tests)
    help|-h|--help) usage ;;
    *) usage >&2; die "unknown command: $cmd" ;;
  esac
}

main "$@"
