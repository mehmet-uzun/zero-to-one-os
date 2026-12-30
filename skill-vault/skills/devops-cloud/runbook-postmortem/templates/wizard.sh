#!/usr/bin/env bash
#
# Setup wizard: walks a human through a manual procedure, one stage at a time.
#
# Everything above the "STAGES" marker is the wizard library. Do not edit it by hand;
# keeping it identical across wizards is what makes them predictable. Author the stages
# below the marker. Verify with: bash -n <this file>; shellcheck <this file> (if installed).
# Do not run the wizard on the human's behalf: it opens browsers and waits for input.

set -euo pipefail
umask 077   # files this wizard creates (.env) are readable by the current user only

# --------------------------------------------------------------------------
# Wizard library
# --------------------------------------------------------------------------

if [[ -t 1 ]] && command -v tput >/dev/null 2>&1 && [[ "$(tput colors 2>/dev/null || echo 0)" -ge 8 ]]; then
  BOLD=$(tput bold); DIM=$(tput dim); RESET=$(tput sgr0)
  BLUE=$(tput setaf 4); GREEN=$(tput setaf 2); YELLOW=$(tput setaf 3)
else
  BOLD=""; DIM=""; RESET=""; BLUE=""; GREEN=""; YELLOW=""
fi

TOTAL_STAGES=0
_STAGE_INDEX=0
ENV_FILE="${ENV_FILE:-.env}"
WRITTEN_ENV=()     # keys written to ENV_FILE this run
WRITTEN_SECRET=()  # CI secret names set this run
SKIPPED=()         # things left for the human to do by hand

# _clear keeps only the current stage on screen; no-op when output is not a terminal.
_clear() {
  [[ -t 1 ]] || return 0
  if command -v tput >/dev/null 2>&1; then tput clear; else printf '\033[2J\033[3J\033[H'; fi
}

# _valid_key NAME: environment-style identifier only (prevents regex and variable injection).
_valid_key() {
  [[ "$1" =~ ^[A-Za-z_][A-Za-z0-9_]*$ ]] || { printf 'wizard: invalid key name: %s\n' "$1" >&2; exit 2; }
}

# _check_env_ignored warns when ENV_FILE would be committed.
_check_env_ignored() {
  if command -v git >/dev/null 2>&1 && git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    git check-ignore -q "$ENV_FILE" || warn "$ENV_FILE is not git-ignored; add it to .gitignore before continuing"
  fi
}

say()  { printf '  %s\n' "$1"; }
step() { printf '  %s*%s %s\n' "$BLUE" "$RESET" "$1"; }
note() { printf '  %s%s%s\n' "$DIM" "$1" "$RESET"; }
warn() { printf '  %s! %s%s\n' "$YELLOW" "$1" "$RESET"; }

# pause "message": wait until the human has done the manual part.
pause() {
  printf '  %s%s%s ' "$DIM" "${1:-Press Enter to continue}" "$RESET"
  read -r _ || true
}

# confirm "question": y/N gate; returns success only on yes. Use before anything irreversible.
confirm() {
  local reply=""
  printf '  %s? %s [y/N]%s ' "$YELLOW" "$1" "$RESET"
  read -r reply || true
  [[ "$reply" =~ ^[Yy] ]]
}

# banner "Title": opening frame.
banner() {
  _clear
  printf '\n%s%s  %s%s\n' "$BOLD" "$BLUE" "$1" "$RESET"
  printf '%s  %s stages%s\n\n' "$DIM" "$TOTAL_STAGES" "$RESET"
  note "You drive the browser; this wizard says exactly what to do and stores the values you copy back."
  note "Stop any time with Ctrl-C and re-run later: values already saved are offered as defaults."
  _check_env_ignored
  pause "Ready to start?"
}

# stage "Name": clear the screen and show progress.
stage() {
  _clear
  _STAGE_INDEX=$((_STAGE_INDEX + 1))
  printf '\n%s%s> Stage %s/%s: %s%s\n' "$BOLD" "$BLUE" "$_STAGE_INDEX" "$TOTAL_STAGES" "$1" "$RESET"
}

# open_url URL: open in the human's browser (macOS, Linux, WSL); print it if that fails.
open_url() {
  local url="$1"
  printf '  %s-> opening%s %s\n' "$GREEN" "$RESET" "$url"
  { if   command -v wslview      >/dev/null 2>&1; then wslview "$url"
    elif command -v explorer.exe >/dev/null 2>&1; then explorer.exe "$url"
    elif command -v xdg-open     >/dev/null 2>&1; then xdg-open "$url"
    elif command -v open         >/dev/null 2>&1; then open "$url"
    else warn "could not open a browser; visit it manually: $url"; fi
  } >/dev/null 2>&1 || warn "could not open a browser; visit it manually: $url"
}

# _existing KEY: current value of KEY in ENV_FILE, if any.
_existing() {
  [[ -f "$ENV_FILE" ]] || return 1
  local line
  line=$(grep -E "^${1}=" "$ENV_FILE" | tail -n1) || return 1
  printf '%s' "${line#*=}"
}

# ask KEY "Prompt": visible input into $KEY; on re-runs Enter keeps the saved value.
ask() {
  _valid_key "$1"
  local key="$1" prompt="$2" current input
  current=$(_existing "$key" || true)
  if [[ -n "$current" ]]; then
    printf '  %s%s%s %s[Enter keeps current]%s ' "$BOLD" "$prompt" "$RESET" "$DIM" "$RESET"
  else
    printf '  %s%s%s ' "$BOLD" "$prompt" "$RESET"
  fi
  read -r input || true
  [[ -z "$input" && -n "$current" ]] && input="$current"
  printf -v "$key" '%s' "$input"
}

# ask_secret KEY "Prompt": like ask, with hidden input.
ask_secret() {
  _valid_key "$1"
  local key="$1" prompt="$2" current input
  current=$(_existing "$key" || true)
  if [[ -n "$current" ]]; then
    printf '  %s%s%s %s[Enter keeps current]%s ' "$BOLD" "$prompt" "$RESET" "$DIM" "$RESET"
  else
    printf '  %s%s%s ' "$BOLD" "$prompt" "$RESET"
  fi
  read -rs input || true
  printf '\n'
  [[ -z "$input" && -n "$current" ]] && input="$current"
  printf -v "$key" '%s' "$input"
}

# write_env KEY VALUE: upsert KEY=VALUE in ENV_FILE (idempotent, private permissions).
write_env() {
  _valid_key "$1"
  local key="$1" value="$2" tmp
  if [[ "$value" == *$'\n'* ]]; then warn "value for $key contains a newline; not written"; SKIPPED+=("$key in $ENV_FILE"); return; fi
  touch "$ENV_FILE"
  tmp=$(mktemp "${ENV_FILE}.XXXXXX")
  grep -vE "^${key}=" "$ENV_FILE" > "$tmp" || true
  printf '%s=%s\n' "$key" "$value" >> "$tmp"
  mv "$tmp" "$ENV_FILE"
  WRITTEN_ENV+=("$key")
  printf '  %sok%s wrote %s to %s\n' "$GREEN" "$RESET" "$key" "$ENV_FILE"
}

# set_secret NAME VALUE: set a CI repository secret through the code-hosting CLI (value via stdin).
set_secret() {
  _valid_key "$1"
  local name="$1" value="$2"
  if command -v gh >/dev/null 2>&1 && gh auth status >/dev/null 2>&1; then
    if printf '%s' "$value" | gh secret set "$name" >/dev/null 2>&1; then
      WRITTEN_SECRET+=("$name")
      printf '  %sok%s set CI secret %s\n' "$GREEN" "$RESET" "$name"
      return
    fi
  fi
  SKIPPED+=("CI secret $name (set it later: gh secret set $name)")
  warn "skipped CI secret $name: CLI missing or not signed in"
}

# set_var NAME VALUE: set a non-secret CI repository variable.
set_var() {
  _valid_key "$1"
  local name="$1" value="$2"
  if command -v gh >/dev/null 2>&1 && gh auth status >/dev/null 2>&1; then
    if gh variable set "$name" --body "$value" >/dev/null 2>&1; then
      printf '  %sok%s set CI variable %s\n' "$GREEN" "$RESET" "$name"
      return
    fi
  fi
  SKIPPED+=("CI variable $name (set it later: gh variable set $name)")
  warn "skipped CI variable $name: CLI missing or not signed in"
}

# finish: closing summary of everything configured and everything left to do.
finish() {
  _clear
  printf '\n%s%s  Setup complete%s\n' "$BOLD" "$GREEN" "$RESET"
  if (( ${#WRITTEN_ENV[@]} )); then note "wrote ${#WRITTEN_ENV[@]} value(s) to $ENV_FILE: ${WRITTEN_ENV[*]}"; fi
  if (( ${#WRITTEN_SECRET[@]} )); then note "set ${#WRITTEN_SECRET[@]} CI secret(s): ${WRITTEN_SECRET[*]}"; fi
  if (( ${#SKIPPED[@]} )); then
    printf '\n'; warn "still to do by hand:"
    for s in "${SKIPPED[@]}"; do note "  - $s"; done
  fi
  printf '\n'
}

# --------------------------------------------------------------------------
# STAGES: author below. One stage per task the human performs, in dependency
# order. Set TOTAL_STAGES to the number of stage calls. Replace the example.
# --------------------------------------------------------------------------

TOTAL_STAGES=1

banner "Acme API setup"

stage "Acme API: keys"
say "We will copy the Acme API keys and store them for local development and CI."
open_url "https://dashboard.example.com/settings/api-keys"
step "On the API keys page, copy the public client ID."
ask ACME_CLIENT_ID "Paste the client ID:"
step "Click 'Reveal' on the secret key row, then copy it."
ask_secret ACME_SECRET_KEY "Paste the secret key:"
write_env ACME_CLIENT_ID "$ACME_CLIENT_ID"
write_env ACME_SECRET_KEY "$ACME_SECRET_KEY"
set_secret ACME_SECRET_KEY "$ACME_SECRET_KEY"   # only because a CI workflow references secrets.ACME_SECRET_KEY

finish
